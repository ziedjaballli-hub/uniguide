@echo off
chcp 65001 >nul
title UniGuide - acces telephone
cd /d "%~dp0"
echo ============================================================
echo   UniGuide accessible depuis un telephone (meme Wi-Fi)
echo   1) Gardez cette fenetre ouverte
echo   2) Sur le telephone, connecte au MEME Wi-Fi, ouvrez :
echo        http://VOTRE-ADRESSE-IP:8501
echo   Votre adresse IP (ligne "IPv4") :
echo ============================================================
ipconfig | findstr /i "IPv4"
echo.
echo Si Windows demande l'autorisation du pare-feu, cliquez "Autoriser".
echo ============================================================
if not exist ".installe" (
  python -m pip install -r requirements.txt
  echo ok> .installe
)
python -m streamlit run app.py --server.address 0.0.0.0 --server.port 8501
pause
