@echo off
title FoodRadar Bot - TecNM Ensenada
color 0A
echo ========================================================
echo                 FOODRADAR BOT - RECOMENDADOR IA
echo ========================================================
echo.
echo Verificando dependencias necesarias (pip)...
pip install -r requirements.txt
echo.
echo ========================================================
echo  Iniciando Bot de Telegram... (Presiona Ctrl+C para salir)
echo ========================================================
echo.
python bot.py
pause
