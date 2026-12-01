@echo off
title HR Policy Assistant - Streamlit Server
cd /d "%~dp0"
echo ========================================================
echo   Starting Enterprise HR Policy Assistant (Streamlit)
echo ========================================================
echo.
echo Running at http://localhost:8501
echo Press Ctrl+C to stop the server.
echo.
streamlit run ui/app.py --server.port 8501 --server.address localhost
pause

