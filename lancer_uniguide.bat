@echo off
chcp 65001 >nul
title UniGuide
cd /d "%~dp0"
echo ============================================
echo   UniGuide - demarrage (ne fermez pas cette fenetre)
echo ============================================
python --version >nul 2>&1
if errorlevel 1 (
  echo Python n'est pas installe. Installez-le depuis https://www.python.org/downloads/
  echo en cochant "Add Python to PATH", puis relancez ce fichier.
  pause
  exit /b
)
if not exist ".installe" (
  echo Premiere utilisation : installation en cours...
  python -m pip install -r requirements.txt
  if errorlevel 1 ( echo Echec de l'installation. & pause & exit /b )
  echo ok> .installe
)
start "" "http://localhost:8501"
python -m streamlit run app.py
pause
