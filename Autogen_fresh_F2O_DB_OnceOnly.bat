@echo off
if exist %USERPROFILE%\documents\F2O\F2O.py goto cont1
echo The expected %USERPROFILE%\documents\F2O folder does not exist or does not contain F2O.py
echo This batch file expects that you unzipped into that folder.
echo Fix that, and try again
goto done
:cont1
cd %USERPROFILE%\documents\F2O
if exist  F2O_DB.csv goto cont1a
if exist F2O_cfg.py F2O_DB.csv goto cont1a
goto cont2
:cont1a
echo Continuing will replace your existing F2O_DB.csv and F2O_cfg.py files
SET /P AREYOUSURE=Are you sure (Y/[N])?
IF /I "%AREYOUSURE%" NEQ "Y" GOTO done
echo appending existing files to backups just in case
echo ############>>F2O_DB.csv.old_stuff
type F2O_DB.csv>>F2O_DB.csv.old_stuff
echo ############>>F2O_cfg.py.old_stuff
type F2O_cfg.py>>F2O_cfg.py.old_stuff
rem the *old_stuff files are just in case, and those can be deleted.
rem Remember this batch file is only intended to be run once

:cont2
Echo Creating new  F2O_DB.csv file from history and positions data.
echo AutoGen=1 >F2O_cfg.py
echo IGNORE_BEFORE_YYYYMMDD="20200101" #may not be needed>>F2O_cfg.py
rem you may have to MODIFY the next line to match your installation
copy F2O_DB.csv.seed F2O_DB.csv
F2O.py 
if not errorlevel 1 goto happy
echo Python detected an error during execution of f2o.py program. Note error message above.  Holding the info on the screen for up to 120 seconds.
timeout /T 120
goto done
:happy
echo Seems to be good news. Holding the info on the screen for up to 15 seconds.
timeout /T 15

echo

copy 
echo Seems to be good news. Holding the info on the screen for up to 15 seconds.
timeout /T 15

:done