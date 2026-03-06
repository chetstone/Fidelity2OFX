import os

# Optional local overrides for F2O.py
IGNORE_BEFORE_YYYYMMDD = "20200101"
DEBUG = 0
AutoGen = 0

# Use the current user's Downloads folder on macOS/Linux/Windows.
_downloads = os.path.join(os.path.expanduser("~"), "Downloads")
OVERRIDE_HISTORY_FILES = os.path.join(_downloads, "Accounts_History*.csv")
OVERRIDE_POSITIONS_FILES = os.path.join(_downloads, "Portfolio_Positions*.csv")
OVERRIDE_WRITE_FOLDER = _downloads + os.sep
