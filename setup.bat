@echo off
python -m venv venv
call venv\Scripts\activate
pip install --default-timeout=120 -r requirements.txt
echo.
echo Setup finished. Now edit .env, then run seed.bat once.
pause
