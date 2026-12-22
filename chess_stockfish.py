#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Шахматы со Stockfish — десктопная версия (tkinter).
Жёлтый = какую фигуру двигать. Зелёный = куда ходить.

Нужно:
  pip install chess
  stockfish.exe рядом со скриптом (или в PATH).
Проще всего запускать через play_chess.bat — он всё поставит сам.
"""

import os
import sys
import glob
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox

try:
    import chess
    import chess.engine
except ImportError:
    print("Нет модуля 'chess'. Установи:  pip install chess")
    sys.exit(1)

# ---------- внешний вид ----------
SQ = 70                       # размер клетки, px
LIGHT = "#eeeed2"
DARK = "#769656"
C_FROM = "#f4e04d"            # жёлтый — фигура
C_TO = "#49d14b"              # зелёный — куда
C_SEL = "#6fb7ff"            # выбранная фигура
C_DOT = "#00000033"

GLYPH = {
    (chess.PAWN, True): "♙",   (chess.PAWN, False): "♟",
    (chess.KNIGHT, True): "♘", (chess.KNIGHT, False): "♞",
    (chess.BISHOP, True): "♗", (chess.BISHOP, False): "♝",
    (chess.ROOK, True): "♖",   (chess.ROOK, False): "♜",
    (chess.QUEEN, True): "♕",  (chess.QUEEN, False): "♛",
    (chess.KING, True): "♔",   (chess.KING, False): "♚",
}
PIECE_RU = {chess.PAWN: "пешкой", chess.KNIGHT: "конём", chess.BISHOP: "слоном",
            chess.ROOK: "ладьёй", chess.QUEEN: "ферзём", chess.KING: "королём"}


def find_stockfish():
    """Ищем движок рядом со скриптом, потом в PATH."""
    here = os.path.dirname(os.path.abspath(sys.argv[0]))
    names = ["stockfish.exe", "stockfish"]
    for n in names:
        p = os.path.join(here, n)
        if os.path.isfile(p):
            return p
    # что-нибудь вида stockfish-windows-*.exe рядом
    for pat in ("stockfish*.exe", "stockfish*"):
        hits = glob.glob(os.path.join(here, pat))
        for h in hits:
            if os.path.isfile(h):
                return h
    # в PATH
    from shutil import which
    for n in names:
        w = which(n)
        if w:
            return w
    return None


class ChessApp:
    def __init__(self, root):
        self.root = root
        root.title("Шахматы со Stockfish")
        root.configure(bg="#1f1f24")
        root.resizable(False, False)

        self.board = chess.Board()
        self.user_white = True
        self.selected = None          # chess.Square или None
        self.legal_targets = set()
        self.hint_from = None
        self.hint_to = None
        self.thinking = False
        self.engine = None
        self.q = queue.Queue()        # результаты из потока движка

        # ---- доска ----
        left = tk.Frame(root, bg="#1f1f24")
        left.grid(row=0, column=0, padx=16, pady=16)
        self.canvas = tk.Canvas(left, width=SQ * 8, height=SQ * 8,
                                highlightthickness=0, bg="#1f1f24")
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.on_click)
        self.status = tk.Label(left, text="Запуск движка…", bg="#1f1f24",
                               fg="#9a9aa3", font=("Segoe UI", 11))
        self.status.pack(pady=(10, 0))
        legend = tk.Label(left, text="■ жёлтый — фигуру двигать     ■ зелёный — куда ходить",
                          bg="#1f1f24", fg="#9a9aa3", font=("Segoe UI", 9))
        legend.pack()

        # ---- панель ----
        p = tk.Frame(root, bg="#2a2a31")
        p.grid(row=0, column=1, padx=(0, 16), pady=16, sticky="n")
        pad = {"padx": 14, "pady": 6}

        tk.Label(p, text="Шахматы со Stockfish", bg="#2a2a31", fg="#e8e8ea",
                 font=("Segoe UI", 14, "bold")).grid(row=0, column=0, columnspan=2, **pad)

        tk.Label(p, text="Играешь за:", bg="#2a2a31", fg="#9a9aa3").grid(row=1, column=0, sticky="w", **pad)
        self.side_var = tk.StringVar(value="Белых")
        ttk.Combobox(p, textvariable=self.side_var, values=["Белых", "Чёрных"],
                     state="readonly", width=12).grid(row=1, column=1, **pad)

        tk.Label(p, text="Сила бота (0–20):", bg="#2a2a31", fg="#9a9aa3").grid(row=2, column=0, sticky="w", **pad)
        self.skill = tk.IntVar(value=10)
        tk.Scale(p, from_=0, to=20, orient="horizontal", variable=self.skill,
                 bg="#2a2a31", fg="#e8e8ea", highlightthickness=0,
                 troughcolor="#1c1c22").grid(row=2, column=1, **pad)

        tk.Label(p, text="Глубина:", bg="#2a2a31", fg="#9a9aa3").grid(row=3, column=0, sticky="w", **pad)
        self.depth = tk.IntVar(value=12)
        tk.Scale(p, from_=4, to=20, orient="horizontal", variable=self.depth,
                 bg="#2a2a31", fg="#e8e8ea", highlightthickness=0,
                 troughcolor="#1c1c22").grid(row=3, column=1, **pad)

        self.hint_btn = tk.Button(p, text="💡 Подсказка (лучший ход)", command=self.show_hint,
                                  bg="#3a7bd5", fg="white", relief="flat", font=("Segoe UI", 11))
        self.hint_btn.grid(row=4, column=0, columnspan=2, sticky="we", **pad)

        self.hint_lbl = tk.Label(p, text="Нажми «Подсказка», чтобы Stockfish показал лучший ход.",
                                 bg="#1c1c22", fg="#e8e8ea", font=("Segoe UI", 10),
                                 wraplength=220, justify="left")
        self.hint_lbl.grid(row=5, column=0, columnspan=2, sticky="we", **pad)

        bf = tk.Frame(p, bg="#2a2a31")
        bf.grid(row=6, column=0, columnspan=2, **pad)
        tk.Button(bf, text="Новая партия", command=self.new_game, bg="#45454f",
                  fg="white", relief="flat").pack(side="left", padx=4)
        tk.Button(bf, text="Отменить ход", command=self.undo, bg="#45454f",
                  fg="white", relief="flat").pack(side="left", padx=4)

        self.side_var.trace_add("write", lambda *_: self.new_game())

        self.draw()
        self.root.after(100, self.poll_queue)
        self.start_engine()

    # ---------- движок ----------
    def start_engine(self):
        path = find_stockfish()
        if not path:
            self.status.config(text="⚠ Не найден stockfish.exe (положи рядом со скриптом).")
            messagebox.showwarning(
                "Нет движка",
                "Не найден Stockfish.\n\nПоложи stockfish.exe в ту же папку, "
                "что и этот скрипт, или запусти через play_chess.bat — он скачает сам.")
            return
        try:
            self.engine = chess.engine.SimpleEngine.popen_uci(path)
            self.status.config(text="Движок готов. Твой ход." if self.user_white else "Движок готов.")
            if not self.user_white:
                self.bot_move()
        except Exception as e:
            self.status.config(text="⚠ Движок не запустился.")
            messagebox.showerror("Ошибка движка", str(e))

    def _engine_go(self, kind, skill, depth):
        """Выполняется в отдельном потоке — tkinter трогать нельзя."""
        try:
            self.engine.configure({"Skill Level": int(skill)})
            result = self.engine.play(self.board, chess.engine.Limit(depth=int(depth)))
            self.q.put((kind, result.move))
        except Exception as e:
            self.q.put(("error", str(e)))

    def poll_queue(self):
        try:
            while True:
                kind, data = self.q.get_nowait()
                self.thinking = False
                if kind == "error":
                    messagebox.showerror("Ошибка движка", str(data))
                elif kind == "bot" and data is not None:
                    self.board.push(data)
                    self.hint_from = self.hint_to = None
                    self.draw()
                    self.update_status()
                elif kind == "hint" and data is not None:
                    self.hint_from = data.from_square
                    self.hint_to = data.to_square
                    piece = self.board.piece_at(data.from_square)
                    name = PIECE_RU.get(piece.piece_type, "фигурой") if piece else "фигурой"
                    f = chess.square_name(data.from_square)
                    t = chess.square_name(data.to_square)
                    self.hint_lbl.config(text=f"Лучший ход: двигай {name} с {f} → {t}.")
                    self.draw()
                    self.update_status()
        except queue.Empty:
            pass
        self.root.after(80, self.poll_queue)

    def bot_move(self):
        if not self.engine or self.board.is_game_over() or self.thinking:
            return
        self.thinking = True
        self.status.config(text="Бот думает…")
        threading.Thread(target=self._engine_go,
                         args=("bot", self.skill.get(), self.depth.get()),
                         daemon=True).start()

    def show_hint(self):
        if not self.engine or self.board.is_game_over() or self.thinking:
            return
        self.thinking = True
        self.hint_lbl.config(text="Stockfish считает…")
        self.status.config(text="Анализ…")
        # подсказка — всегда максимальной силой (skill 20)
        threading.Thread(target=self._engine_go,
                         args=("hint", 20, self.depth.get()),
                         daemon=True).start()

    # ---------- отрисовка ----------
    def draw(self):
        self.canvas.delete("all")
        for rank in range(8):
            for file in range(8):
                # экранные координаты с учётом стороны
                if self.user_white:
                    sq = chess.square(file, 7 - rank)
                else:
                    sq = chess.square(7 - file, rank)
                x0, y0 = file * SQ, rank * SQ
                x1, y1 = x0 + SQ, y0 + SQ
                color = LIGHT if (file + rank) % 2 == 0 else DARK
                if sq == self.hint_from:
                    color = C_FROM
                elif sq == self.hint_to:
                    color = C_TO
                elif sq == self.selected:
                    color = C_SEL
                self.canvas.create_rectangle(x0, y0, x1, y1, fill=color, outline="")

                if sq in self.legal_targets:
                    self.canvas.create_oval(x0 + SQ * 0.36, y0 + SQ * 0.36,
                                            x1 - SQ * 0.36, y1 - SQ * 0.36,
                                            fill="#00000030", outline="")

                piece = self.board.piece_at(sq)
                if piece:
                    self.canvas.create_text(
                        x0 + SQ / 2, y0 + SQ / 2,
                        text=GLYPH[(piece.piece_type, piece.color)],
                        font=("Segoe UI Symbol", int(SQ * 0.62)),
                        fill="#ffffff" if piece.color else "#111111")

    def square_at(self, x, y):
        file, rank = x // SQ, y // SQ
        if not (0 <= file < 8 and 0 <= rank < 8):
            return None
        if self.user_white:
            return chess.square(int(file), int(7 - rank))
        return chess.square(int(7 - file), int(rank))

    # ---------- взаимодействие ----------
    def on_click(self, event):
        if self.thinking or self.board.is_game_over():
            return
        my_turn = (self.board.turn == chess.WHITE) == self.user_white
        if not my_turn:
            return
        sq = self.square_at(event.x, event.y)
        if sq is None:
            return
        piece = self.board.piece_at(sq)

        if self.selected is not None:
            move = chess.Move(self.selected, sq)
            # авто-превращение в ферзя
            if chess.Move(self.selected, sq, promotion=chess.QUEEN) in self.board.legal_moves:
                move = chess.Move(self.selected, sq, promotion=chess.QUEEN)
            if move in self.board.legal_moves:
                self.board.push(move)
                self.selected = None
                self.legal_targets = set()
                self.hint_from = self.hint_to = None
                self.draw()
                self.update_status()
                if not self.board.is_game_over():
                    self.root.after(250, self.bot_move)
                return
            if piece and (piece.color == self.board.turn):
                self.select(sq)
                return
            self.selected = None
            self.legal_targets = set()
            self.draw()
            return

        if piece and piece.color == self.board.turn:
            self.select(sq)

    def select(self, sq):
        self.selected = sq
        self.legal_targets = {m.to_square for m in self.board.legal_moves if m.from_square == sq}
        self.draw()

    # ---------- кнопки ----------
    def new_game(self):
        self.user_white = (self.side_var.get() == "Белых")
        self.board.reset()
        self.selected = None
        self.legal_targets = set()
        self.hint_from = self.hint_to = None
        self.draw()
        self.update_status()
        if self.engine and not self.user_white:
            self.root.after(300, self.bot_move)

    def undo(self):
        # отменяем свой ход и ответ бота
        if len(self.board.move_stack) >= 1:
            self.board.pop()
        if len(self.board.move_stack) >= 1:
            self.board.pop()
        self.selected = None
        self.legal_targets = set()
        self.hint_from = self.hint_to = None
        self.draw()
        self.update_status()

    def update_status(self):
        if self.board.is_game_over():
            r = self.board.result()
            if self.board.is_checkmate():
                winner = "Чёрные" if self.board.turn == chess.WHITE else "Белые"
                self.status.config(text=f"Мат! {winner} победили. ({r})")
            else:
                self.status.config(text=f"Партия окончена: {r}")
            return
        turn = "Белых" if self.board.turn == chess.WHITE else "Чёрных"
        mine = (self.board.turn == chess.WHITE) == self.user_white
        tail = " (твой ход)" if mine else " (ход бота)"
        check = " — ШАХ!" if self.board.is_check() else ""
        self.status.config(text=f"Ход {turn}{tail}{check}")

    def on_close(self):
        try:
            if self.engine:
                self.engine.quit()
        except Exception:
            pass
        self.root.destroy()


def main():
    root = tk.Tk()
    app = ChessApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
