# GameAudit project conversation

November 28, 2026. User messages and assistant replies through the request to include this conversation. Local project links have been adapted for GitHub.

## User

Hi Codex! My group and I have developed a very early stage prototype for a steam catalogue ml web application!



-  group4optimize_prompt.md will contain our main instructions. This will be executed at the tail-end of our prompt chat



Additionally, we want to prose a few more questions related to the data and the model:



1. We have a very low accuracy. How can we improve this? We initially believe that it was due to the noisey data that is in the SteamDB (Specifically the messy tag data, the incomplete store ids). Could we in the future maybe use supplementary datasets from GoG/Epic Games / Microsoft / Indie Studios? 
2. Take a look at the notebooks associated to this model. Where can we improve the strength of the model? What can we refactor within our weights?



Please create a list of suggestions to me before we proceed. If you have any questions, bounce them back.

## Codex

I’ll review the project instructions, notebooks, and evaluation results, then give you a prioritized list of suggestions before making any changes.

## Codex

**I’d start with what GameAudit can know before a game launches.** The reception model sees only genres and Steam categories. Two games with the same boxes checked get exactly the same reception score, even if their descriptions explain very different gameplay. The pricing notebook has the opposite problem. It uses lifetime reviews and playtime, which a developer pitching a new game cannot supply. Those are stronger leads to investigate than missing Steam IDs. [Assessment code](<website/assessment.js>) · [Pricing notebook](<notebooks/02_pricing_regression_models_optimized.ipynb>)

| Task | What the saved results show |
|---|---|
| Predicting reception | The majority baseline gets **55.62% accuracy**, logistic regression gets **55.06%**, and the MLP gets **56.18%**. That small accuracy difference is weak evidence for switching models. The MLP does identify **48.73%** of “Other” games, compared with **39.87%** for logistic regression and **0%** for the baseline. [Reception notebook](<notebooks/03_comparable_games_and_reception_optimized.ipynb>) |
| Estimating price | The engineered random forest has the lowest saved mean absolute error at **$4.16**, followed closely by the MLP at **$4.21**. The minimal forest scores **$4.41**. The website uses prices from comparable games, so the **$4.16** figure measures the notebook model only. [Pricing metrics](<reports/pricing/metrics.csv>) · [Website model export](<notebooks/03_comparable_games_and_reception_optimized.ipynb>) |

**My suggestions, in priority order**

1. **Test whether the description improves reception prediction.** Keep the current logistic regression as a baseline. On the same AppIDs, compare genres/categories alone, description TF-IDF alone, and both together. Fit the vocabulary on training data only. Choose settings using validation macro F1 and report recall for both classes. This is a small experiment that directly tests whether the form’s richest input adds signal.

2. **Evaluate the price the developer actually cares about.** The pricing notebook predicts `final_price`, while the website compares `initial_price`. If the goal is to assess a planned US list price, use observed USD list price as the target and describe it as a proxy for launch price. On the same held-out paid games, compare a training-set median, the website’s comparable-game median, and a model using only pre-launch inputs. Exclude each held-out game from its own comparable pool. This gives the group a dollar-error figure for the feature users actually see.

3. **Check label reliability before tuning weights.** “Strong” means at least 80% positive among games with at least ten reviews. At ten reviews, one vote separates 7/10 (“Other”) from 8/10 (“Strong”). Report performance by review count, then repeat the analysis with a higher minimum and show how many games drop out. Also test on newer releases after training on older ones. That better reflects the intended use and helps reveal whether a gain survives beyond the current random split. [Reception notebook](<notebooks/03_comparable_games_and_reception_optimized.ipynb>)

4. **Tune the weights according to their job.** For reception, vary logistic regression’s regularization strength and inspect which genre/category coefficients change sign across validation folds. For retrieval, score description, genre, and category matches separately, then tune their relative weights against human judgments. Have the group rate the top five matches for Atlas, a racing game, and several other concepts before looking at which settings produced them. Keep learned values in the notebook export so the browser reproduces the selected model. [Retrieval and reception notebook](<notebooks/03_comparable_games_and_reception_optimized.ipynb>)

5. **Test the noisy-data hypothesis directly.** The repo documents a Steam dataset snapshot, and I counted **5,000 distinct AppIDs across 5,000 processed rows, with zero blank AppIDs**. That leaves open the possibility of missing metadata or failed review joins. Audit those separately, along with empty descriptions, missing prices, and rare or overlapping categories. Compare error on complete and incomplete records. For tags, compare a normalized vocabulary against the existing one on identical rows so any change in performance is interpretable. [Data provenance](<data/README.md>)

6. **Pilot supplementary data after establishing the Steam baseline.** GOG, Epic, Microsoft, or participating indie studios could help fill specific gaps. I’d start with a small set of manually verified cross-store matches or studio-supplied launch prices. Record edition, platform, currency, observation date, and source, and keep all versions of one game in the same evaluation split. Test whether the extra fields improve predictions on held-out **Steam** games before scaling collection. Studio-supplied pre-launch descriptions paired with eventual outcomes would be especially relevant to this form.

