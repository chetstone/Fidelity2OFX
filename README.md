# F2O (Fidelity CSV to OFX)

This project converts Fidelity CSV downloads into OFX investment files.

This version was adapted to run with Python 3 and on macOS (while still supporting Windows-style usage through config overrides).

## Attribution

Original author: Cal Learner

Original documentation: https://microsoftmoneyoffline.wordpress.com/2024/02/03/cals-fidelity-specific-csv-to-ofx-converter/

Note that Cal is continuing to develop his program. This is a snapshot as of February 2026. Continued syncing with upstream is not planned.

## First Use

1. Install Python 3 and [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Place this project in a working folder.
3. Set up the environment and install dependencies:
   ```bash
   uv venv
   # On macOS/Linux:
   source .venv/bin/activate
   # On Windows:
   # .venv\Scripts\activate
   uv pip install -r requirements.txt
   ```
4. Edit `F2O_cfg.py` if needed (defaults target your `~/Downloads` folder).
5. Before running, set `IGNORE_BEFORE_YYYYMMDD` in `F2O_cfg.py` to the earliest date you want imported.
6. Download both files from Fidelity into `~/Downloads`:
   - Log in to Fidelity.
   - Select `All Accounts`.
   - Select the `Positions` tab.
   - Open the 3-dot menu and choose `Download`.
   - Select the `Activity & Orders` tab.
   - Select the time period you want (`Past 30 days`, `Past 60 days`, etc.).
   - Click the download icon and choose `Download as CSV`.
   - You should have two files in Downloads:
     - `Accounts_History*.csv`
     - `Portfolio_Positions*.csv`
7. Bootstrap the security database (pass 1, no OFX output):
   - Start with a fresh DB file: `cp F2O_DB.csv.seed F2O_DB.csv`
   - Set `AutoGen = 1` in `F2O_cfg.py`
   - Run: `python F2O.py`
   - This pass updates `F2O_DB.csv` and exits before writing OFX files.
8. Review `F2O_DB.csv` with a text editor:
   - Confirm inferred security types are correct.
9. Run actual conversion (pass 2):
   - Set `AutoGen = 0` in `F2O_cfg.py`
   - Run: `python F2O.py`
10. Import generated `Fid*.ofx` files into your finance application.

### If Multiple CSV Files Exist in Downloads

`F2O.py` looks for `Accounts_History*.csv` and `Portfolio_Positions*.csv` and uses the newest matching file in each group based on file creation time.

This means files like `Accounts_History-2.csv` or older `Portfolio_Positions*.csv` can still be present; F2O will usually pick the newest one. If the wrong file is selected, delete/rename older files or set explicit `OVERRIDE_HISTORY_FILES` / `OVERRIDE_POSITIONS_FILES` in `F2O_cfg.py`.

## Subsequent Use

1. Download fresh Fidelity CSV files to `~/Downloads`.
2. Set `IGNORE_BEFORE_YYYYMMDD` in `F2O_cfg.py` to the earliest date you want imported.
3. Keep `AutoGen = 0` for normal operation.
4. Run `python F2O.py`.
5. Import generated `Fid*.ofx` files into your finance application.
6. Keep backups of `F2O_DB.csv`.
7. If Fidelity introduces new symbols, update `F2O_DB.csv` when prompted.

## Naming Reminder

Also note that it is `F2O` and not `F20` (not zero).

## Licensing Status

No license text was found in the source/doc files in this directory.
Until original licensing is confirmed, treat this repository as license-undetermined.
