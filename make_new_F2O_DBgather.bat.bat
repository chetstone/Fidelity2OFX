@echo off
rem only tested for case where only one xfr folder exists.
if exist %USERPROFILE%\documents\F2O goto cont1
echo The expected %USERPROFILE%\documents\F2O folder does not exist.
echo Did you use zero rather than oh (F20 vs F2O)?
goto no_gather_file2
:cont1
cd %USERPROFILE%\documents\F2O
if not exist F2O_DBgather.py goto no_gather_file
echo Looking for your PocketSense xfr folder, so this may take a while:
dir c:\xfr /s /b >F2O_temp_file.tmp
IF ERRORLEVEL 1 (
  echo Failed to find the PocketSense xfr folder, so aborting
  timeout 60
  exit /b
) else (
  echo Success so far. We appear to have found PocketSense xfr folder
)

rem type F2O_temp_file.tmp
set /p Buildbb=<F2O_temp_file.tmp
del F2O_temp_file.tmp
rem echo set Buildbb2=%Buildbb%>F2O_DBgather.bat
echo cd "%%USERPROFILE%%\documents\F2O">F2O_DBgather.bat
echo python F2O_DBgather.py "%Buildbb%" %%1>>F2O_DBgather.bat
echo pause
echo Wrote new customized %%USERPROFILE%%\documents\F2O\F2O_DBgather.bat
rem echo on
dir F2O_DBgather.bat
pause
goto done

:no_gather_file
echo We expected %USERPROFILE%\documents\F2O\F2O_DBgather.py to exist, but it does not.

:no_gather_file2
echo Nothing done.
echo on
dir F2O_DB.csv
pause

:done