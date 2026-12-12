#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MINI CONSOLE — мини-приставка для терминала на iPhone.
Работает в a-Shell, iSH, Pythonista и любом Python 3 без доп. библиотек.

Запуск:  python3 mini_console.py

Игры: Змейка, 2048, Крестики-нолики, Сапёр, Угадай число,
      Камень-ножницы-бумага. Управление — буквами W A S D
      (удобно на экранной клавиатуре), ввод подтверждается Enter.
"""
import json
import os
import random
import sys
import time

# ───────────────────────── оформление ─────────────────────────
RST = "\033[0m"


def col(code, s):
    return f"\033[{code}m{s}{RST}"


def red(s): return col("1;31", s)
def grn(s): return col("1;32", s)
def yel(s): return col("1;33", s)
def blu(s): return col("1;34", s)
def mag(s): return col("1;35", s)
def cyn(s): return col("1;36", s)
def dim(s): return col("2", s)
def bold(s): return col("1", s)


def clear():
    print("\033[2J\033[H", end="", flush=True)


def ask(prompt="> "):
    try:
        return input(prompt).strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return "q"


def pause(msg="Enter — в меню"):
    ask(dim(msg + " "))


def header(title):
    clear()
    line = "═" * 32
    print(cyn("╔" + line + "╗"))
    print(cyn("║") + bold(title.center(32)) + cyn("║"))
    print(cyn("╚" + line + "╝"))


# ───────────────────────── рекорды ─────────────────────────
def _scores_path():
    for d in ("~/Documents", "~"):
        p = os.path.expanduser(d)
        if os.path.isdir(p) and os.access(p, os.W_OK):
            return os.path.join(p, ".mini_console_scores.json")
    return None


SCORES_FILE = _scores_path()


def load_scores():
    try:
        with open(SCORES_FILE) as f:
            return json.load(f)
    except Exception:
        return {}


SCORES = load_scores()


def record(game, value, higher_better=True):
    """Сохраняет рекорд. Возвращает True, если он новый."""
    old = SCORES.get(game)
    better = old is None or (value > old if higher_better else value < old)
    if better:
        SCORES[game] = value
        try:
            with open(SCORES_FILE, "w") as f:
                json.dump(SCORES, f)
        except Exception:
            pass
    return better


# ───────────────────────── ЗМЕЙКА ─────────────────────────
class Snake:
    DIRS = {"w": (-1, 0), "s": (1, 0), "a": (0, -1), "d": (0, 1)}

    def __init__(self, w=16, h=10):
        self.w, self.h = w, h
        self.body = [(h // 2, w // 2 - i) for i in range(3)]
        self.dir = (0, 1)
        self.score = 0
        self.alive = True
        self.place_food()

    def place_food(self):
        free = [(r, c) for r in range(self.h) for c in range(self.w)
                if (r, c) not in self.body]
        self.food = random.choice(free) if free else None

    def turn(self, key):
        d = self.DIRS.get(key)
        if d and (d[0] != -self.dir[0] or d[1] != -self.dir[1]):
            self.dir = d

    def step(self):
        hr, hc = self.body[0]
        nxt = (hr + self.dir[0], hc + self.dir[1])
        if not (0 <= nxt[0] < self.h and 0 <= nxt[1] < self.w) \
                or nxt in self.body[:-1]:
            self.alive = False
            return
        self.body.insert(0, nxt)
        if nxt == self.food:
            self.score += 10
            self.place_food()
        else:
            self.body.pop()

    def cell(self, r, c):
        if (r, c) == self.body[0]:
            return "@"
        if (r, c) in self.body:
            return "o"
        if (r, c) == self.food:
            return "*"
        return "."


def snake_text():
    """Пошаговая змейка: работает в любом терминале."""
    g = Snake()
    while g.alive:
        header("ЗМЕЙКА  (пошаговая)")
        print(f" Очки: {yel(g.score)}   Рекорд: {SCORES.get('snake', 0)}")
        print(" " + cyn("+" + "-" * g.w + "+"))
        for r in range(g.h):
            row = ""
            for c in range(g.w):
                ch = g.cell(r, c)
                row += {"@": grn("@"), "o": grn("o"),
                        "*": red("*"), ".": dim(".")}[ch]
            print(" " + cyn("|") + row + cyn("|"))
        print(" " + cyn("+" + "-" * g.w + "+"))
        print(dim(" wasd = ход, можно серией: ddsw"))
        print(dim(" Enter = шаг вперёд, q = выход"))
        cmd = ask()
        if cmd == "q":
            break
        for ch in (cmd or " "):
            g.turn(ch)
            g.step()
            if not g.alive:
                break
    finish_snake(g)


def snake_curses():
    """Змейка в реальном времени (нужен модуль curses — есть в iSH)."""
    import curses

    def run(scr):
        curses.curs_set(0)
        scr.timeout(160)
        try:
            curses.start_color()
            curses.use_default_colors()
            curses.init_pair(1, curses.COLOR_GREEN, -1)
            curses.init_pair(2, curses.COLOR_RED, -1)
            curses.init_pair(3, curses.COLOR_CYAN, -1)
        except Exception:
            pass
        g = Snake()
        keymap = {curses.KEY_UP: "w", curses.KEY_DOWN: "s",
                  curses.KEY_LEFT: "a", curses.KEY_RIGHT: "d"}
        while g.alive:
            scr.erase()
            try:
                scr.addstr(0, 0, f" ЗМЕЙКА  Очки: {g.score}  (q-выход)")
                scr.addstr(1, 0, "+" + "-" * g.w + "+", curses.color_pair(3))
                for r in range(g.h):
                    scr.addstr(r + 2, 0, "|", curses.color_pair(3))
                    for c in range(g.w):
                        ch = g.cell(r, c)
                        attr = {"@": curses.color_pair(1) | curses.A_BOLD,
                                "o": curses.color_pair(1),
                                "*": curses.color_pair(2) | curses.A_BOLD,
                                ".": curses.A_DIM}[ch]
                        scr.addstr(r + 2, c + 1, ch, attr)
                    scr.addstr(r + 2, g.w + 1, "|", curses.color_pair(3))
                scr.addstr(g.h + 2, 0, "+" + "-" * g.w + "+",
                           curses.color_pair(3))
            except curses.error:
                pass
            scr.refresh()
            k = scr.getch()
            if k in (ord("q"), ord("Q")):
                break
            if k in keymap:
                g.turn(keymap[k])
            elif 0 <= k < 256:
                g.turn(chr(k).lower())
            g.step()
            scr.timeout(max(70, 160 - g.score // 2))
        return g

    g = curses.wrapper(run)
    finish_snake(g)


def finish_snake(g):
    header("ЗМЕЙКА")
    print(f"\n  Игра окончена! Очки: {yel(g.score)}")
    if g.score and record("snake", g.score):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


def snake_menu():
    header("ЗМЕЙКА")
    print("  1  Реальное время (iSH / curses)")
    print("  2  Пошаговая (работает везде)")
    m = ask()
    if m == "1":
        try:
            snake_curses()
            return
        except Exception as e:
            print(red(f"  curses недоступен ({e.__class__.__name__})."))
            print("  Запускаю пошаговый режим…")
            time.sleep(1.5)
    if m in ("1", "2"):
        snake_text()


# ───────────────────────── 2048 ─────────────────────────
TILE_COLORS = {2: "37", 4: "1;37", 8: "33", 16: "1;33", 32: "31",
               64: "1;31", 128: "35", 256: "1;35", 512: "36",
               1024: "1;36", 2048: "1;32"}


def game_2048():
    n = 4
    b = [[0] * n for _ in range(n)]
    score = 0

    def add_tile():
        empty = [(r, c) for r in range(n) for c in range(n) if not b[r][c]]
        if empty:
            r, c = random.choice(empty)
            b[r][c] = 4 if random.random() < 0.1 else 2

    def lines(d):
        rng = list(range(n))
        rev = rng[::-1]
        if d == "a": return [[(r, c) for c in rng] for r in rng]
        if d == "d": return [[(r, c) for c in rev] for r in rng]
        if d == "w": return [[(r, c) for r in rng] for c in rng]
        return [[(r, c) for r in rev] for c in rng]

    def move(d):
        nonlocal score
        moved = False
        for line in lines(d):
            vals = [b[r][c] for r, c in line if b[r][c]]
            out, i = [], 0
            while i < len(vals):
                if i + 1 < len(vals) and vals[i] == vals[i + 1]:
                    out.append(vals[i] * 2)
                    score += vals[i] * 2
                    i += 2
                else:
                    out.append(vals[i])
                    i += 1
            out += [0] * (n - len(out))
            for (r, c), v in zip(line, out):
                if b[r][c] != v:
                    b[r][c] = v
                    moved = True
        return moved

    def can_move():
        for r in range(n):
            for c in range(n):
                if not b[r][c]:
                    return True
                if c + 1 < n and b[r][c] == b[r][c + 1]:
                    return True
                if r + 1 < n and b[r][c] == b[r + 1][c]:
                    return True
        return False

    add_tile(); add_tile()
    won_shown = False
    while True:
        header("2048")
        print(f" Счёт: {yel(score)}   Рекорд: {SCORES.get('2048', 0)}")
        sep = " +" + "+".join(["------"] * n) + "+"
        print(sep)
        for row in b:
            cells = []
            for v in row:
                if v:
                    cells.append(col(TILE_COLORS.get(v, "1;32"),
                                     str(v).center(6)))
                else:
                    cells.append(dim("·".center(6)))
            print(" |" + "|".join(cells) + "|")
            print(sep)
        print(dim(" wasd = сдвиг (можно: wasd), q = выход"))
        if not won_shown and any(2048 in r for r in b):
            won_shown = True
            print(grn(" 🎉 Ты собрал 2048! Можно играть дальше."))
        if not can_move():
            print(red("\n  Ходов больше нет!"))
            break
        cmd = ask()
        if cmd == "q":
            break
        for ch in cmd:
            if ch in "wasd" and move(ch):
                add_tile()
    if score and record("2048", score):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ───────────────────────── КРЕСТИКИ-НОЛИКИ ─────────────────────────
WIN_LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6),
             (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]


def ttt_winner(b):
    for a, c, d in WIN_LINES:
        if b[a] != " " and b[a] == b[c] == b[d]:
            return b[a]
    return "draw" if " " not in b else None


def ttt_minimax(b, me):
    w = ttt_winner(b)
    if w == "O": return 1, None
    if w == "X": return -1, None
    if w == "draw": return 0, None
    best = (-2, None) if me == "O" else (2, None)
    for i in range(9):
        if b[i] == " ":
            b[i] = me
            s, _ = ttt_minimax(b, "X" if me == "O" else "O")
            b[i] = " "
            if (me == "O" and s > best[0]) or (me == "X" and s < best[0]):
                best = (s, i)
    return best


def tic_tac_toe():
    header("КРЕСТИКИ-НОЛИКИ")
    print("  1  Лёгкий   2  Сложный (непобедимый)")
    lvl = ask()
    if lvl not in ("1", "2"):
        return
    b = [" "] * 9
    turn = "X"
    while ttt_winner(b) is None:
        if turn == "X":
            header("КРЕСТИКИ-НОЛИКИ")
            draw_ttt(b)
            m = ask(" Твой ход (1-9, q-выход): ")
            if m == "q":
                return
            if not (m.isdigit() and 1 <= int(m) <= 9 and b[int(m) - 1] == " "):
                continue
            b[int(m) - 1] = "X"
        else:
            free = [i for i in range(9) if b[i] == " "]
            if lvl == "1" and random.random() < 0.6:
                i = random.choice(free)
            else:
                _, i = ttt_minimax(b, "O")
            b[i] = "O"
        turn = "O" if turn == "X" else "X"
    header("КРЕСТИКИ-НОЛИКИ")
    draw_ttt(b)
    w = ttt_winner(b)
    print({"X": grn("  Ты победил! 🏆"), "O": red("  Победил компьютер 🤖"),
           "draw": yel("  Ничья 🤝")}[w])
    if w == "X":
        SCORES["ttt_wins"] = SCORES.get("ttt_wins", 0) + 1
        record("ttt_wins", SCORES["ttt_wins"])
    pause()


def draw_ttt(b):
    def cell(i):
        if b[i] == "X": return grn(" X ")
        if b[i] == "O": return red(" O ")
        return dim(f" {i + 1} ")
    print()
    for r in range(3):
        print("    " + "│".join(cell(r * 3 + c) for c in range(3)))
        if r < 2:
            print("    ───┼───┼───")
    print()


# ───────────────────────── САПЁР ─────────────────────────
def minesweeper():
    W, H, MINES = 7, 7, 8
    letters = "abcdefg"[:W]
    mines = set()
    opened, flags = set(), set()

    def neighbors(r, c):
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                rr, cc = r + dr, c + dc
                if (dr or dc) and 0 <= rr < H and 0 <= cc < W:
                    yield rr, cc

    def count(r, c):
        return sum((p in mines) for p in neighbors(r, c))

    def open_cell(r, c):
        stack = [(r, c)]
        while stack:
            p = stack.pop()
            if p in opened or p in flags:
                continue
            opened.add(p)
            if count(*p) == 0:
                stack.extend(q for q in neighbors(*p) if q not in opened)

    def parse(s):
        s = s.replace(" ", "")
        if len(s) >= 2 and s[0] in letters and s[1:].isdigit():
            r = int(s[1:]) - 1
            if 0 <= r < H:
                return r, letters.index(s[0])
        return None

    num_colors = {1: "1;34", 2: "1;32", 3: "1;31", 4: "1;35",
                  5: "1;33", 6: "1;36", 7: "37", 8: "37"}

    def draw(reveal=False):
        header("САПЁР")
        print(f" Мин: {MINES}   Флагов: {len(flags)}")
        print("    " + " ".join(cyn(l.upper()) for l in letters))
        for r in range(H):
            row = []
            for c in range(W):
                p = (r, c)
                if reveal and p in mines:
                    row.append(red("*"))
                elif p in flags:
                    row.append(yel("F"))
                elif p in opened:
                    n = count(r, c)
                    row.append(col(num_colors[n], str(n)) if n else " ")
                else:
                    row.append(dim("■"))
            print(f" {cyn(str(r + 1)):>2}  " + " ".join(row))
        print(dim("\n b3 = открыть, f b3 = флаг, q = выход"))

    t0 = None
    while True:
        draw()
        cmd = ask()
        if cmd == "q":
            return
        flag = cmd.startswith("f")
        p = parse(cmd[1:] if flag else cmd)
        if not p:
            continue
        if flag:
            if p not in opened:
                flags.symmetric_difference_update({p})
            continue
        if not mines:  # первый ход всегда безопасный
            t0 = time.time()
            safe = {p, *neighbors(*p)}
            cells = [(r, c) for r in range(H) for c in range(W)
                     if (r, c) not in safe]
            mines.update(random.sample(cells, MINES))
        if p in mines:
            draw(reveal=True)
            print(red("  БАБАХ! 💥 Ты подорвался."))
            break
        open_cell(*p)
        if len(opened) == W * H - MINES:
            draw(reveal=True)
            secs = int(time.time() - t0)
            print(grn(f"  Победа! 🏆 Время: {secs} c"))
            if record("mines_time", secs, higher_better=False):
                print("  " + mag("★ Новый рекорд! ★"))
            break
    pause()


# ───────────────────────── УГАДАЙ ЧИСЛО ─────────────────────────
def guess_number():
    secret = random.randint(1, 100)
    tries = 0
    header("УГАДАЙ ЧИСЛО")
    print("  Я загадал число от 1 до 100.")
    print("  У тебя 7 попыток. q — выход.\n")
    while tries < 7:
        s = ask(f"  Попытка {tries + 1}/7: ")
        if s == "q":
            return
        if not s.isdigit():
            continue
        tries += 1
        n = int(s)
        if n == secret:
            print(grn(f"\n  Угадал за {tries}! 🎯"))
            if record("guess", tries, higher_better=False):
                print("  " + mag("★ Новый рекорд! ★"))
            break
        print("   " + (yel("Больше ⬆") if n < secret else blu("Меньше ⬇")))
    else:
        print(red(f"\n  Попытки кончились. Это было {secret}."))
    pause()


# ───────────────────────── КАМЕНЬ-НОЖНИЦЫ-БУМАГА ─────────────────────────
def rps():
    names = {"1": "Камень ✊", "2": "Ножницы ✌", "3": "Бумага ✋"}
    beats = {"1": "2", "2": "3", "3": "1"}
    me = cpu = 0
    last = ""
    while True:
        header("КАМЕНЬ-НОЖНИЦЫ-БУМАГА")
        print(f"   Ты {grn(me)} : {red(cpu)} Компьютер\n")
        if last:
            print(last + "\n")
        print("  1 Камень  2 Ножницы  3 Бумага  q Выход")
        m = ask()
        if m == "q":
            break
        if m not in names:
            continue
        c = random.choice("123")
        if m == c:
            res = yel("Ничья")
        elif beats[m] == c:
            res = grn("Ты выиграл раунд!")
            me += 1
        else:
            res = red("Компьютер выиграл раунд")
            cpu += 1
        last = f"  {names[m]}  vs  {names[c]}\n  {res}"
    if me > cpu:
        record("rps_best", me)


# ───────────────────────── МЕНЮ ─────────────────────────
LOGO = r"""
  __  __ ___ _  _ ___
 |  \/  |_ _| \| |_ _|
 | |\/| || || .` || |
 |_|  |_|___|_|\_|___|
   C O N S O L E
"""

GAMES = [
    ("Змейка", snake_menu),
    ("2048", game_2048),
    ("Крестики-нолики", tic_tac_toe),
    ("Сапёр", minesweeper),
    ("Угадай число", guess_number),
    ("Камень-ножницы-бумага", rps),
]


def show_scores():
    header("РЕКОРДЫ")
    rows = [("Змейка", "snake", ""), ("2048", "2048", ""),
            ("Крестики (побед)", "ttt_wins", ""),
            ("Сапёр (время)", "mines_time", " c"),
            ("Угадай (попыток)", "guess", ""),
            ("КНБ (лучший счёт)", "rps_best", "")]
    for name, key, suf in rows:
        v = SCORES.get(key)
        print(f"  {name:<20}{yel(str(v) + suf) if v is not None else dim('—')}")
    pause()


def boot():
    clear()
    for line in LOGO.splitlines():
        print(mag(line))
        time.sleep(0.06)
    print(dim("   загрузка "), end="", flush=True)
    for _ in range(12):
        print(grn("▮"), end="", flush=True)
        time.sleep(0.04)
    time.sleep(0.2)


def main():
    boot()
    while True:
        clear()
        print(mag(LOGO))
        for i, (name, _) in enumerate(GAMES, 1):
            print(f"   {cyn(str(i))}  {name}")
        print(f"   {cyn('r')}  Рекорды")
        print(f"   {cyn('q')}  Выключить\n")
        m = ask(" Выбор: ")
        if m == "q":
            clear()
            print(mag("  Пока! 👾"))
            return
        if m == "r":
            show_scores()
        elif m.isdigit() and 1 <= int(m) <= len(GAMES):
            GAMES[int(m) - 1][1]()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(RST)
        sys.exit(0)
