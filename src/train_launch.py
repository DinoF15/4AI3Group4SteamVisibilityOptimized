"""Train browser models and evaluate against later releases using the saved Steam snapshot."""
import ast
import gzip
import html
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.metrics import mean_absolute_error, f1_score, recall_score

ROOT = Path(__file__).resolve().parents[1]
frame = pd.read_csv(ROOT / "data/processed/steam_games_combined.csv").set_index("appid", verify_integrity=True)
with gzip.open(next((ROOT / "data/raw").glob("*games*.gz")), "rt", encoding="utf8") as stream:
    descriptions = {}
    for record in json.load(stream)["games"]:
        details = ((record.get("app_details") or {}).get("data") or {})
        descriptions[int(record["appid"])] = next((details[k] for k in ("short_description", "about_the_game", "detailed_description") if details.get(k)), "")
frame["description"] = frame.index.map(descriptions).fillna("").map(lambda s: re.sub("<[^>]*>", " ", html.unescape(s)))
for col in ("genres_clean", "categories_clean"):
    frame[col] = frame[col].map(ast.literal_eval)
frame["date"] = pd.to_datetime(frame.release_date_clean, errors="coerce")
released = frame[(frame.type == "game") & ~frame.coming_soon]
paid = released[(~released.is_free) & (released.currency == "USD") & (~released.price_missing) & (released.initial_price > 0)]
rated = released[released.total_reviews >= 10].copy()
rated["strong"] = (rated.total_positive / rated.total_reviews >= .8).astype(int)
report = {"audit": {"rows": len(frame), "unique_appids": frame.index.nunique(), "empty_descriptions": int(frame.description.eq("").sum()), "empty_genres": int((frame.genres_clean.map(len)==0).sum()), "empty_categories": int((frame.categories_clean.map(len)==0).sum()), "missing_review_counts": int(frame.total_reviews.isna().sum())}}
bundle = {}

def split(rows):
    dates = rows.date.dropna().sort_values()
    boundary = dates.iloc[int(.8 * len(dates))]
    return rows[rows.date < boundary], rows[rows.date >= boundary]

def features(train, other):
    text = TfidfVectorizer(token_pattern=r"[a-z0-9_]{2,}", min_df=2, max_features=5000)
    a = text.fit_transform(train.description)
    b = text.transform(other.description)
    state = {"terms": text.get_feature_names_out().tolist(), "idf": text.idf_.tolist()}
    blocks = []
    for col in ("genres_clean", "categories_clean"):
        enc = MultiLabelBinarizer(sparse_output=True).fit(train[col])
        blocks.append((enc.transform(train[col]), enc.transform(other[col])))
        state[col] = enc.classes_.tolist()
    tags, test_tags = (hstack(x).tocsr() for x in zip(*blocks))
    return {"text": (a,b), "tags": (tags,test_tags), "both": (hstack([a,tags]).tocsr(), hstack([b,test_tags]).tocsr())}, state

for task, rows in (("price",paid), ("reception",rated)):
    train, test = split(rows)
    fit, valid = split(train)
    target = "initial_price" if task == "price" else "strong"
    def estimator(param):
        return Ridge(alpha=param, solver="lsqr") if task == "price" else LogisticRegression(C=param, max_iter=1000)
    candidates = []
    matrices, _ = features(fit,valid)
    for mode,(x,v) in matrices.items():
        for param in ([1,10,100] if task=="price" else [.1,1,10]):
            model = estimator(param).fit(x,fit[target])
            pred = model.predict(v)
            loss = mean_absolute_error(valid[target],np.maximum(0,pred)) if task=="price" else -f1_score(valid[target],pred,average="macro")
            candidates.append((float(loss),mode,param))
    _,mode,param = min(candidates)
    matrices,_ = features(train,test)
    x,v = matrices[mode]
    model = estimator(param).fit(x,train[target])
    pred = model.predict(v)
    stats = {"train":len(train),"test":len(test),"test_from":str(test.date.min().date()),"mode":mode,"parameter":param,"validation_trials":candidates}
    if task=="price":
        pred=np.maximum(0,pred)
        stats.update(mae=mean_absolute_error(test[target],pred), median_baseline_mae=float(np.abs(test[target]-train[target].median()).mean()))
        for label,mask in [("missing_genres",test.genres_clean.map(len)==0),("with_genres",test.genres_clean.map(len)>0)]:
            if mask.any(): stats[label]={"count":int(mask.sum()),"mae":mean_absolute_error(test[target][mask],pred[mask])}
        # Replicate the browser's top-five pipeline, fitting vocabulary on historical candidates only.
        eligible = released[(~released.is_free) & (released.date < test.date.min())]
        def queries(df):
            return [re.sub(r"[^a-z0-9 ]"," ",d.lower())+" "+" ".join(g+c) for d,g,c in zip(df.description,df.genres_clean,df.categories_clean)]
        vectorizer=TfidfVectorizer(stop_words="english",ngram_range=(1,2),max_features=10000)
        index=vectorizer.fit_transform(queries(eligible))
        scores=(vectorizer.transform(queries(test)) @ index.T).toarray()
        errors=[]
        for (_,row),similarities in zip(test.iterrows(),scores):
            ids=np.argsort(-similarities,kind="stable")[:5]
            neighbors=eligible.iloc[ids[similarities[ids]>0]]
            prices=neighbors.loc[neighbors.index.intersection(paid.index),"initial_price"]
            if len(prices): errors.append(abs(row.initial_price-prices.median()))
        stats.update(comparable_mae=float(np.mean(errors)),comparable_coverage=len(errors))
    else:
        for label,mask in [("all",test.total_reviews>=10),("10_to_49",test.total_reviews<50),("50_plus",test.total_reviews>=50)]:
            stats[label]={"count":int(mask.sum()),"macro_f1":f1_score(test[target][mask],pred[mask],average="macro"),"recall_other_strong":recall_score(test[target][mask],pred[mask],labels=[0,1],average=None,zero_division=0).tolist()}
        stats["majority_macro_f1"]=f1_score(test[target],np.full(len(test),train[target].mode()[0]),average="macro")
    report[task]=stats
    matrices,state=features(rows,rows.iloc[:1])
    final=estimator(param).fit(matrices[mode][0],rows[target])
    bundle[task]=dict(state,mode=mode,weights=np.ravel(final.coef_).tolist(),intercept=float(np.ravel(final.intercept_)[0]))
bundle["catalogMedian"]=float(paid.initial_price.median())
bundle["evaluation"]={"baseline":report["price"]["median_baseline_mae"],"mae":report["price"]["mae"],"count":report["price"]["test"],"f1":report["reception"]["all"]["macro_f1"]}
(ROOT/"website/launch.json").write_text(json.dumps(bundle,separators=(",",":")),encoding="utf8")
(ROOT/"reports/pricing/launch-evaluation.json").write_text(json.dumps(report,indent=2),encoding="utf8")
