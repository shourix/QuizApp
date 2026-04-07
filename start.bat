@echo off
cd /d %~dp0
python -m streamlit run quiz_app.py
pause