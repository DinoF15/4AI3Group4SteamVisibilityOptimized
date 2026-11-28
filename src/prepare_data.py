"""Reproduce exploration notebook CSVs without its plotting/display cells."""

import contextlib
import hashlib
import io
import json
import os
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "01_data_exploration.ipynb"
CELLS = [
    2, 11, 14, 15, 25, 26, 27, 28, 31, 36, 40, 41, 42, 44,
    48, 49, 51, 52, 55, 59, 68, 75, 81, 82, 83,
]


def main():
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    namespace = {"json": json, "pd": pd}
    processed = ROOT / "data" / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    original_directory = Path.cwd()
    try:
        os.chdir(NOTEBOOK.parent)
        with contextlib.redirect_stdout(io.StringIO()):
            for index in CELLS:
                cell = notebook["cells"][index]
                if cell["cell_type"] != "code":
                    raise ValueError(f"Notebook structure changed at cell {index}")
                exec(compile("".join(cell["source"]), f"{NOTEBOOK.name}:cell{index}", "exec"), namespace)
    finally:
        os.chdir(original_directory)

    combined = pd.read_csv(processed / "steam_games_combined.csv")
    clean = pd.read_csv(processed / "steam_games_pricing_clean.csv")
    for frame in (combined, clean):
        if frame["appid"].isna().any() or frame["appid"].duplicated().any():
            raise ValueError("Missing or duplicate AppIDs in exported data")
    if not set(clean["appid"]).issubset(set(combined["appid"])):
        raise ValueError("Clean data is not a subset of combined data")
    if not (
        clean["currency"].eq("USD").all()
        and clean["coming_soon"].eq(False).all()
        and clean["potential_price_anomaly"].eq(False).all()
        and clean["final_price"].notna().all()
        and clean["product_classification"].isin(["Game candidate", "Likely game"]).all()
    ):
        raise ValueError("Clean export violates notebook eligibility rules")
    eligible = combined["total_reviews"].ge(10)
    if combined["reliable_recommendation_rate"].notna().ne(eligible).any():
        raise ValueError("Recommendation-rate eligibility mismatch")
    summary = {
        "notebook": str(NOTEBOOK.relative_to(ROOT)),
        "notebook_sha256": hashlib.sha256(NOTEBOOK.read_bytes()).hexdigest(),
        "executed_cell_indices": CELLS,
        "pandas_version": pd.__version__,
        "combined_rows": len(combined),
        "pricing_clean_rows": len(clean),
        "reliable_reception_rows": int(eligible.sum()),
        "exports": {},
    }
    for path in sorted(processed.glob("steam_games_*.csv")):
        summary["exports"][path.name] = {
            "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    (processed / "processing_manifest.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
