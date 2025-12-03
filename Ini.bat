@echo off
title ROBO MESTRE (Mestre1.3)
color 0A
echo ======================================================
echo   INICIANDO MESTRE 1.3... 
echo   (Pode minimizar esta janela, mas nao feche!)
echo ======================================================
echo.

:: O comando abaixo garante que o terminal use a pasta atual
cd /d "%~dp0"

:: Executa o seu arquivo com o nome correto
python Mestre1.3.py

echo.
echo ======================================================
echo   O ROBO PAROU OU OCORREU UM ERRO.
echo   Verifique a mensagem acima.
echo ======================================================
pause