**One question before implementation:** Is GameAudit primarily meant to help a developer judge a **planned launch price**, or to **forecast player reception**? I’d prioritize the launch-price comparison for this prototype. It answers a concrete decision, and its error can be explained in dollars. I reviewed the saved results without retraining, changing files, or publishing the repository.

## User

Really! We haven't really considered that case.. and we were wondering why it was returning some of those estimates .

Let's apply your suggestions.. 

GameAudit is primarily meant to help a developer judge a **planned launch price**  and yes lets apply your plan as well as ours is virtually empty there.

## Codex

I’ll make planned launch price the primary assessment, evaluate it against held-out games, and check how the results appear in the existing site. I’ll use the Sites skill for the website changes.

## Codex

On 597 later releases, the catalog median had the lowest average price error at $5.81. The concept model averaged $6.17, and the five comparable games averaged $7.07. I’ll show the catalog median first and keep the other estimates visible so developers can inspect why they differ.

## Codex

Both concepts passed the mobile-width browser check, including changing the price from the results. I’ll prepare the public repository from the app, models, notebooks, and reproducible data, leaving the private repository’s history and course documents out of the release.

## Codex

GameAudit now lets a developer enter a concept, compare a planned USD launch price with similar Steam games, and try another price from the results. I tested Project Atlas and a racing game at phone width. Both returned five matches and supported repricing.

**The catalog median was the most accurate pricing benchmark.** I tested three methods on the same 597 later releases, using earlier releases for training. The target was the observed US list price, which can change after launch. [Evaluation results](<reports/pricing/launch-evaluation.json>)

| Pricing method | Average absolute error |
|---|---:|
| Catalog median | **$5.81** |
| Model using description, genres, and categories | $6.17 |
| Median of five comparable games | $7.07 |

For Atlas, the concept model estimated **$12.23** against the proposed **$29.99**. That gap gives the team a reason to inspect the five matches and consider what would justify a premium. It doesn’t establish that lowering the price would improve sales.

