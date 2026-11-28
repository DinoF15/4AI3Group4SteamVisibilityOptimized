# Project data

The local folders follow `notebooks/01_data_exploration.ipynb`. The two raw compressed snapshots, source manifest, processed CSVs and processing manifest are tracked in Git. Extracted raw JSON files remain local and ignored; recreate them with the restoration command.

## raw/

- `steam_2025_5k-dataset-games_20250831.json`: original game/app records.
- `steam_2025_5k-dataset-reviews_20250901.json`: original review summaries and sampled reviews.
- Matching `.json.gz` files: unchanged upstream compressed downloads, verified against Git LFS SHA-256 hashes.
- `source_manifest.json`: pinned source URLs, commit, sizes, hashes and retrieval timestamp.

Source: https://github.com/vintagedon/steam-dataset-2025, commit `4a8b5703ca837ba8023621f8018d9fdf18598373`. These are the exact filenames referenced by the notebooks. No SteamDB data was downloaded.

The upstream license is retained in [SOURCE_LICENSE.txt](SOURCE_LICENSE.txt). CSVs and compressed snapshots preserve their exact bytes in Git so the recorded checksums remain useful after checkout.

## processed/

- `steam_games_combined.csv`: 5,000 successful base-game records, flattened and joined with lifetime review totals and sampled engagement. Contains cleaned genre/category fields, prices, release metadata and notebook classification/anomaly flags.
- `steam_games_pricing_clean.csv`: 3,461 records after the notebook's USD, released, product-classification and six-AppID price-anomaly filters. Includes free games, following the notebook.
- `processing_manifest.json`: notebook hash, executed code-cell indices, pandas version, counts and export hashes.

The combined table contains 1,777 records with at least 10 lifetime reviews and a populated reliable recommendation rate. No new classification targets or train/test splits have been introduced. Raw descriptions remain available in the source JSON; the existing combined CSV does not export them.

## Recreate from the repository root

```powershell
python src/restore_data.py
python src/prepare_data.py
```

The first command uses verified local compressed snapshots, downloading from the pinned upstream commit only if they are missing or fail checksum verification. The second executes the exploration notebook's existing transformation/export cells, skipping plots and inspection-only cells. It requires pandas, validates exported eligibility and unique AppIDs, and leaves both notebooks unchanged. Selection is tied to the current notebook layout; update it if transformation cells move or change.

The notebook's USD filter is currency selection, not exchange-rate conversion. Engagement summaries come from sampled individual reviews; recommendation rates use the source query summaries. The notebook's non-game/likely-game classifications and hard-coded anomaly exclusions are reproduced as supplied, not newly validated.

## external/

Reserved for additional third-party sources. Currently empty.

## Reduced-model inputs

The next retrieval step reads descriptions from the raw game JSON and joins by AppID. The reception step uses genre/category indicators from the combined CSV, for released games with at least 10 reviews. At an 80% positive threshold, the current eligible cohort contains 988 Strong and 789 Other games. These are proposed labels, not trained model results. Do not filter all reception/retrieval records through the USD pricing subset. Existing exports and preparation rules are preserved.
