@echo off
TITLE DermaFusion AI - Startup Script
echo ========================================================
echo Starting DermaFusion AI Web Application...
echo ========================================================

:: Check for virtual environment
if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment (venv)...
    call venv\Scripts\activate.bat
) else (
    echo [WARNING] No virtual environment found at venv\. Using global Python environment.
)

:: Initialize database and demo data if needed
echo Initializing database schema and demo records...
python scripts/initialize_database.py
python scripts/generate_demo_data.py

echo.
echo Launching Streamlit application...
streamlit run app.py

pause
