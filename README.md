# GameAudit - Steam Indie Market Visibility

McMaster 4AI3, Group 4. GameAudit is a project to help independent PC game studios compare a game concept with historical Steam titles, assess its price position, and estimate player reception.

Our test client is **Project Atlas**, a co-op survival/crafting game planned for PC at **$29.99 USD**, six months before launch.

[Open GameAudit](https://dinof15.github.io/4AI3Group4SteamVisibilityOptimized/)

[Read the project conversation](CHAT.md)

GPT conversation link: [add shared conversation link here]

## Try the assessment

Load Project Atlas or clear the form to enter your own game. Describe what players do, select genres and features, and enter a planned US dollar price. Open **More Steam categories** for additional choices. Submit the form to explore **Overview**, **Comparable games**, **Pricing**, **Reception**, and **Recommendations**. In Pricing, try another price against the same matches. Use **Edit project** to change the concept and generate new results. The original [project instructions](group4optimize_prompt.md) are included.

## Launch pricing

The form accepts gameplay, genres, features and a proposed USD price. The report shows the catalog benchmark, a concept-specific ridge estimate, five comparable games and their observed list-price range. Developers can try another price in the report. These are August 2025 storefront observations. Actual day-one prices and demand at alternative prices are unknown.

We tested on 597 games released from August 22, 2024 onward. Earlier releases supplied the training data. A separate earlier validation period selected feature sets and regularization. Mean absolute errors in USD were $5.81 for the catalog median, $6.17 for ridge and $7.07 for the five-game median. The catalog median is the primary benchmark. The ridge model uses description, genre and category inputs available to a developer before launch. Historical store descriptions can change after release.

Reception remains secondary. Validation favored genre/category logistic regression over variants with descriptions. Later-release macro F1 was 0.546 versus 0.391 for the majority baseline. Recall was 39% for Other and 70% for Strong. The experiment records review-volume slices, metadata coverage, and all validation settings in [the evaluation report](reports/pricing/launch-evaluation.json).

Run `python src/train_launch.py` from the root or open [the launch notebook](notebooks/04_launch_assessment.ipynb) to reproduce the browser parameters and evaluation. The original final-price regressions remain as retrospective course experiments.

## Supplementary data pilot

We matched Steam AppID 953490 to the standard PC edition of CARRION by title, developer (Phobia Game Studio) and release date (July 23, 2020). GOG lists single-player and horror metadata. This one-title identity check demonstrates a cross-store join. It supplies no measured model improvement or verified historical launch price. [GOG product record](https://www.gog.com/en/game/carrion)

## Data

### Future dataset expansion

1. **Build a Steam launch-price test set.** Collect the original US launch price, launch date, and edition for a group of paid indie games across genres and price bands. Distinguish the regular launch price from an introductory discount. Reserve the newest releases for testing.
2. **Pilot cross-store data on matched titles.** Use GOG, Epic, Microsoft, or studio records to fill specific gaps. Match the game, edition, region, and currency. Record when each price became available. For a game that launched on GOG *before* Steam, its earlier GOG price could be a useful input. A price first published *after* the Steam launch would give the model information the developer didn’t have.
3. **Make expansion earn its place.** On the same held-out Steam games, compare the catalog median, a Steam-only model, and a model with cross-store inputs. Measure average dollar error and report how many games had a usable external match. Also check Steam-only titles separately, since those developers will still need an estimate.

### Current snapshot

Primary source: [Steam Dataset 2025](https://github.com/vintagedon/steam-dataset-2025). The current experiment uses its August/September 2025 **5,000-game sample**, not the full catalog. Source URLs and checksums are recorded in `data/raw/source_manifest.json`.

[SteamDB](https://steamdb.info/) is a reference source for checks where permitted; no automated SteamDB data collection or training integration has been implemented.

| Folder | Contents |
| --- | --- |
| `data/raw/` | Verified upstream `.json.gz` snapshots and source manifest, committed to Git. Extracted `.json` files are recreated locally and ignored. |
| `data/processed/` | Combined and clean pricing CSVs, plus processing manifest, committed to Git. |

See the [data guide](data/README.md) for filters, provenance and reproducibility details. The combined CSV retains the existing notebook schema; descriptions remain in the raw JSON.

## Setup and reproduce the data

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src/restore_data.py
python src/prepare_data.py
```

On macOS/Linux, activate with `source .venv/bin/activate`.

The restoration command uses the committed compressed snapshots when their checksums match; it downloads missing/corrupt compressed copies from the pinned upstream commit. Processing executes the exploration notebook's transformation/export cells without its plots or inspection cells, leaves the notebooks unchanged, and validates the exported records. Run notebooks from `notebooks/` so their relative data paths resolve.

## Website

Serve the static site with `python -m http.server 8000 --directory website` and open http://localhost:8000/. Browser inference uses the two bundled JSON files. The GitHub Pages workflow deploys the website directory.

## License

The project code uses the MIT license. The dataset attribution and license are preserved in data/SOURCE_LICENSE.txt.
