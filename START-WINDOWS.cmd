@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "ZPD_PRIVATE_RUNTIME=1"
set "SCRIPT=geo-lm\scripts\palaist.py"
if not exist "%SCRIPT%" goto :extract
set "installed="
:find_python
set "exe="
set "ver="
for %%V in (3.12 3.13 3.11) do (
    py -%%V -c "import struct,venv; assert struct.calcsize('P') == 8" >nul 2>nul
    if not errorlevel 1 (
        set "exe=py"
        set "ver=-%%V"
        goto :ready
    )
)
if exist "%LocalAppData%\Programs\Python\Python312\python.exe" (
    set "exe=%LocalAppData%\Programs\Python\Python312\python.exe"
    goto :probe
)
for /f "delims=" %%P in ('where python.exe 2^>nul ^| findstr /i /v /c:"\Microsoft\WindowsApps\"') do (
    set "exe=%%P"
    goto :probe
)
goto :need_python
:probe
"%exe%" -c "import sys,struct,venv; assert (3,11) <= sys.version_info[:2] <= (3,13) and struct.calcsize('P') == 8" >nul 2>nul
if not errorlevel 1 goto :ready
:need_python
if defined installed goto :manual
where winget.exe >nul 2>nul || goto :manual
choice /c YN /m "Install Python 3.12 for your Windows account using WinGet?"
if errorlevel 2 goto :cancel
if errorlevel 1 goto :install
goto :cancel
:install
winget install --id Python.Python.3.12 --exact --source winget --scope user
if errorlevel 1 goto :manual
set "installed=1"
goto :find_python
:ready
if not "%~1"=="" goto :command
echo Preparing the local runtime for the automatic training queue...
"%exe%" %ver% "%SCRIPT%" --setup
if errorlevel 1 goto :failed
echo Starting or resuming the 12-hour queue. Press Ctrl+C to stop early.
".venv-zpd\Scripts\python.exe" -u "geo-lm\scripts\overnight.py"
if errorlevel 1 goto :failed
pause
goto :cancel
:command
if /i "%~1"=="--wizard" goto :wizard
"%exe%" %ver% "%SCRIPT%" %*
set "rc=%errorlevel%"
popd
exit /b %rc%
:wizard
"%exe%" %ver% "%SCRIPT%"
set "rc=%errorlevel%"
popd
exit /b %rc%
:manual
echo Install 64-bit Python 3.12 from https://www.python.org/downloads/windows/
echo Then double-click START-WINDOWS.cmd again.
goto :failed
:extract
echo Right-click the ZIP, select Extract All and open START-WINDOWS.cmd in the extracted folder.
:failed
pause
popd
exit /b 1
:cancel
popd
exit /b 0
