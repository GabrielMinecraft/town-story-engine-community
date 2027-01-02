@echo off
setlocal DisableDelayedExpansion
title Town Story Engine - Setup
echo Town Story Engine - Windows setup
echo.
pushd "%~dp0" || goto incomplete
call :install
set "result=%errorlevel%"
popd
exit /b %result%

:install
if not exist "setup_check.py" goto incomplete
if not exist "TUTORIAL.md" goto incomplete
echo This checks for Python, the engine's Python packages, FFmpeg and Blender.
echo It installs missing tools using Windows Package Manager and pip, accepting
echo the package and source agreements. Blender is a large download.
echo You may see a Windows permission prompt. No video will be made yet.
echo.
choice /c YN /n /m "Start setup? [Y/N] "
if not "%errorlevel%"=="1" exit /b 0

rem Include WinGet's links even if this window predates the FFmpeg install.
set "PATH=%PATH%;%LOCALAPPDATA%\Microsoft\WinGet\Links"
call :findPython
if defined pythonCmd goto setup
where winget.exe >nul 2>&1 || goto noWinget
echo Installing Python 3.12...
winget.exe install -e --id Python.Python.3.12 --source winget --accept-source-agreements --accept-package-agreements
rem The installer can succeed without refreshing this window's PATH.
set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%ProgramFiles%\Python312;%PATH%"
call :findPython
if not defined pythonCmd goto noPython

:setup
echo Checking the rest of the tools...
%pythonCmd% setup_check.py --fix --interactive
if not "%errorlevel%"=="0" goto failed
echo.
echo Opening the tutorial. Continue at Part 3: open this folder in Claude
echo and type "set me up" to choose a voice and make your test video.
echo If you installed new programs, quit and reopen Claude first.
start "" notepad.exe "%CD%\TUTORIAL.md"
pause
exit /b 0

:findPython
set "pythonCmd="
rem Skip the Microsoft Store shortcut: probing it can open the Store.
for /f "delims=" %%P in ('where python.exe 2^>nul ^| findstr /i /v /l /c:"\Microsoft\WindowsApps\python.exe"') do (
    "%%P" -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
    if not errorlevel 1 (
        set pythonCmd="%%P"
        exit /b 0
    )
)
py.exe -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if not errorlevel 1 set "pythonCmd=py.exe -3"
exit /b 0

:incomplete
echo Please right-click the downloaded ZIP, choose Extract All, then open
echo Install.cmd in the extracted folder next to setup_check.py.
goto stop

:noWinget
echo Get or update App Installer in the Microsoft Store, then try again.
goto stop

:noPython
echo Windows could not find Python 3.10 or newer. Try reopening Install.cmd.
echo If needed, install Python 3.12 from https://www.python.org/downloads/
echo and tick "Add python.exe to PATH" before trying again.
goto stop

:failed
echo Setup has not finished. Check the messages above for what to fix.
echo If Windows just installed a program, close this window and try again.
echo You can also open this folder in Claude and type "set me up".
:stop
pause
exit /b 1
