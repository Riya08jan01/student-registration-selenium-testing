@echo off
REM No administrator rights needed: --user installs into your own profile.
python -m pip install --user -r requirements.txt
python run_tests.py --open
pause