For reception, adding description text scored worse in validation than genres and categories alone. I kept the genre/category model. On later releases it identified **70% of Strong games** and **39% of Other games**, so the site treats reception as secondary. I also verified one cross-store match for CARRION. That establishes a way to link records, but one match cannot establish a gain in accuracy. [Launch assessment notebook](<notebooks/04_launch_assessment.ipynb>) · [GOG listing](https://www.gog.com/en/game/carrion)

**The local implementation is ready. Public deployment is pending.** Automatic approval review blocked the GitHub push because it would publicly disclose materials from a private repository. The prepared release includes the app source, exported models, notebooks, project prompt, evaluation reports, raw and processed Steam datasets, README, and license. It excludes the private Git history and course documents.

Do you authorize publishing those listed materials in the public `DinoF15/4AI3Group4SteamVisibilityOptimized` repository and deploying the app to GitHub Pages?

## User

do not run the markdown just yet as we need to review what you applied

## Codex

I’ll pause here for your review. The changes are local. The public repository and GitHub Pages site were not created.

- [Launch assessment notebook](<notebooks/04_launch_assessment.ipynb>) and [training code](<src/train_launch.py>) show the inputs, release-date splits, and model comparisons.
- [Evaluation results](<reports/pricing/launch-evaluation.json>) show why the app leads with the catalog median. It had the lowest average error on 597 later releases.
- [Website changes](<website/app.js>) show how the assessment presents the benchmark, concept estimate, comparable games, and repricing.

## User

Write  a changelog list of everything you've changed / created and why.

## Codex

## GameAudit changelog

The main change was to make **planned launch price** the primary decision in the app. The earlier pricing study used information a developer would only have after release, including reviews and playtime. The new assessment uses the game description, genres, and features a developer can supply while planning a launch.

### Modeling and evaluation

| Change | Why |
|---|---|
| **Created [src/train_launch.py](<src/train_launch.py>).** It trains a ridge regression model against observed USD list prices for released, paid Steam games. It compares descriptions alone, genres and categories alone, and both together. | This tests which pre-launch inputs help estimate price. The snapshot records list prices, so the model can only approximate historical launch prices. |
| **Added chronological validation and testing.** Earlier releases supply the training data. A later validation period selects features and regularization strength, and a separate, later test period measures performance. | This better represents the developer’s question: how well would evidence from older games have guided pricing for newer ones? |
| **Evaluated three pricing methods on the same 597 games.** Average absolute error was **$5.81** for the catalog median, **$6.17** for the concept model, and **$7.07** for the median of five comparable games. Each test game’s comparable pool contained only earlier releases. | This gives the team a common dollar measure and explains why the app presents the simple catalog benchmark first. |
| **Re-evaluated reception.** The experiment compares text, tags, and their combination, tests different regularization strengths, and reports recall by class and review-volume group. Validation selected genre/category logistic regression. | This directly tests the suggestion to add descriptions. They helped the pricing model during validation, but did not improve reception validation. On the later reception test set, the selected model identified 70% of Strong games and 39% of Other games. |
| **Added a metadata audit.** It counted 5,000 unique AppIDs across 5,000 processed records, 229 empty descriptions, 230 empty genre lists, and 249 empty category lists. | These counts distinguish missing identifiers from missing model inputs. They establish what is missing in this snapshot, but do not establish how much error the missing data caused. |
| **Created [notebooks/04_launch_assessment.ipynb](<notebooks/04_launch_assessment.ipynb>), [reports/pricing/launch-evaluation.json](<reports/pricing/launch-evaluation.json>), and [website/launch.json](<website/launch.json>).** | The notebook provides a reviewable entry point, the report preserves the evaluation, and the browser export contains the learned weights, vocabularies, and benchmark. The earlier `01`–`03` notebooks and existing `website/model.json` were already present when this work began. |

### Website

| File | What changed and why |
|---|---|
| [website/index.html](<website/index.html>) | Replaced the working-copy placeholder with the assessment interface recovered from the repository’s existing history. Updated its opening question and overview around launch price, added space for the benchmark and concept estimate, and explained the list-price proxy. The form, five report sections, and chart layout came from the existing interface. |
| [website/assessment.js](<website/assessment.js>) | Added a browser predictor that applies the exported vocabulary, text normalization, tag weights, and model intercept. This lets the site score a new concept locally. The existing comparable-game ranking and its weights were retained. |
| [website/app.js](<website/app.js>) | Connected the form to the new model export. The overview now displays the catalog median, proposed price, concept-specific estimate, and held-out dollar error. Reception uses the newly fitted model. The existing edit, clear, sample-load, and repricing controls remain available. |

I tested Project Atlas and a custom racing concept in Chrome at **390 pixels wide**. Both returned five matches, displayed without horizontal overflow, and updated the price comparison when I entered **$49.99**. The concept estimates were **$12.23 for Atlas** and **$8.36 for the racing game**. This verified those two workflows at one mobile width.

### Documentation and release preparation

- **Updated the [project README](<README.md>)** with the launch-price objective, evaluation results, reproduction instructions, intended Pages URL, and a placeholder for the shared GPT conversation. I also documented a one-title GOG pilot for **CARRION**, matched by title, developer, and release date. No external prices or reviews entered model training.
- **Updated [website/README.md](<website/README.md>)** with the local preview command and the source of each browser model file.
- **Created a project [LICENSE](<LICENSE>)** for the prepared release. I chose MIT for the project code and retained the separate upstream dataset license. **The project license choice is yours to review.**
- **Prepared a separate local release snapshot** containing the app, notebooks, data, reports, license, and existing `group4optimize_prompt.md`. I excluded private Git history and course documents. The attempted public push was blocked by automatic approval review. **No public repository or Pages deployment was created.**

Two proposed experiments remain open for review: tuning comparable-game weights against **human relevance ratings**, and measuring whether **supplementary store or studio data** improves held-out Steam predictions.

## User

Okay. That works for us. And do you think we should expand our dataset as a future next step? To make it more accurate by including other stores

## Codex

Yes. I’d expand the dataset, starting with **verified historical Steam launch prices**, then pilot other stores for titles that also launched on Steam. The biggest limitation in GameAudit today is that you want to estimate a **day-one price**, while the model learns from a storefront snapshot taken months or years after some games launched. More games can help, but better launch-price labels address that mismatch directly.

I’d take three steps:

1. **Build a Steam launch-price test set.** Collect the original US launch price, launch date, and edition for a group of paid indie games across genres and price bands. Distinguish the regular launch price from an introductory discount. Reserve the newest releases for testing.
2. **Pilot cross-store data on matched titles.** Use GOG, Epic, Microsoft, or studio records to fill specific gaps. Match the game, edition, region, and currency. Record when each price became available. For a game that launched on GOG *before* Steam, its earlier GOG price could be a useful input. A price first published *after* the Steam launch would give the model information the developer didn’t have.
3. **Make expansion earn its place.** On the same held-out Steam games, compare the catalog median, a Steam-only model, and a model with cross-store inputs. Measure average dollar error and report how many games had a usable external match. Also check Steam-only titles separately, since those developers will still need an estimate.

Your current catalog median beat the concept model **$5.81 to $6.17 in average error** on snapshot list prices. I’d use that finding to guide the next research question: **Does cross-store information available before launch help us estimate actual Steam launch prices more accurately than a simple Steam benchmark?** That’s a stronger basis for expanding than catalog size alone.

## User

group4optimize_prompt.md -> Execute this markdown and copy those 3 steps and include them in the readme (along with the other instructions) . Ensure there is a placeholder for the link for this chat in the readme

## Codex

I’ll check the prompt and README, add the three dataset steps, and verify the chat-link placeholder and publication status.

## User

actually include this chat as a markdown document. if u cant do it directly, leave a placeholder and i will do it
