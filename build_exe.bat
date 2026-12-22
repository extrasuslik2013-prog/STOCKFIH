@echo off
REM ============================================================
REM  Сборка chess_stockfish.exe (запускать НА WINDOWS).
REM  Нужен Python в PATH. Соберёт exe в папку dist\.
REM  Stockfish внутрь НЕ зашивается — stockfish.exe должен
REM  лежать рядом с готовым exe (play_chess.bat его качает).
REM ============================================================
chcp 65001 >nul
cd /d "%~dp0"
title Сборка exe

where python >nul 2>nul
if errorlevel 1 (
    echo [!] Python не найден. Поставь с https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [*] Ставлю PyInstaller (нужен только для сборки exe)...
python -m pip install --upgrade pip >nul
python -m pip install pyinstaller

echo [*] Собираю (библиотека chess берётся из папки chess\ рядом)...
python -m PyInstaller --noconfirm --onefile --windowed --name chess_stockfish --paths "." --collect-submodules chess chess_stockfish.py

echo.
echo [*] Готово. Забирай dist\chess_stockfish.exe
echo     Рядом с exe положи stockfish.exe (или запусти play_chess.bat один раз, чтобы он скачался).
pause
