# F2O (Fidelity CSV to OFX)

This project converts Fidelity CSV downloads into OFX investment files.

This version was adapted to run with Python 3 and on macOS (while still supporting Windows-style usage through config overrides).

## First Use

1. Install Python 3.
2. Place this project in a working folder.
3. Edit `F2O_cfg.py` if needed (defaults target your `~/Downloads` folder).
4. Download both files from Fidelity:
   - `Accounts_History*.csv`
   - `Portfolio_Positions*.csv`
5. Prepare `F2O_DB.csv`:
   - Start with the included header-only file, and let F2O prompt/add entries as needed, or
   - Build/update your database using `F2O_DBgather.py` with your historical OFX data.
6. Run:
   - `python3 F2O.py`

## Continual Use

1. Download fresh Fidelity CSV files to `~/Downloads`.
2. Run `python3 F2O.py`.
3. Import generated `Fid*.ofx` files into your finance application.
4. Keep backups of `F2O_DB.csv`.
5. If Fidelity introduces new symbols, update `F2O_DB.csv` when prompted.

## Licensing Status

No license text was found in the source/doc files in this directory.
Until original licensing is confirmed, treat this repository as license-undetermined.
