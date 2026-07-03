@echo off
echo Closing Streamlit/Python processes...
taskkill /F /IM streamlit.exe >nul 2>&1
taskkill /F /IM python.exe >nul 2>&1
echo Done.
pause
