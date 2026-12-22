@echo off
REM ============================================================
REM  Запуск шахмат со Stockfish на Windows.
REM  Двойной клик по этому файлу. Делает всё сам:
REM   - создаёт venv
REM   - ставит python-chess
REM   - качает stockfish.exe (если его нет)
REM   - запускает игру
REM ============================================================
chcp 65001 >nul
cd /d "%~dp0"
title Шахматы со Stockfish

REM --- проверка Python ---
where python >nul 2>nul
if errorlevel 1 (
    echo [!] Python не найден. Поставь Python 3 с https://www.python.org/downloads/
    echo     При установке ОБЯЗАТЕЛЬНО галочка "Add Python to PATH".
    pause
    exit /b 1
)

REM --- venv ---
if not exist ".venv\Scripts\python.exe" (
    echo [*] Создаю окружение...
    python -m venv .venv
)
set PY=.venv\Scripts\python.exe

REM --- python-chess ---
"%PY%" -c "import chess" 2>nul
if errorlevel 1 (
    echo [*] Ставлю python-chess...
    "%PY%" -m pip install --upgrade pip >nul
    "%PY%" -m pip install chess
)

REM --- Stockfish ---
if not exist "stockfish.exe" (
    echo [*] Скачиваю Stockfish...
    curl -L -o sf.zip "https://github.com/official-stockfish/Stockfish/releases/download/sf_17.1/stockfish-windows-x86-64-avx2.zip"
    if errorlevel 1 (
        echo [!] Не скачалось. Скачай вручную с https://stockfishchess.org/download/
        echo     и положи stockfish.exe рядом с этим файлом.
        pause
        exit /b 1
    )
    echo [*] Распаковываю...
    powershell -NoProfile -Command "Expand-Archive -Force 'sf.zip' 'sf_tmp'"
    for /r "sf_tmp" %%f in (stockfish*.exe) do copy /y "%%f" "stockfish.exe" >nul
    del sf.zip
    rmdir /s /q sf_tmp
)

echo [*] Поехали!
"%PY%" chess_stockfish.py
if errorlevel 1 pause
