# Шахматы со Stockfish

Играй с ботом. Stockfish показывает лучший ход: **жёлтым** — какую фигуру двигать, **зелёным** — куда.

## Веб-версия
Открой `index.html` в браузере. Движок грузится с CDN, нужен интернет.

## Windows (Python / exe)

**Просто поиграть** — двойной клик по `play_chess.bat`.
Библиотека `chess` уже лежит в репе (папка `chess/`), **ставить через pip ничего не надо**.
Батник сам скачает `stockfish.exe` и запустит окно.
(Нужен только установленный Python 3 с галочкой «Add Python to PATH».)

**Собрать exe** — запусти `build_exe.bat`. Готовый файл будет в `dist\chess_stockfish.exe`.
Рядом с exe должен лежать `stockfish.exe` (его качает `play_chess.bat`, либо бери с https://stockfishchess.org/download/).

### Файлы
- `chess_stockfish.py` — само приложение (tkinter).
- `play_chess.bat` — запуск в один клик.
- `build_exe.bat` — сборка `.exe` через PyInstaller.
- `index.html` — веб-версия.
