#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MINI CONSOLE — мини-приставка для терминала на iPhone.
Работает в a-Shell, iSH, Pythonista и любом Python 3 без доп. библиотек.

Запуск:  python3 mini_console.py

50 игр в 7 разделах: песочницы (Блококоп, Обби-парк), аркады,
      головоломки, настольные, карты, слова, симуляторы. Управление — буквами W A S D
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


def snake_curses(base=300):
    """Змейка в реальном времени (нужен модуль curses — есть в iSH)."""
    import curses

    def run(scr):
        curses.curs_set(0)
        scr.timeout(base)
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
            scr.timeout(max(base // 2, base - g.score // 2))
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
        print("\n  Скорость:  1 Медленно  2 Средне  3 Быстро")
        sp = {"1": 400, "2": 260, "3": 150}.get(ask(), 400)
        try:
            snake_curses(sp)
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


# ───────────────────────── МОРСКОЙ БОЙ ─────────────────────────
def battleship():
    N = 6
    L = "abcdef"
    SHIPS = [3, 2, 2, 1, 1]

    def place():
        while True:
            occ, ships = set(), []
            ok = True
            for size in SHIPS:
                for _ in range(200):
                    horiz = random.random() < 0.5
                    r = random.randrange(N - (0 if horiz else size - 1))
                    c = random.randrange(N - (size - 1 if horiz else 0))
                    cells = {(r, c + i) if horiz else (r + i, c)
                             for i in range(size)}
                    halo = {(a + dr, b + dc) for a, b in cells
                            for dr in (-1, 0, 1) for dc in (-1, 0, 1)}
                    if not halo & occ:
                        occ |= cells
                        ships.append(cells)
                        break
                else:
                    ok = False
                    break
            if ok:
                return ships

    mine, enemy = place(), place()
    my_shots, cpu_shots = set(), set()
    cpu_targets = []
    log = ""

    def all_cells(ships):
        return set().union(*ships)

    def sunk(ships, shots, cell):
        for s in ships:
            if cell in s:
                return s <= shots
        return False

    def draw():
        header("МОРСКОЙ БОЙ")
        print("   ТВОЁ ПОЛЕ        ПОЛЕ ВРАГА")
        hdr = " ".join(L.upper())
        print("   " + cyn(hdr) + "      " + cyn(hdr))
        me_cells, en_cells = all_cells(mine), all_cells(enemy)
        for r in range(N):
            a, b = [], []
            for c in range(N):
                p = (r, c)
                if p in cpu_shots:
                    a.append(red("X") if p in me_cells else dim("o"))
                else:
                    a.append(grn("#") if p in me_cells else dim("·"))
                if p in my_shots:
                    b.append(red("X") if p in en_cells else dim("o"))
                else:
                    b.append(dim("·"))
            print(f" {cyn(str(r + 1))} " + " ".join(a) +
                  f"    {cyn(str(r + 1))} " + " ".join(b))
        print(dim("\n # корабль  X попал  o мимо"))
        if log:
            print(log)

    def parse(s):
        s = s.replace(" ", "")
        if len(s) == 2 and s[0] in L and s[1].isdigit() and 1 <= int(s[1]) <= N:
            return int(s[1]) - 1, L.index(s[0])
        return None

    while True:
        draw()
        cmd = ask(" Выстрел (например b3), q-выход: ")
        if cmd == "q":
            return
        p = parse(cmd)
        if not p or p in my_shots:
            continue
        my_shots.add(p)
        if p in all_cells(enemy):
            log = grn(" Ты: ПОПАЛ!") + (mag(" Корабль потоплен!")
                                        if sunk(enemy, my_shots, p) else "")
            if all_cells(enemy) <= my_shots:
                draw()
                print(grn("\n  ПОБЕДА! Флот врага уничтожен 🏆"))
                SCORES["bs_wins"] = SCORES.get("bs_wins", 0) + 1
                record("bs_wins", SCORES["bs_wins"])
                break
            continue  # попал — стреляешь ещё раз
        log = dim(" Ты: мимо.")
        # ход компьютера (тоже стреляет снова при попадании)
        while True:
            cpu_targets[:] = [t for t in cpu_targets if t not in cpu_shots]
            if cpu_targets:
                q = cpu_targets.pop(0)
            else:
                q = random.choice([(r, c) for r in range(N) for c in range(N)
                                   if (r, c) not in cpu_shots])
            cpu_shots.add(q)
            if q in all_cells(mine):
                log += red(f"\n Враг: {L[q[1]].upper()}{q[0] + 1} — попал!")
                if sunk(mine, cpu_shots, q):
                    cpu_targets.clear()
                else:
                    r, c = q
                    cpu_targets += [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
                    cpu_targets[:] = [t for t in cpu_targets
                                      if 0 <= t[0] < N and 0 <= t[1] < N]
                if all_cells(mine) <= cpu_shots:
                    draw()
                    print(red("\n  Твой флот потоплен 😢"))
                    pause()
                    return
            else:
                log += dim(f"\n Враг: {L[q[1]].upper()}{q[0] + 1} — мимо.")
                break
    pause()


# ───────────────────────── БЛЭКДЖЕК (21) ─────────────────────────
def blackjack():
    chips = SCORES.get("bj_chips", 100)
    if chips <= 0:
        chips = 100
    suits = "♠♥♦♣"
    ranks = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]

    def value(hand):
        v = sum(10 if r in "JQK" else 11 if r == "A" else int(r) for r, _ in hand)
        aces = sum(r == "A" for r, _ in hand)
        while v > 21 and aces:
            v -= 10
            aces -= 1
        return v

    def show(hand, hide=False):
        out = []
        for i, (r, s) in enumerate(hand):
            if hide and i == 1:
                out.append(dim("[??]"))
            else:
                card = f"[{r}{s}]"
                out.append(red(card) if s in "♥♦" else bold(card))
        return " ".join(out)

    while chips > 0:
        header("БЛЭКДЖЕК 21")
        print(f"  Фишки: {yel(chips)}")
        bet = ask(f"  Ставка (1-{chips}, q-выход): ")
        if bet == "q":
            break
        if not bet.isdigit() or not 1 <= int(bet) <= chips:
            continue
        bet = int(bet)
        deck = [(r, s) for r in ranks for s in suits]
        random.shuffle(deck)
        me, dealer = [deck.pop(), deck.pop()], [deck.pop(), deck.pop()]
        while value(me) < 21:
            header("БЛЭКДЖЕК 21")
            print(f"  Ставка: {yel(bet)}\n")
            print(f"  Дилер: {show(dealer, True)}")
            print(f"  Ты:    {show(me)}  = {cyn(value(me))}\n")
            m = ask("  1 Ещё карту   2 Хватит: ")
            if m == "1":
                me.append(deck.pop())
            elif m == "2":
                break
        mv = value(me)
        if mv <= 21:
            while value(dealer) < 17:
                dealer.append(deck.pop())
        dv = value(dealer)
        header("БЛЭКДЖЕК 21")
        print(f"  Дилер: {show(dealer)}  = {cyn(dv)}")
        print(f"  Ты:    {show(me)}  = {cyn(mv)}\n")
        if mv > 21:
            print(red("  Перебор! Ты проиграл.")); chips -= bet
        elif dv > 21 or mv > dv:
            print(grn("  Ты выиграл! 💰")); chips += bet
        elif mv < dv:
            print(red("  Дилер выиграл.")); chips -= bet
        else:
            print(yel("  Ничья."))
        SCORES["bj_chips"] = chips
        record("bj_best", chips)
        pause("Enter — дальше")
    if chips <= 0:
        print(red("\n  Фишки кончились. В следующий раз дадим 100."))
        SCORES["bj_chips"] = 0
        pause()
    SCORES["bj_chips"] = max(chips, 0)
    _save()


def _save():
    try:
        with open(SCORES_FILE, "w") as f:
            json.dump(SCORES, f)
    except Exception:
        pass


# ───────────────────────── ПЯТНАШКИ ─────────────────────────
def fifteen():
    n = 4
    b = list(range(1, n * n)) + [0]
    moves = {"w": (1, 0), "s": (-1, 0), "a": (0, 1), "d": (0, -1)}

    def do(k):
        z = b.index(0)
        zr, zc = divmod(z, n)
        dr, dc = moves[k]
        r, c = zr + dr, zc + dc
        if 0 <= r < n and 0 <= c < n:
            b[z], b[r * n + c] = b[r * n + c], 0
            return True
        return False

    for _ in range(300):
        do(random.choice("wasd"))
    goal = list(range(1, n * n)) + [0]
    steps = 0
    while b != goal:
        header("ПЯТНАШКИ")
        print(f"  Ходов: {yel(steps)}   Рекорд: {SCORES.get('fifteen', '—')}")
        sep = "  +" + "+".join(["----"] * n) + "+"
        print(sep)
        for r in range(n):
            cells = []
            for c in range(n):
                v = b[r * n + c]
                if not v:
                    cells.append("    ")
                else:
                    t = str(v).center(4)
                    cells.append(grn(t) if v == r * n + c + 1 else cyn(t))
            print("  |" + "|".join(cells) + "|")
            print(sep)
        print(dim("  wasd — двигать плитку в пустое место"))
        print(dim("  зелёные стоят на месте, q — выход"))
        cmd = ask()
        if cmd == "q":
            return
        for ch in cmd:
            if ch in moves and do(ch):
                steps += 1
    header("ПЯТНАШКИ")
    print(grn(f"\n  Собрано за {steps} ходов! 🧩"))
    if record("fifteen", steps, higher_better=False):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ───────────────────────── ВИСЕЛИЦА ─────────────────────────
WORDS = ("кошка собака телефон компьютер приставка джойстик ракета планета "
         "дракон рыцарь замок пират сокровище остров вулкан пингвин жираф "
         "черепаха шоколад мороженое велосипед самолёт робот космос звезда "
         "радуга молния футбол хоккей шахматы барабан гитара пицца арбуз "
         "крокодил бегемот кенгуру медведь лисица снеговик карандаш").split()

GALLOWS = [
    "  +---+\n  |   |\n      |\n      |\n      |\n =====",
    "  +---+\n  |   |\n  O   |\n      |\n      |\n =====",
    "  +---+\n  |   |\n  O   |\n  |   |\n      |\n =====",
    "  +---+\n  |   |\n  O   |\n /|   |\n      |\n =====",
    "  +---+\n  |   |\n  O   |\n /|\\  |\n      |\n =====",
    "  +---+\n  |   |\n  O   |\n /|\\  |\n /    |\n =====",
    "  +---+\n  |   |\n  O   |\n /|\\  |\n / \\  |\n =====",
]


def hangman():
    word = random.choice(WORDS)
    guessed, wrong = set(), []
    norm = lambda ch: "е" if ch == "ё" else ch
    while True:
        header("ВИСЕЛИЦА")
        print(red(GALLOWS[len(wrong)]))
        shown = " ".join(ch.upper() if norm(ch) in guessed else "_" for ch in word)
        print("\n  " + bold(shown))
        print(f"\n  Мимо: {red(' '.join(wrong)) or '—'}")
        if all(norm(ch) in guessed for ch in word):
            print(grn(f"\n  Угадал! 🎉"))
            SCORES["hang_wins"] = SCORES.get("hang_wins", 0) + 1
            record("hang_wins", SCORES["hang_wins"])
            break
        if len(wrong) >= len(GALLOWS) - 1:
            print(red(f"\n  Проиграл. Слово: {word.upper()}"))
            break
        g = ask("\n  Буква (русская), q-выход: ")
        if g == "q":
            return
        if len(g) != 1 or not ("а" <= g <= "я" or g == "ё"):
            continue
        g = norm(g)
        if g in guessed or g in wrong:
            continue
        if g in map(norm, word):
            guessed.add(g)
        else:
            wrong.append(g)
    pause()


# ───────────────────────── БЫКИ И КОРОВЫ ─────────────────────────
def bulls_cows():
    secret = "".join(random.sample("0123456789", 4))
    history = []
    while True:
        header("БЫКИ И КОРОВЫ")
        print("  Угадай 4 разные цифры.")
        print(dim("  Бык = цифра на своём месте"))
        print(dim("  Корова = цифра есть, но не там\n"))
        for g, b, c in history[-10:]:
            print(f"   {g}   {grn(str(b) + 'Б')} {yel(str(c) + 'К')}")
        s = ask(f"\n  Попытка {len(history) + 1} (q-выход): ")
        if s == "q":
            return
        if len(s) != 4 or not s.isdigit() or len(set(s)) != 4:
            continue
        b = sum(x == y for x, y in zip(s, secret))
        c = len(set(s) & set(secret)) - b
        history.append((s, b, c))
        if b == 4:
            header("БЫКИ И КОРОВЫ")
            print(grn(f"\n  Угадал {secret} за {len(history)} попыток! 🐂"))
            if record("bulls", len(history), higher_better=False):
                print("  " + mag("★ Новый рекорд! ★"))
            break
    pause()


# ───────────────────────── УСТНЫЙ СЧЁТ ─────────────────────────
def math_quiz():
    header("УСТНЫЙ СЧЁТ")
    print("  10 примеров на скорость. Поехали!")
    pause("Enter — старт")
    right = 0
    t0 = time.time()
    for i in range(1, 11):
        op = random.choice("+-×")
        if op == "+":
            a, b = random.randint(5, 99), random.randint(5, 99); ans = a + b
        elif op == "-":
            a = random.randint(20, 99); b = random.randint(1, a); ans = a - b
        else:
            a, b = random.randint(2, 12), random.randint(2, 12); ans = a * b
        header(f"УСТНЫЙ СЧЁТ  {i}/10")
        s = ask(f"\n   {a} {op} {b} = ")
        if s == "q":
            return
        if s.lstrip("-").isdigit() and int(s) == ans:
            right += 1
            print(grn("   Верно!"))
        else:
            print(red(f"   Неверно, {ans}"))
        time.sleep(0.6)
    secs = int(time.time() - t0)
    score = max(0, right * 100 - secs * 2)
    header("УСТНЫЙ СЧЁТ")
    print(f"\n  Верно: {grn(right)}/10   Время: {secs} c")
    print(f"  Очки: {yel(score)}")
    if score and record("math", score):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ═════════════════════════ НОВЫЕ ИГРЫ ═════════════════════════
DICE = "⚀⚁⚂⚃⚄⚅"


def win_count(key):
    SCORES[key] = SCORES.get(key, 0) + 1
    _save()


def cell_parse(s, cols, rows):
    """'b3' -> (row, col) или None."""
    s = s.replace(" ", "")
    letters = "abcdefghijklmnopqrstuvwxyz"[:cols]
    if len(s) >= 2 and s[0] in letters and s[1:].isdigit():
        r = int(s[1:]) - 1
        if 0 <= r < rows:
            return r, letters.index(s[0])
    return None


def col_header(cols, pad="    "):
    return pad + " ".join(cyn(ch.upper()) for ch in "abcdefghijklmnop"[:cols])


# ───── Свинья (кости) ─────
def pig():
    me = cpu = 0
    msg = ""
    while me < 50 and cpu < 50:
        turn = 0
        while True:
            header("СВИНЬЯ (кости)")
            print(f"  Кто первый наберёт 50.\n  Ты {grn(me)} : {red(cpu)} Комп")
            print(f"  В этом ходу: {yel(turn)}\n")
            if msg:
                print(msg + "\n")
            print(dim("  1 бросить (если выпала 1 — ход сгорит)"))
            print(dim("  2 забрать очки   q выход"))
            m = ask()
            if m == "q":
                return
            if m == "1":
                d = random.randint(1, 6)
                if d == 1:
                    turn = 0
                    msg = red(f"  {DICE[0]} Выпала 1 — сгорело!")
                    break
                turn += d
                msg = f"  Выпало {DICE[d - 1]} {d}"
            elif m == "2":
                msg = ""
                break
        me += turn
        if me >= 50:
            break
        t = 0
        while t < 15 and cpu + t < 50:
            d = random.randint(1, 6)
            if d == 1:
                t = 0
                break
            t += d
        cpu += t
        msg += f"\n  Компьютер за ход набрал: {red(t)}"
    header("СВИНЬЯ (кости)")
    if me >= 50:
        print(grn(f"\n  Победа {me}:{cpu}! 🐷"))
        win_count("pig_wins")
    else:
        print(red(f"\n  Компьютер победил {cpu}:{me}"))
    pause()


# ───── Монетка ─────
def coin():
    streak = 0
    msg = ""
    while True:
        header("МОНЕТКА")
        print(f"  Серия угадываний: {yel(streak)}   Рекорд: {SCORES.get('coin', 0)}\n")
        if msg:
            print(msg + "\n")
        g = ask("  о — орёл, р — решка, q — выход: ")
        if g == "q":
            break
        if g not in ("о", "р", "o", "p"):
            continue
        g = {"o": "о", "p": "р"}.get(g, g)
        res = random.choice("ор")
        name = "ОРЁЛ 🦅" if res == "о" else "РЕШКА 🪙"
        if g == res:
            streak += 1
            msg = grn(f"  {name} — угадал!")
            record("coin", streak)
        else:
            msg = red(f"  {name} — не угадал. Серия сброшена.")
            streak = 0


# ───── Больше-меньше ─────
def higher_lower():
    names = {11: "J", 12: "Q", 13: "K", 14: "A"}
    cur = random.randint(2, 14)
    streak = 0
    msg = ""
    while True:
        header("БОЛЬШЕ-МЕНЬШЕ")
        print(f"  Серия: {yel(streak)}   Рекорд: {SCORES.get('hilo', 0)}\n")
        if msg:
            print(msg + "\n")
        print("  Карта: " + bold(f"[ {names.get(cur, cur)} ]") + "\n")
        g = ask("  б — следующая больше, м — меньше, q: ")
        if g == "q":
            break
        if g not in ("б", "м"):
            continue
        nxt = random.randint(2, 14)
        while nxt == cur:
            nxt = random.randint(2, 14)
        ok = (nxt > cur) == (g == "б")
        if ok:
            streak += 1
            record("hilo", streak)
            msg = grn(f"  Выпала {names.get(nxt, nxt)} — верно!")
        else:
            msg = red(f"  Выпала {names.get(nxt, nxt)} — мимо! Серия сброшена.")
            streak = 0
        cur = nxt


# ───── Слот-машина ─────
def slots():
    coins = SCORES.get("slot_coins", 50) or 50
    syms = [("7", "1;31"), ("$", "1;32"), ("♣", "1;36"),
            ("♥", "1;35"), ("★", "1;33"), ("●", "1;34")]
    last = None
    msg = ""
    while True:
        header("СЛОТ-МАШИНА")
        print(f"  Монеты: {yel(coins)}   Ставка: 5\n")
        reel = last or [random.choice(syms) for _ in range(3)]
        print("    ╔═══╦═══╦═══╗")
        print("    ║" + "║".join(col(c, f" {s} ") for s, c in reel) + "║")
        print("    ╚═══╩═══╩═══╝\n")
        if msg:
            print(msg + "\n")
        print(dim("  3 одинаковых ×10 (777 ×30), 2 одинаковых ×2"))
        if coins < 5:
            print(red("\n  Монеты кончились! Дадим 50 в следующий раз."))
            coins = 0
            break
        m = ask("  Enter — крутить, q — выход: ")
        if m == "q":
            break
        coins -= 5
        for _ in range(8):  # анимация
            reel = [random.choice(syms) for _ in range(3)]
            print("\r    ║" + "║".join(col(c, f" {s} ") for s, c in reel) + "║",
                  end="", flush=True)
            time.sleep(0.07)
        last = reel
        s = [x[0] for x in reel]
        if s[0] == s[1] == s[2]:
            win = 150 if s[0] == "7" else 50
            msg = mag(f"  ДЖЕКПОТ! +{win} 🎰")
        elif len(set(s)) == 2:
            win = 10
            msg = grn(f"  Пара! +{win}")
        else:
            win = 0
            msg = dim("  Ничего…")
        coins += win
        record("slot_best", coins)
    SCORES["slot_coins"] = coins
    _save()
    pause()


# ───── Рулетка ─────
def roulette():
    reds = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
    chips = 100
    msg = ""
    while chips > 0:
        header("РУЛЕТКА")
        print(f"  Фишки: {yel(chips)}\n")
        if msg:
            print(msg + "\n")
        print("  Ставка на:  к — красное (×2)  ч — чёрное (×2)")
        print("              чет / нечет (×2)  число 0-36 (×36)")
        on = ask("  На что ставишь (q-выход): ")
        if on == "q":
            break
        valid = on in ("к", "ч", "чет", "нечет") or (on.isdigit() and int(on) <= 36)
        if not valid:
            continue
        bet = ask(f"  Сколько (1-{chips}): ")
        if not bet.isdigit() or not 1 <= int(bet) <= chips:
            continue
        bet = int(bet)
        print("  Крутим", end="", flush=True)
        for _ in range(6):
            print(".", end="", flush=True)
            time.sleep(0.25)
        n = random.randint(0, 36)
        color = "зелёное" if n == 0 else "красное" if n in reds else "чёрное"
        if on.isdigit():
            win = int(on) == n
            mult = 36
        elif on == "к":
            win, mult = n in reds, 2
        elif on == "ч":
            win, mult = n != 0 and n not in reds, 2
        elif on == "чет":
            win, mult = n != 0 and n % 2 == 0, 2
        else:
            win, mult = n % 2 == 1, 2
        shown = red(str(n)) if n in reds else (grn(str(n)) if n == 0 else bold(str(n)))
        if win:
            chips += bet * (mult - 1)
            msg = f"  Выпало {shown} ({color}) — " + grn(f"выигрыш +{bet * (mult - 1)}!")
        else:
            chips -= bet
            msg = f"  Выпало {shown} ({color}) — " + red(f"проигрыш -{bet}")
        record("roulette", chips)
    if chips <= 0:
        print(red("\n  Фишки кончились."))
    pause()


# ───── Память (пары) ─────
def memory():
    vals = list("ABCDEFGH") * 2
    random.shuffle(vals)
    grid = [vals[i * 4:(i + 1) * 4] for i in range(4)]
    found = set()
    moves = 0
    colors = dict(zip("ABCDEFGH", ["1;31", "1;32", "1;33", "1;34",
                                   "1;35", "1;36", "1;37", "31"]))

    def draw(show=()):
        header("ПАМЯТЬ")
        print(f"  Найди все пары.  Ходов: {yel(moves)}\n")
        print(col_header(4))
        for r in range(4):
            row = []
            for c in range(4):
                v = grid[r][c]
                if (r, c) in found or (r, c) in show:
                    row.append(col(colors[v], v))
                else:
                    row.append(dim("■"))
            print(f"  {cyn(str(r + 1))} " + " ".join(row))
        print()

    while len(found) < 16:
        draw()
        s = ask("  Две клетки (например a1 c3), q: ")
        if s == "q":
            return
        parts = s.replace(",", " ").split()
        if len(parts) == 1 and len(parts[0]) == 4:
            parts = [parts[0][:2], parts[0][2:]]
        if len(parts) != 2:
            continue
        p1, p2 = cell_parse(parts[0], 4, 4), cell_parse(parts[1], 4, 4)
        if not p1 or not p2 or p1 == p2 or p1 in found or p2 in found:
            continue
        moves += 1
        draw(show=(p1, p2))
        if grid[p1[0]][p1[1]] == grid[p2[0]][p2[1]]:
            found |= {p1, p2}
            print(grn("  Пара!"))
            time.sleep(0.8)
        else:
            pause("Не пара. Enter — дальше")
    draw()
    print(grn(f"  Все пары найдены за {moves} ходов! 🧠"))
    if record("memory", moves, higher_better=False):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ───── Повтори цифры ─────
def simon():
    length = 3
    while True:
        seq = "".join(random.choice("0123456789") for _ in range(length))
        header("ПОВТОРИ ЦИФРЫ")
        print(f"  Уровень: {yel(length - 2)}   Запомни:\n")
        print("      " + bold(yel(" ".join(seq))))
        time.sleep(1.0 + 0.45 * length)
        header("ПОВТОРИ ЦИФРЫ")
        print(f"  Уровень: {yel(length - 2)}\n")
        a = ask("  Введи цифры (q-выход): ").replace(" ", "")
        if a == "q":
            return
        if a == seq:
            print(grn("  Верно! Дальше длиннее…"))
            time.sleep(0.9)
            length += 1
        else:
            print(red(f"  Ошибка! Было: {seq}"))
            break
    lvl = length - 3
    print(f"\n  Пройдено уровней: {yel(lvl)}")
    if lvl and record("simon", lvl):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ───── Анаграммы ─────
def anagrams():
    score = 0
    words = random.sample(WORDS, 5)
    for i, w in enumerate(words, 1):
        letters = list(w)
        while "".join(letters) == w:
            random.shuffle(letters)
        header(f"АНАГРАММЫ  {i}/5")
        print(f"  Очки: {yel(score)}\n")
        print("  Собери слово:  " + bold(cyn(" ".join(letters).upper())) + "\n")
        for attempt in range(2):
            a = ask("  Ответ (q-выход): ").replace("ё", "е")
            if a == "q":
                return
            if a == w.replace("ё", "е"):
                score += 10 if attempt == 0 else 5
                print(grn("  Верно!"))
                break
            if attempt == 0:
                print(yel(f"  Подсказка: начинается на «{w[0].upper()}»"))
        else:
            print(red(f"  Это было: {w.upper()}"))
        time.sleep(1)
    header("АНАГРАММЫ")
    print(f"\n  Итог: {yel(score)} из 50")
    if score and record("anagram", score):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ───── Викторина ─────
QUIZ = [
    ("Сколько планет в Солнечной системе?", ["8", "9", "7", "10"]),
    ("Самый большой океан на Земле?", ["Тихий", "Атлантический", "Индийский", "Северный Ледовитый"]),
    ("Сколько ног у паука?", ["8", "6", "10", "12"]),
    ("Столица Японии?", ["Токио", "Пекин", "Сеул", "Осака"]),
    ("Какая планета называется «Красной»?", ["Марс", "Венера", "Юпитер", "Меркурий"]),
    ("Сколько сторон у шестиугольника?", ["6", "5", "8", "7"]),
    ("Самое быстрое наземное животное?", ["Гепард", "Лев", "Антилопа", "Лошадь"]),
    ("Самая высокая гора мира?", ["Эверест", "Эльбрус", "Килиманджаро", "Монблан"]),
    ("Кто написал «Евгения Онегина»?", ["Пушкин", "Толстой", "Лермонтов", "Гоголь"]),
    ("Сколько цветов у радуги?", ["7", "6", "5", "8"]),
    ("Самый большой материк?", ["Евразия", "Африка", "Австралия", "Северная Америка"]),
    ("Сколько дней в високосном году?", ["366", "365", "364", "367"]),
    ("Самое большое животное на планете?", ["Синий кит", "Слон", "Жираф", "Белая акула"]),
    ("Столица Франции?", ["Париж", "Лондон", "Рим", "Мадрид"]),
    ("H₂O — это…", ["Вода", "Соль", "Кислород", "Сахар"]),
    ("Какая птица не умеет летать?", ["Пингвин", "Воробей", "Орёл", "Ласточка"]),
    ("Сколько минут в одном часе?", ["60", "100", "30", "90"]),
    ("Какой газ нужен нам для дыхания?", ["Кислород", "Азот", "Гелий", "Водород"]),
    ("Сколько будет 7 × 8?", ["56", "54", "64", "48"]),
    ("Ближайшая к Земле звезда?", ["Солнце", "Сириус", "Полярная", "Вега"]),
    ("Сколько континентов на Земле?", ["6", "5", "7", "4"]),
    ("Какой металл жидкий при комнатной температуре?", ["Ртуть", "Железо", "Медь", "Алюминий"]),
]


def quiz():
    qs = random.sample(QUIZ, 10)
    score = 0
    for i, (q, opts) in enumerate(qs, 1):
        right = opts[0]
        shuffled = opts[:]
        random.shuffle(shuffled)
        header(f"ВИКТОРИНА  {i}/10")
        print(f"  Очки: {yel(score)}\n\n  {bold(q)}\n")
        for j, o in enumerate(shuffled, 1):
            print(f"   {cyn(str(j))}  {o}")
        a = ask("\n  Ответ 1-4 (q-выход): ")
        if a == "q":
            return
        if a.isdigit() and 1 <= int(a) <= 4 and shuffled[int(a) - 1] == right:
            score += 1
            print(grn("  Правильно! ✅"))
        else:
            print(red(f"  Неверно. Ответ: {right}"))
        time.sleep(1.1)
    header("ВИКТОРИНА")
    print(f"\n  Правильных ответов: {yel(score)}/10")
    if record("quiz", score):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ───── 4 в ряд ─────
def connect4():
    W, H = 7, 6
    b = [[" "] * W for _ in range(H)]

    def drop(c, p, board):
        for r in range(H - 1, -1, -1):
            if board[r][c] == " ":
                board[r][c] = p
                return r
        return None

    def wins(board, p):
        for r in range(H):
            for c in range(W):
                for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                    if all(0 <= r + dr * i < H and 0 <= c + dc * i < W
                           and board[r + dr * i][c + dc * i] == p for i in range(4)):
                        return True
        return False

    def free_cols():
        return [c for c in range(W) if b[0][c] == " "]

    def cpu_move():
        for p in ("O", "X"):  # выиграть или помешать
            for c in free_cols():
                r = drop(c, p, b)
                w = wins(b, p)
                b[r][c] = " "
                if w:
                    return c
        weights = [1, 2, 3, 4, 3, 2, 1]
        cols = free_cols()
        return random.choices(cols, [weights[c] for c in cols])[0]

    def draw():
        header("4 В РЯД")
        print("   " + " ".join(cyn(str(i + 1)) for i in range(W)))
        for r in range(H):
            print("  |" + "|".join(
                grn("●") if v == "X" else red("●") if v == "O" else " "
                for v in b[r]) + "|")
        print("  +" + "-" * (W * 2 - 1) + "+")
        print(dim("  Ты — зелёные. Собери 4 в линию."))

    while True:
        draw()
        m = ask("  Столбец 1-7 (q-выход): ")
        if m == "q":
            return
        if not m.isdigit() or int(m) - 1 not in free_cols():
            continue
        drop(int(m) - 1, "X", b)
        if wins(b, "X"):
            draw()
            print(grn("\n  Победа! 🏆"))
            win_count("c4_wins")
            break
        if not free_cols():
            draw(); print(yel("\n  Ничья")); break
        drop(cpu_move(), "O", b)
        if wins(b, "O"):
            draw()
            print(red("\n  Компьютер победил"))
            break
        if not free_cols():
            draw(); print(yel("\n  Ничья")); break
    pause()


# ───── Спички ─────
def matches():
    n = 21
    msg = ""
    while n > 0:
        header("СПИЧКИ")
        print("  Берите по 1-3 спички. Кто взял")
        print("  последнюю — " + red("проиграл") + ".\n")
        print("  " + yel("|" * n) + f"  ({n})\n")
        if msg:
            print(msg + "\n")
        m = ask("  Сколько берёшь (1-3, q-выход): ")
        if m == "q":
            return
        if m not in ("1", "2", "3") or int(m) > n:
            continue
        n -= int(m)
        if n == 0:
            header("СПИЧКИ")
            print(red("\n  Ты взял последнюю — проигрыш!"))
            pause()
            return
        take = (n - 1) % 4
        if take == 0 or random.random() < 0.15:
            take = random.randint(1, min(3, n))
        n -= take
        msg = f"  Компьютер взял: {red(take)}"
        if n == 0:
            header("СПИЧКИ")
            print(grn("\n  Компьютер взял последнюю — ты победил! 🏆"))
            win_count("match_wins")
            pause()
            return


# ───── Реакция ─────
def reaction():
    results = []
    for i in range(3):
        header(f"РЕАКЦИЯ  {i + 1}/3")
        print("  Когда появится " + grn("ЖМИ!") + " — сразу нажми Enter.\n")
        print(dim("  Приготовься…"))
        time.sleep(random.uniform(1.5, 4.0))
        print("\n        " + grn("██ ЖМИ! ██"))
        t0 = time.time()
        a = ask("")
        dt = time.time() - t0
        if a == "q":
            return
        if dt < 0.08:
            print(red("  Фальстарт! Ты нажал раньше."))
            dt = 2.0
        else:
            print(f"  Время: {yel(int(dt * 1000))} мс")
        results.append(dt)
        time.sleep(1.2)
    best = int(min(results) * 1000)
    header("РЕАКЦИЯ")
    print(f"\n  Лучший результат: {yel(best)} мс")
    if record("reaction", best, higher_better=False):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ───── Печать на скорость ─────
PHRASES = [
    "быстрая лиса прыгает через забор",
    "мини приставка в моём телефоне",
    "сегодня отличный день для игры",
    "кот спит на тёплом подоконнике",
    "ракета летит к далёкой звезде",
    "робот собирает новый компьютер",
    "в лесу растут высокие сосны",
]


def typing():
    phrase = random.choice(PHRASES)
    header("ПЕЧАТЬ НА СКОРОСТЬ")
    print("  Напечатай фразу как можно быстрее:\n")
    print("  " + bold(cyn(phrase)) + "\n")
    pause("Enter — старт")
    t0 = time.time()
    a = ask("  > ")
    dt = time.time() - t0
    norm = lambda s: s.replace("ё", "е").strip()
    errors = sum(x != y for x, y in zip(norm(a), norm(phrase))) + abs(len(norm(a)) - len(norm(phrase)))
    cpm = int(len(phrase) / max(dt, 0.1) * 60)
    print(f"\n  Время: {dt:.1f} c   Скорость: {yel(cpm)} зн/мин   Ошибок: {red(errors) if errors else grn(0)}")
    if errors <= 2 and record("typing", cpm):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ───── Лабиринт ─────
def maze():
    cw, ch = 9, 6
    W, H = cw * 2 + 1, ch * 2 + 1
    g = [["#"] * W for _ in range(H)]
    stack = [(0, 0)]
    seen = {(0, 0)}
    g[1][1] = " "
    while stack:
        x, y = stack[-1]
        nb = [(x + dx, y + dy, dx, dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
              if 0 <= x + dx < cw and 0 <= y + dy < ch and (x + dx, y + dy) not in seen]
        if not nb:
            stack.pop()
            continue
        nx, ny, dx, dy = random.choice(nb)
        g[y * 2 + 1 + dy][x * 2 + 1 + dx] = " "
        g[ny * 2 + 1][nx * 2 + 1] = " "
        seen.add((nx, ny))
        stack.append((nx, ny))
    px, py = 1, 1
    ex, ey = W - 2, H - 2
    steps = 0
    t0 = time.time()
    dirs = {"w": (0, -1), "s": (0, 1), "a": (-1, 0), "d": (1, 0)}
    while (px, py) != (ex, ey):
        header("ЛАБИРИНТ")
        print(f"  Шагов: {yel(steps)}   Доберись до {red('E')}\n")
        for y in range(H):
            row = ""
            for x in range(W):
                if (x, y) == (px, py):
                    row += grn("@")
                elif (x, y) == (ex, ey):
                    row += red("E")
                else:
                    row += blu("█") if g[y][x] == "#" else " "
            print("  " + row)
        print(dim("  wasd (можно серией: ddds), q-выход"))
        cmd = ask()
        if cmd == "q":
            return
        for k in cmd:
            if k in dirs:
                nx, ny = px + dirs[k][0], py + dirs[k][1]
                if g[ny][nx] == " ":
                    px, py = nx, ny
                    steps += 1
    secs = int(time.time() - t0)
    header("ЛАБИРИНТ")
    print(grn(f"\n  Выход найден! Время: {secs} c 🏁"))
    if record("maze", secs, higher_better=False):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ───── Жизнь (клеточный автомат) ─────
def life():
    W, H = 30, 14
    g = {(r, c) for r in range(H) for c in range(W) if random.random() < 0.3}
    gen = 0
    while True:
        header("ЖИЗНЬ")
        print(f"  Поколение: {yel(gen)}   Живых: {grn(len(g))}")
        for r in range(H):
            print("  " + "".join(grn("●") if (r, c) in g else dim("·") for c in range(W)))
        print(dim("  Enter — шаг, число — N шагов, n — новый мир, q"))
        cmd = ask()
        if cmd == "q":
            return
        if cmd == "n":
            g = {(r, c) for r in range(H) for c in range(W) if random.random() < 0.3}
            gen = 0
            continue
        steps = int(cmd) if cmd.isdigit() else 1
        for _ in range(min(steps, 200)):
            cnt = {}
            for r, c in g:
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if dr or dc:
                            p = ((r + dr) % H, (c + dc) % W)
                            cnt[p] = cnt.get(p, 0) + 1
            g = {p for p, n in cnt.items() if n == 3 or (n == 2 and p in g)}
            gen += 1
            if steps > 1:
                header("ЖИЗНЬ")
                print(f"  Поколение: {yel(gen)}   Живых: {grn(len(g))}")
                for r in range(H):
                    print("  " + "".join(grn("●") if (r, c) in g else dim("·") for c in range(W)))
                time.sleep(0.12)


# ───── Выключи свет ─────
def lights_out():
    n = 5
    on = set()

    def press(r, c):
        for dr, dc in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (r + dr, c + dc)
            if 0 <= p[0] < n and 0 <= p[1] < n:
                on.symmetric_difference_update({p})

    while not on:
        for _ in range(random.randint(4, 8)):
            press(random.randrange(n), random.randrange(n))
    moves = 0
    while on:
        header("ВЫКЛЮЧИ СВЕТ")
        print(f"  Погаси все лампы.  Ходов: {yel(moves)}")
        print(dim("  Нажатие переключает клетку и соседей\n"))
        print(col_header(n))
        for r in range(n):
            print(f"  {cyn(str(r + 1))} " + " ".join(
                yel("●") if (r, c) in on else dim("○") for c in range(n)))
        m = ask("\n  Клетка (например c3), q: ")
        if m == "q":
            return
        p = cell_parse(m, n, n)
        if p:
            press(*p)
            moves += 1
    header("ВЫКЛЮЧИ СВЕТ")
    print(grn(f"\n  Темнота! Решено за {moves} ходов 💡"))
    if record("lights", moves, higher_better=False):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ───── Ханойская башня ─────
def hanoi():
    n = 4
    t = [list(range(n, 0, -1)), [], []]
    moves = 0
    msg = ""
    while len(t[2]) < n:
        header("ХАНОЙСКАЯ БАШНЯ")
        print(f"  Перенеси башню на 3-й стержень.")
        print(f"  Большой диск нельзя класть на маленький.")
        print(f"  Ходов: {yel(moves)} (минимум {2 ** n - 1})\n")
        for lvl in range(n - 1, -1, -1):
            row = ""
            for tower in t:
                if lvl < len(tower):
                    d = tower[lvl]
                    row += " " + col(["", "1;31", "1;33", "1;32", "1;36"][d],
                                     ("█" * (d * 2 - 1)).center(9))
                else:
                    row += " " + dim("│".center(9))
            print(row)
        print(" " + " ".join(cyn(str(i).center(9)) for i in (1, 2, 3)))
        if msg:
            print(msg)
        m = ask("\n  Откуда-куда (например 13), q: ").replace(" ", "")
        if m == "q":
            return
        if len(m) != 2 or m[0] not in "123" or m[1] not in "123" or m[0] == m[1]:
            continue
        a, b = int(m[0]) - 1, int(m[1]) - 1
        if not t[a]:
            msg = red("  Там пусто!")
        elif t[b] and t[b][-1] < t[a][-1]:
            msg = red("  Нельзя класть большой на маленький!")
        else:
            t[b].append(t[a].pop())
            moves += 1
            msg = ""
    header("ХАНОЙСКАЯ БАШНЯ")
    print(grn(f"\n  Готово за {moves} ходов! 🗼"))
    if record("hanoi", moves, higher_better=False):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ───── Судоку 4×4 ─────
def sudoku():
    base = [[1, 2, 3, 4], [3, 4, 1, 2], [2, 1, 4, 3], [4, 3, 2, 1]]
    perm = random.sample([1, 2, 3, 4], 4)
    sol = [[perm[v - 1] for v in row] for row in base]
    if random.random() < 0.5:
        sol[0], sol[1] = sol[1], sol[0]
    if random.random() < 0.5:
        sol = [list(r) for r in zip(*sol)]
    grid = [r[:] for r in sol]
    given = {(r, c) for r in range(4) for c in range(4)}
    for r, c in random.sample(sorted(given), 9):
        grid[r][c] = 0
        given.discard((r, c))

    def valid():
        groups = [grid[r] for r in range(4)] + [[grid[r][c] for r in range(4)] for c in range(4)]
        groups += [[grid[r][c] for r in (br, br + 1) for c in (bc, bc + 1)]
                   for br in (0, 2) for bc in (0, 2)]
        return all(sorted(g) == [1, 2, 3, 4] for g in groups)

    while True:
        header("СУДОКУ 4×4")
        print("  Цифры 1-4 не повторяются в строке,")
        print("  столбце и квадрате 2×2.\n")
        print(col_header(4, "    "))
        for r in range(4):
            cells = []
            for c in range(4):
                v = grid[r][c]
                s = str(v) if v else "·"
                cells.append(bold(s) if (r, c) in given else (cyn(s) if v else dim(s)))
                if c == 1:
                    cells.append(dim("│"))
            print(f"  {cyn(str(r + 1))} " + " ".join(cells))
            if r == 1:
                print("    " + dim("────┼────"))
        if all(all(row) for row in grid):
            if valid():
                print(grn("\n  Решено! 🎉"))
                win_count("sudoku_wins")
                break
            print(red("\n  Есть ошибки — найди их."))
        m = ask("\n  Клетка и цифра (b3 4), q: ").replace(" ", "")
        if m == "q":
            return
        if len(m) == 3 and m[2] in "01234":
            p = cell_parse(m[:2], 4, 4)
            if p and p not in given:
                grid[p[0]][p[1]] = int(m[2])
    pause()


# ───── Реверси ─────
def reversi():
    n = 6
    b = [["."] * n for _ in range(n)]
    b[2][2] = b[3][3] = "O"
    b[2][3] = b[3][2] = "X"
    D = [(dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc]

    def flips(r, c, p):
        if b[r][c] != ".":
            return []
        o = "O" if p == "X" else "X"
        res = []
        for dr, dc in D:
            line = []
            rr, cc = r + dr, c + dc
            while 0 <= rr < n and 0 <= cc < n and b[rr][cc] == o:
                line.append((rr, cc))
                rr += dr
                cc += dc
            if line and 0 <= rr < n and 0 <= cc < n and b[rr][cc] == p:
                res += line
        return res

    def moves(p):
        return {(r, c): f for r in range(n) for c in range(n) for f in [flips(r, c, p)] if f}

    def play(r, c, p, f):
        b[r][c] = p
        for rr, cc in f:
            b[rr][cc] = p

    msg = ""
    while True:
        my = moves("X")
        cpu = moves("O")
        if not my and not cpu:
            break
        header("РЕВЕРСИ")
        x = sum(r.count("X") for r in b)
        o = sum(r.count("O") for r in b)
        print(f"  Ты {grn('●')} {x}  :  {o} {red('●')} Комп\n")
        print(col_header(n))
        for r in range(n):
            print(f"  {cyn(str(r + 1))} " + " ".join(
                grn("●") if v == "X" else red("●") if v == "O"
                else (yel("+") if (r, c) in my else dim("·")) for c, v in enumerate(b[r])))
        print(dim("  + — куда можно сходить"))
        if msg:
            print(msg)
        if my:
            m = ask("  Ход (например c2), q: ")
            if m == "q":
                return
            p = cell_parse(m, n, n)
            if not p or p not in my:
                continue
            play(*p, "X", my[p])
        else:
            msg = yel("  У тебя нет ходов — пропуск.")
        cpu = moves("O")
        if cpu:
            corner = [p for p in cpu if p[0] in (0, n - 1) and p[1] in (0, n - 1)]
            p = corner[0] if corner else max(cpu, key=lambda k: len(cpu[k]) + random.random())
            play(*p, "O", cpu[p])
            msg = f"  Компьютер сходил: {'abcdef'[p[1]]}{p[0] + 1}"
    x = sum(r.count("X") for r in b)
    o = sum(r.count("O") for r in b)
    header("РЕВЕРСИ")
    print(f"\n  Итог: ты {x} — {o} компьютер")
    if x > o:
        print(grn("  Победа! 🏆"))
        win_count("reversi_wins")
    elif x < o:
        print(red("  Компьютер победил"))
    else:
        print(yel("  Ничья"))
    pause()


# ───── Гонка ─────
def race():
    lanes, rows = 3, 9
    pos = 1
    obstacles = []
    score = 0
    while True:
        header("ГОНКА")
        print(f"  Очки: {yel(score)}   Рекорд: {SCORES.get('race', 0)}")
        for r in range(rows):
            line = ""
            for l in range(lanes):
                if r == rows - 1 and l == pos:
                    line += grn(" A ")
                elif (r, l) in obstacles:
                    line += red(" X ")
                else:
                    line += dim(" · ")
            print("    " + yel("║") + line + yel("║"))
        print(dim("  a/d — влево/вправо, Enter — прямо, q"))
        cmd = ask()
        if cmd == "q":
            break
        for k in (cmd or " "):
            if k == "a":
                pos = max(0, pos - 1)
            elif k == "d":
                pos = min(lanes - 1, pos + 1)
            obstacles = [(r + 1, l) for r, l in obstacles if r + 1 < rows]
            free = list(range(lanes))
            if random.random() < 0.55 + min(score, 60) / 200:
                l = random.choice(free)
                obstacles.append((0, l))
                if random.random() < min(score, 60) / 150:
                    free.remove(l)
                    obstacles.append((0, random.choice(free)))
            score += 1
            if (rows - 1, pos) in obstacles:
                header("ГОНКА")
                print(red(f"\n  💥 Авария! Очки: {score}"))
                if record("race", score):
                    print("  " + mag("★ Новый рекорд! ★"))
                pause()
                return


# ───── Охота за сокровищем ─────
def treasure():
    n = 8
    tr = (random.randrange(n), random.randrange(n))
    shots = {}
    for tries in range(1, 8):
        header("ОХОТА ЗА СОКРОВИЩЕМ")
        print(f"  Сокровище закопано на карте 8×8.")
        print(f"  Число — расстояние в шагах. Попытка {tries}/7\n")
        print(col_header(n))
        for r in range(n):
            row = []
            for c in range(n):
                d = shots.get((r, c))
                row.append(dim("~") if d is None else (yel(str(d)) if d < 4 else blu(str(min(d, 9)))))
            print(f"  {cyn(str(r + 1))} " + " ".join(row))
        while True:
            m = ask("\n  Копать где (например d5), q: ")
            if m == "q":
                return
            p = cell_parse(m, n, n)
            if p:
                break
        if p == tr:
            print(grn(f"\n  💰 Нашёл сокровище за {tries} попыток!"))
            if record("treasure", tries, higher_better=False):
                print("  " + mag("★ Новый рекорд! ★"))
            pause()
            return
        shots[p] = abs(p[0] - tr[0]) + abs(p[1] - tr[1])
    print(red(f"\n  Не нашёл. Оно было в {'abcdefgh'[tr[1]]}{tr[0] + 1}"))
    pause()


# ───── Сокобан ─────
SOKOBAN_LEVELS = [
    ["#######",
     "#     #",
     "# $@  #",
     "#   . #",
     "#######"],
    ["########",
     "#  .   #",
     "# $$ . #",
     "#  @   #",
     "########"],
    ["#########",
     "#   #   #",
     "# $   $ #",
     "#  .#.  #",
     "##  $  ##",
     " #  .  # ",
     " # @   # ",
     " ####### "],
]


def sokoban():
    total = 0
    for li, lv in enumerate(SOKOBAN_LEVELS, 1):
        walls, goals, boxes = set(), set(), set()
        for y, row in enumerate(lv):
            for x, ch in enumerate(row):
                if ch == "#": walls.add((x, y))
                if ch in ".*+": goals.add((x, y))
                if ch in "$*": boxes.add((x, y))
                if ch in "@+": px, py = x, y
        start = (px, py, set(boxes))
        steps = 0
        dirs = {"w": (0, -1), "s": (0, 1), "a": (-1, 0), "d": (1, 0)}
        while boxes != goals:
            header(f"СОКОБАН  уровень {li}/{len(SOKOBAN_LEVELS)}")
            print(f"  Задвинь все ящики на точки.  Шагов: {yel(steps)}\n")
            for y, row in enumerate(lv):
                line = ""
                for x in range(len(row)):
                    p = (x, y)
                    if p == (px, py): line += grn("@")
                    elif p in boxes: line += yel("■") if p in goals else mag("■")
                    elif p in walls: line += blu("█")
                    elif p in goals: line += red("·")
                    else: line += " "
                print("    " + line)
            print(dim("\n  wasd — ходить/толкать, r — заново, q"))
            cmd = ask()
            if cmd == "q":
                return
            if cmd == "r":
                px, py, boxes = start[0], start[1], set(start[2])
                steps = 0
                continue
            for k in cmd:
                if k not in dirs:
                    continue
                dx, dy = dirs[k]
                n1 = (px + dx, py + dy)
                n2 = (px + dx * 2, py + dy * 2)
                if n1 in walls:
                    continue
                if n1 in boxes:
                    if n2 in walls or n2 in boxes:
                        continue
                    boxes.remove(n1)
                    boxes.add(n2)
                px, py = n1
                steps += 1
        total += steps
        header("СОКОБАН")
        print(grn(f"\n  Уровень {li} пройден за {steps} шагов!"))
        pause("Enter — дальше")
    print(grn(f"\n  Все уровни пройдены! Всего шагов: {total} 📦"))
    if record("sokoban", total, higher_better=False):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ───── Подземелье (RPG) ─────
MONSTERS = [("Слизень", 8, 3), ("Крыса", 10, 4), ("Гоблин", 14, 5), ("Скелет", 18, 6),
            ("Волк", 22, 7), ("Орк", 26, 8), ("Тролль", 34, 10), ("Дракон", 50, 13)]


def dungeon():
    hero = {"hp": 30, "max": 30, "atk": 5, "lvl": 1, "xp": 0, "pots": 3, "gold": 0}
    floor = 1
    while True:
        idx = min(len(MONSTERS) - 1, (floor - 1) // 2 + random.randint(0, 1))
        name, mhp, matk = MONSTERS[idx]
        mhp = int(mhp * (1 + floor * 0.08))
        cur = mhp
        log = f"  Появился {red(name)}!"
        while cur > 0:
            header(f"ПОДЗЕМЕЛЬЕ  этаж {floor}")
            h = hero
            print(f"  Герой ур.{h['lvl']}  ❤ {grn(h['hp'])}/{h['max']}  ⚔ {h['atk']}"
                  f"  🧪 {h['pots']}  💰 {yel(h['gold'])}")
            bar = int(10 * cur / mhp)
            print(f"  {name}: " + red("█" * bar) + dim("░" * (10 - bar)) + f" {cur}/{mhp}\n")
            print(log + "\n")
            print("  1 Атаковать  2 Зелье (+15❤)  3 Сбежать  q")
            m = ask()
            if m == "q":
                return
            log = ""
            if m == "1":
                dmg = random.randint(h["atk"] - 2, h["atk"] + 2)
                crit = random.random() < 0.15
                if crit:
                    dmg *= 2
                cur -= dmg
                log = f"  Ты ударил на {yel(dmg)}" + (mag(" КРИТ!") if crit else "")
            elif m == "2":
                if h["pots"]:
                    h["pots"] -= 1
                    h["hp"] = min(h["max"], h["hp"] + 15)
                    log = grn("  Ты выпил зелье. +15❤")
                else:
                    log = red("  Зелий нет!")
                    continue
            elif m == "3":
                if random.random() < 0.5:
                    log = yel("  Ты сбежал на следующий этаж!")
                    break
                log = red("  Сбежать не вышло!")
            else:
                continue
            if cur > 0:
                md = random.randint(max(1, matk - 2), matk + 1)
                if random.random() < 0.1:
                    log += "\n  " + dim(f"{name} промахнулся")
                else:
                    h["hp"] -= md
                    log += f"\n  {name} бьёт на {red(md)}"
                if h["hp"] <= 0:
                    header("ПОДЗЕМЕЛЬЕ")
                    print(red(f"\n  Герой пал на этаже {floor} ☠"))
                    if record("dungeon", floor):
                        print("  " + mag("★ Новый рекорд! ★"))
                    pause()
                    return
        else:
            xp = 5 + idx * 3
            gold = random.randint(3, 8) + idx * 2
            hero["xp"] += xp
            hero["gold"] += gold
            msg = grn(f"  Победа! +{xp} опыта, +{gold} золота")
            if hero["xp"] >= hero["lvl"] * 15:
                hero["xp"] = 0
                hero["lvl"] += 1
                hero["max"] += 8
                hero["atk"] += 2
                hero["hp"] = hero["max"]
                msg += mag(f"\n  НОВЫЙ УРОВЕНЬ {hero['lvl']}! Здоровье восстановлено")
            if random.random() < 0.3:
                hero["pots"] += 1
                msg += "\n  Найдено зелье 🧪"
            while True:
                header(f"ПОДЗЕМЕЛЬЕ  этаж {floor}")
                print(msg + "\n")
                print(f"  ❤ {hero['hp']}/{hero['max']}  ⚔ {hero['atk']}  🧪 {hero['pots']}  💰 {hero['gold']}\n")
                print("  1 Вниз по лестнице")
                print("  2 Купить зелье (10💰)")
                print("  3 Заточить меч +2⚔ (30💰)")
                m = ask()
                if m == "2" and hero["gold"] >= 10:
                    hero["gold"] -= 10; hero["pots"] += 1; msg = grn("  Куплено зелье")
                elif m == "3" and hero["gold"] >= 30:
                    hero["gold"] -= 30; hero["atk"] += 2; msg = grn("  Меч заточен!")
                elif m in ("1", ""):
                    break
                elif m == "q":
                    return
        floor += 1
        record("dungeon", floor)


# ───── Рыбалка ─────
FISH = [("Карась", 0.3, 1.2), ("Окунь", 0.2, 1.5), ("Щука", 1.0, 6.0),
        ("Лещ", 0.5, 3.0), ("Сом", 3.0, 20.0), ("Старый ботинок", 0.5, 0.5)]


def fishing():
    total = 0.0
    caught = []
    for cast in range(1, 6):
        header(f"РЫБАЛКА  заброс {cast}/5")
        print(f"  Улов: {yel(f'{total:.1f}')} кг\n")
        print(blu("  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~"))
        print(blu("  ~~~~~~~~~~ ") + "o" + blu(" ~~~~~~~~~~~~~~~~"))
        print(dim("\n  Жди поклёвку… когда появится КЛЮЁТ!"))
        print(dim("  жми Enter быстрее чем за 1,2 секунды"))
        time.sleep(random.uniform(1.5, 5))
        print("\n        " + red("‼ КЛЮЁТ! ‼"))
        t0 = time.time()
        a = ask("")
        dt = time.time() - t0
        if a == "q":
            return
        if 0.08 < dt < 1.2:
            name, lo, hi = random.choice(FISH)
            w = round(random.uniform(lo, hi), 1)
            if name != "Старый ботинок":
                total += w
            caught.append(name)
            print(grn(f"  Поймал: {name} ({w} кг)! 🐟"))
        elif dt <= 0.08:
            print(red("  Рано дёрнул — рыба уплыла."))
        else:
            print(red("  Поздно — рыба сорвалась."))
        time.sleep(1.5)
    header("РЫБАЛКА")
    print(f"\n  Итог: {yel(f'{total:.1f}')} кг  ({', '.join(caught) or 'ничего'})")
    if total and record("fishing", round(total, 1)):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ───── Покер на костях ─────
def dice_poker():
    names = ["Ничего", "Пара", "Две пары", "Тройка", "Стрит", "Фулл-хаус", "Каре", "Покер!"]

    def rank(d):
        cnt = sorted([d.count(v) for v in set(d)], reverse=True)
        s = sorted(d)
        if cnt[0] == 5: r = 7
        elif cnt[0] == 4: r = 6
        elif cnt[:2] == [3, 2]: r = 5
        elif s in ([1, 2, 3, 4, 5], [2, 3, 4, 5, 6]): r = 4
        elif cnt[0] == 3: r = 3
        elif cnt[:2] == [2, 2]: r = 2
        elif cnt[0] == 2: r = 1
        else: r = 0
        return r, sum(d)

    def show(d):
        return " ".join(f"{DICE[v - 1]}{v}" for v in d)

    me_w = cpu_w = 0
    for rnd in range(1, 4):
        me = [random.randint(1, 6) for _ in range(5)]
        header(f"ПОКЕР НА КОСТЯХ  раунд {rnd}/3")
        print(f"  Счёт: ты {grn(me_w)} : {red(cpu_w)} комп\n")
        print("  Твои кости:  " + bold(show(me)))
        print("               " + dim("  ".join(str(i).center(2) for i in range(1, 6))))
        print(f"  Сейчас: {cyn(names[rank(me)[0]])}\n")
        a = ask("  Номера костей для переброса (например 135),\n  Enter — оставить: ")
        if a == "q":
            return
        for ch in set(a):
            if ch in "12345":
                me[int(ch) - 1] = random.randint(1, 6)
        cpu = [random.randint(1, 6) for _ in range(5)]
        best = max(set(cpu), key=cpu.count)
        cpu = [v if v == best else random.randint(1, 6) for v in cpu]
        rm, rc = rank(me), rank(cpu)
        print(f"\n  Ты:   {bold(show(me))}  {cyn(names[rm[0]])}")
        print(f"  Комп: {bold(show(cpu))}  {cyn(names[rc[0]])}")
        if rm > rc:
            me_w += 1; print(grn("  Раунд твой!"))
        elif rm < rc:
            cpu_w += 1; print(red("  Раунд компьютера"))
        else:
            print(yel("  Ничья"))
        pause("Enter — дальше")
    header("ПОКЕР НА КОСТЯХ")
    print(f"\n  Итог {me_w}:{cpu_w}")
    if me_w > cpu_w:
        print(grn("  Победа! 🎲"))
        win_count("dpoker_wins")
    elif me_w < cpu_w:
        print(red("  Компьютер победил"))
    else:
        print(yel("  Ничья"))
    pause()


# ───── Слово из 5 букв ─────
WORDS5 = ("книга песня ветер город школа берег лампа гроза птица огонь океан сахар "
          "повар сосна зебра лимон роман стена доска пират замок кошка носок слива "
          "груша экран карта ручка улица радио фильм поезд север добро рыбак").split()


def word5():
    secret = random.choice(WORDS5)
    rows = []
    while True:
        header("СЛОВО ИЗ 5 БУКВ")
        print("  Угадай слово за 6 попыток.")
        print(f"  {grn('■')} буква на месте  {yel('■')} есть в слове  {dim('■')} нет\n")
        for r in rows:
            print("     " + " ".join(r))
        if rows and "".join(x for x in rows[-1]).count("\033[1;32m") == 5:
            print(grn(f"\n  Угадал за {len(rows)}! 🎉"))
            if record("word5", len(rows), higher_better=False):
                print("  " + mag("★ Новый рекорд! ★"))
            break
        if len(rows) == 6:
            print(red(f"\n  Слово было: {secret.upper()}"))
            break
        g = ask(f"\n  Попытка {len(rows) + 1}/6 (q-выход): ").replace("ё", "е")
        if g == "q":
            return
        if len(g) != 5 or not all("а" <= ch <= "я" for ch in g):
            continue
        res = [None] * 5
        left = list(secret)
        for i in range(5):
            if g[i] == secret[i]:
                res[i] = grn(g[i].upper())
                left.remove(g[i])
        for i in range(5):
            if res[i] is None:
                if g[i] in left:
                    res[i] = yel(g[i].upper())
                    left.remove(g[i])
                else:
                    res[i] = dim(g[i].upper())
        rows.append(res)
    pause()


# ───── Война (карты) ─────
def war():
    deck = [v for v in range(2, 15) for _ in range(4)]
    random.shuffle(deck)
    me, cpu = deck[:26], deck[26:]
    pot = []
    nm = {11: "J", 12: "Q", 13: "K", 14: "A"}
    auto = False
    rounds = 0
    msg = ""
    while me and cpu and rounds < 400:
        if not auto:
            header("ВОЙНА")
            print(f"  Карт: ты {grn(len(me))} : {red(len(cpu))} комп\n")
            if msg:
                print(msg + "\n")
            m = ask("  Enter — открыть, a — доиграть быстро, q: ")
            if m == "q":
                return
            auto = m == "a"
        a, b = me.pop(0), cpu.pop(0)
        pot += [a, b]
        rounds += 1
        random.shuffle(pot)
        txt = f"  Ты: {bold(nm.get(a, a))}   Комп: {bold(nm.get(b, b))}"
        if a > b:
            me += pot; pot = []; msg = txt + grn("  — твоя взятка")
        elif b > a:
            cpu += pot; pot = []; msg = txt + red("  — взятка компьютера")
        else:
            msg = txt + yel("  — ВОЙНА! Карты в банк")
    header("ВОЙНА")
    print(f"\n  Сыграно раундов: {rounds}")
    if len(me) > len(cpu):
        print(grn("  Ты победил! 🃏"))
        win_count("war_wins")
    else:
        print(red("  Компьютер победил"))
    pause()


# ───── Ферма ─────
CROPS = [("Морковь", 5, 2, 12), ("Картофель", 8, 3, 20), ("Тыква", 15, 5, 45), ("Клубника", 25, 4, 60)]


def farm():
    money, day = 30, 1
    plots = [None] * 6
    msg = "  Цель: заработать 300 монет!"
    while money < 300:
        header(f"ФЕРМА  день {day}")
        print(f"  Монеты: {yel(money)} / 300\n")
        for i, p in enumerate(plots, 1):
            if p is None:
                st = dim("пусто")
            elif p[1] <= 0:
                st = grn(f"{CROPS[p[0]][0]} — ГОТОВО! 🌟")
            else:
                st = cyn(f"{CROPS[p[0]][0]} — ещё {p[1]} дн.")
            print(f"   Грядка {i}: {st}")
        print("\n" + msg + "\n")
        print("  1 Посадить  2 Собрать урожай  3 Спать (новый день)  q")
        m = ask()
        if m == "q":
            return
        msg = ""
        if m == "1":
            empty = [i for i, p in enumerate(plots) if p is None]
            if not empty:
                msg = red("  Нет свободных грядок")
                continue
            for j, (n, cost, days, price) in enumerate(CROPS, 1):
                print(f"   {cyn(str(j))} {n}: семена {cost}💰, растёт {days} дн., продажа {price}💰")
            c = ask("  Что посадить: ")
            if c.isdigit() and 1 <= int(c) <= len(CROPS):
                ci = int(c) - 1
                cnt = 0
                for i in empty:
                    if money >= CROPS[ci][1]:
                        money -= CROPS[ci][1]
                        plots[i] = [ci, CROPS[ci][2]]
                        cnt += 1
                msg = grn(f"  Посажено грядок: {cnt}") if cnt else red("  Не хватает денег")
        elif m == "2":
            got = 0
            for i, p in enumerate(plots):
                if p and p[1] <= 0:
                    got += CROPS[p[0]][3]
                    plots[i] = None
            money += got
            msg = grn(f"  Продано на {got} монет!") if got else dim("  Пока нечего собирать")
        elif m == "3":
            day += 1
            ev = random.random()
            grow = 1
            if ev < 0.15:
                grow = 2
                msg = blu("  🌧 Прошёл дождь — всё растёт быстрее!")
            elif ev < 0.25:
                busy = [i for i, p in enumerate(plots) if p]
                if busy:
                    plots[random.choice(busy)] = None
                    msg = red("  🐦 Вороны склевали одну грядку!")
            for p in plots:
                if p:
                    p[1] -= grow
            if money < 5 and all(p is None for p in plots):
                money += 10
                msg += yel("\n  Сосед одолжил 10 монет")
    header("ФЕРМА")
    print(grn(f"\n  300 монет за {day} дней! Ты лучший фермер 🚜"))
    if record("farm", day, higher_better=False):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ───── Кликер ─────
def clicker():
    st = SCORES.get("clicker") or {"coins": 0, "power": 1, "auto": 0, "t": time.time()}
    while True:
        now = time.time()
        st["coins"] += int((now - st["t"]) * st["auto"])
        st["t"] = now
        pc = 10 * st["power"] ** 2
        ac = 25 * (st["auto"] + 1) ** 2
        header("КЛИКЕР")
        print(f"  💎 Кристаллы: {yel(st['coins'])}")
        print(f"  Сила клика: {st['power']}   Авто: {st['auto']}/сек\n")
        print("         " + cyn("╭─────╮"))
        print("         " + cyn("│ ") + mag("◆◆◆") + cyn(" │"))
        print("         " + cyn("╰─────╯\n"))
        print(dim("  Enter = клик (или набери много букв: kkkkkk)"))
        print(f"  1 Сила клика +1  ({pc}💎)")
        print(f"  2 Автодобыча +1  ({ac}💎)   q — выход")
        m = ask()
        if m == "q":
            break
        if m == "1" and st["coins"] >= pc:
            st["coins"] -= pc
            st["power"] += 1
        elif m == "2" and st["coins"] >= ac:
            st["coins"] -= ac
            st["auto"] += 1
        elif m not in ("1", "2"):
            st["coins"] += st["power"] * max(1, len(m))
        record("clicker_best", st["coins"])
    SCORES["clicker"] = st
    _save()


# ───── Питомец ─────
def pet():
    st = SCORES.get("pet")
    if not st:
        header("ПИТОМЕЦ")
        name = input("  Как назовёшь питомца? ").strip() or "Бублик"
        st = {"name": name, "food": 80, "fun": 80, "energy": 80, "t": time.time(), "born": time.time()}
    msg = ""
    while True:
        now = time.time()
        mins = (now - st["t"]) / 60
        st["t"] = now
        for k, rate in (("food", 1.5), ("fun", 1.0), ("energy", 0.7)):
            st[k] = max(0, st[k] - mins * rate)
        mood = min(st["food"], st["fun"], st["energy"])
        face = ("(^ᴗ^)" if mood > 60 else "(•_•)" if mood > 30 else "(T_T)")
        if st["energy"] < 15:
            face = "(-_-) zZ"
        age = int((now - st["born"]) / 3600)
        header(f"ПИТОМЕЦ {st['name'].upper()}")
        print(f"\n          {yel(face)}")
        print("         " + mag("/|   |\\"))
        print("          " + mag("d   b") + "\n")

        def bar(v):
            n = int(v / 10)
            c = grn if v > 60 else yel if v > 30 else red
            return c("█" * n) + dim("░" * (10 - n)) + f" {int(v)}"
        print(f"  Сытость:  {bar(st['food'])}")
        print(f"  Радость:  {bar(st['fun'])}")
        print(f"  Энергия:  {bar(st['energy'])}")
        print(f"  Возраст:  {age} ч.\n")
        if msg:
            print(msg + "\n")
        print("  1 Покормить  2 Поиграть  3 Уложить спать  q")
        m = ask()
        if m == "q":
            break
        if m == "1":
            st["food"] = min(100, st["food"] + 30)
            msg = grn(f"  {st['name']} ест с удовольствием! 🍎")
        elif m == "2":
            if st["energy"] < 10:
                msg = red(f"  {st['name']} слишком устал")
            else:
                st["fun"] = min(100, st["fun"] + 30)
                st["energy"] = max(0, st["energy"] - 10)
                st["food"] = max(0, st["food"] - 5)
                msg = grn(f"  {st['name']} весело прыгает! ⚽")
        elif m == "3":
            st["energy"] = 100
            msg = blu(f"  {st['name']} выспался 💤")
    SCORES["pet"] = st
    _save()


# ───── Гомоку (5 в ряд) ─────
def gomoku():
    n = 9
    b = [["."] * n for _ in range(n)]
    D = ((0, 1), (1, 0), (1, 1), (1, -1))

    def line_len(r, c, p, dr, dc):
        cnt = 1
        open_ends = 0
        for s in (1, -1):
            rr, cc = r + dr * s, c + dc * s
            while 0 <= rr < n and 0 <= cc < n and b[rr][cc] == p:
                cnt += 1
                rr += dr * s
                cc += dc * s
            if 0 <= rr < n and 0 <= cc < n and b[rr][cc] == ".":
                open_ends += 1
        return cnt, open_ends

    def wins(r, c, p):
        return any(line_len(r, c, p, dr, dc)[0] >= 5 for dr, dc in D)

    def score_cell(r, c):
        total = 0
        for p, w in (("O", 1.1), ("X", 1.0)):
            for dr, dc in D:
                cnt, op = line_len(r, c, p, dr, dc)
                if cnt >= 5: total += 100000 * w
                elif cnt == 4: total += (5000 if op == 2 else 800) * w
                elif cnt == 3: total += (400 if op == 2 else 50) * w
                elif cnt == 2: total += (20 if op == 2 else 5) * w
        return total + random.random()

    def draw(last=None):
        header("ГОМОКУ — 5 В РЯД")
        print(col_header(n))
        for r in range(n):
            row = []
            for c in range(n):
                v = b[r][c]
                if v == "X": row.append(grn("X"))
                elif v == "O": row.append(red("O") if (r, c) != last else mag("O"))
                else: row.append(dim("·"))
            print(f"  {cyn(str(r + 1))} " + " ".join(row))
        print(dim("  Собери 5 в линию раньше компьютера"))

    last = None
    while True:
        draw(last)
        m = ask("  Ход (например e5), q: ")
        if m == "q":
            return
        p = cell_parse(m, n, n)
        if not p or b[p[0]][p[1]] != ".":
            continue
        b[p[0]][p[1]] = "X"
        if wins(*p, "X"):
            draw(); print(grn("\n  Победа! 🏆")); win_count("gomoku_wins"); break
        empty = [(r, c) for r in range(n) for c in range(n) if b[r][c] == "."]
        if not empty:
            draw(); print(yel("\n  Ничья")); break
        last = max(empty, key=lambda q: score_cell(*q))
        b[last[0]][last[1]] = "O"
        if wins(*last, "O"):
            draw(last); print(red("\n  Компьютер победил")); break
    pause()


# ───── Скачки ─────
def horses():
    names = ["Буря", "Молния", "Ветерок", "Комета", "Гром"]
    header("СКАЧКИ")
    for i, nm in enumerate(names, 1):
        print(f"   {cyn(str(i))}  {nm}")
    m = ask("\n  На кого ставишь (1-5): ")
    if not (m.isdigit() and 1 <= int(m) <= 5):
        return
    pick = int(m) - 1
    pos = [0] * 5
    finish = 26
    while max(pos) < finish:
        for i in range(5):
            pos[i] += random.choice((0, 1, 1, 2, 2, 3))
        header("СКАЧКИ")
        for i, nm in enumerate(names):
            p = min(pos[i], finish)
            lane = "·" * p + "🐎" + " " * (finish - p)
            lbl = yel(nm.ljust(8)) if i == pick else nm.ljust(8)
            print(f"  {lbl}|{lane}|")
        time.sleep(0.25)
    win = max(range(5), key=lambda i: (pos[i], random.random()))
    print(f"\n  Победил: {bold(names[win])}!")
    if win == pick:
        print(grn("  Твоя лошадь первая! 🏆"))
        win_count("horse_wins")
    else:
        print(red("  Не повезло."))
    pause()


# ───── Пенальти ─────
def penalty():
    me = cpu = 0
    sides = {"1": "влево", "2": "в центр", "3": "вправо"}
    for rnd in range(1, 6):
        header(f"ПЕНАЛЬТИ  удар {rnd}/5")
        print(f"  Счёт: ты {grn(me)} : {red(cpu)} комп\n")
        print("    ┌─────────────────┐")
        print("    │  1     2     3  │")
        print("    │       (o)       │")
        print("    └─────────────────┘")
        print("             ⚽\n")
        s = ask("  Ты бьёшь: 1 влево, 2 центр, 3 вправо: ")
        if s == "q":
            return
        if s not in sides:
            s = random.choice("123")
        k = random.choice("123")
        if s != k:
            me += 1
            print(grn(f"  ГОЛ! Вратарь прыгнул {sides[k]}"))
        else:
            print(red(f"  Вратарь поймал {sides[k]}!"))
        time.sleep(1)
        s = ask("\n  Теперь ты вратарь. Куда прыгнешь (1-3): ")
        if s not in sides:
            s = random.choice("123")
        k = random.choice("123")
        if s != k:
            cpu += 1
            print(red(f"  Гол… мяч полетел {sides[k]}"))
        else:
            print(grn(f"  ПОЙМАЛ! Мяч летел {sides[k]}"))
        time.sleep(1.2)
    header("ПЕНАЛЬТИ")
    print(f"\n  Итог {me}:{cpu}")
    if me > cpu:
        print(grn("  Победа! ⚽🏆"))
        win_count("penalty_wins")
    elif me < cpu:
        print(red("  Поражение"))
    else:
        print(yel("  Ничья"))
    pause()


# ───── Загадки ─────
RIDDLES = [
    ("Зимой и летом — одним цветом.", ["ель", "елка", "ёлка"]),
    ("Сидит дед, во сто шуб одет.\n  Кто его раздевает, тот слёзы проливает.", ["лук"]),
    ("Без окон, без дверей —\n  полна горница людей.", ["огурец"]),
    ("Висит груша — нельзя скушать.", ["лампочка", "лампа"]),
    ("Не лает, не кусает,\n  а в дом не пускает.", ["замок"]),
    ("Два конца, два кольца,\n  а посередине — гвоздик.", ["ножницы"]),
    ("Летом серый, зимой белый.", ["заяц"]),
    ("Течёт, течёт — не вытечет,\n  бежит, бежит — не выбежит.", ["река"]),
    ("Красна девица сидит в темнице,\n  а коса на улице.", ["морковь", "морковка"]),
    ("Кто приходит, кто уходит —\n  все её за ручку водят.", ["дверь"]),
    ("Что можно увидеть с закрытыми глазами?", ["сон"]),
    ("Чем больше из неё берёшь,\n  тем больше она становится.", ["яма"]),
]


def riddles():
    score = 0
    rs = random.sample(RIDDLES, 6)
    for i, (q, ans) in enumerate(rs, 1):
        header(f"ЗАГАДКИ  {i}/6")
        print(f"  Очки: {yel(score)}\n\n  {bold(q)}\n")
        a = ask("  Ответ (q-выход): ")
        if a == "q":
            return
        norm = lambda s: s.replace("ё", "е").strip()
        if norm(a) in [norm(x) for x in ans]:
            score += 1
            print(grn("  Верно! 🎉"))
        else:
            print(red(f"  Ответ: {ans[0]}"))
        time.sleep(1.3)
    header("ЗАГАДКИ")
    print(f"\n  Отгадано: {yel(score)}/6")
    if record("riddles", score):
        print("  " + mag("★ Новый рекорд! ★"))
    pause()


# ───── Лестницы и горки ─────
def ladders():
    jumps = {3: 16, 8: 22, 20: 34, 28: 41, 36: 44,
             17: 5, 26: 11, 33: 19, 39: 24, 47: 30}
    pos = {"me": 0, "cpu": 0}
    msg = "  Лестницы ведут вверх ⬆, горки вниз ⬇"
    while True:
        header("ЛЕСТНИЦЫ И ГОРКИ")
        line = ""
        for i in range(1, 51):
            if pos["me"] == i and pos["cpu"] == i: ch = mag("&")
            elif pos["me"] == i: ch = grn("@")
            elif pos["cpu"] == i: ch = red("C")
            elif i in jumps: ch = yel("⬆") if jumps[i] > i else blu("⬇")
            else: ch = dim("·")
            line += ch
            if i % 10 == 0:
                print(f"  {i - 9:>2}-{i:<2} " + line)
                line = ""
        print(f"\n  Ты {grn('@')}: {pos['me']}   Комп {red('C')}: {pos['cpu']}   (финиш 50)\n")
        print(msg + "\n")
        m = ask("  Enter — бросить кубик, q: ")
        if m == "q":
            return
        msg = ""
        for who in ("me", "cpu"):
            d = random.randint(1, 6)
            p = pos[who] + d
            nm = "Ты" if who == "me" else "Комп"
            msg += f"  {nm}: {DICE[d - 1]} {d}"
            if p in jumps:
                msg += (yel(f" лестница → {jumps[p]}") if jumps[p] > p else blu(f" горка → {jumps[p]}"))
                p = jumps[p]
            msg += "\n"
            pos[who] = p
            if p >= 50:
                header("ЛЕСТНИЦЫ И ГОРКИ")
                print(msg)
                if who == "me":
                    print(grn("  Ты первый на финише! 🏆"))
                    win_count("ladder_wins")
                else:
                    print(red("  Компьютер добрался первым"))
                pause()
                return


# ───── Бомба ─────
def bomb():
    code = random.randint(1, 200)
    limit = 40
    t0 = time.time()
    tries = 0
    msg = ""
    while True:
        left = limit - int(time.time() - t0)
        header("ОБЕЗВРЕДЬ БОМБУ")
        if left <= 0:
            print(red("\n  💥 БУМ! Время вышло."))
            print(f"  Код был: {code}")
            break
        print(f"  Угадай код от 1 до 200.\n  ⏱ Осталось: {red(left) if left < 10 else yel(left)} сек\n")
        print("        " + red("[ ●  " + f"{left:02d}" + "  ● ]"))
        print("         " + yel("\\|/ ") + dim("провода") + "\n")
        if msg:
            print(msg + "\n")
        a = ask("  Код: ")
        if a == "q":
            return
        if not a.isdigit():
            continue
        if time.time() - t0 > limit:
            continue
        tries += 1
        n = int(a)
        if n == code:
            left = limit - int(time.time() - t0)
            header("ОБЕЗВРЕДЬ БОМБУ")
            print(grn(f"\n  ✂ Бомба обезврежена! Осталось {left} сек"))
            if record("bomb", left):
                print("  " + mag("★ Новый рекорд! ★"))
            break
        msg = yel(f"  {n}: код БОЛЬШЕ ⬆") if n < code else blu(f"  {n}: код МЕНЬШЕ ⬇")
    pause()


# ═════════════════════════ ПЕСОЧНИЦА «БЛОКОКОП» ═════════════════════════
# Свой 2D-мир из блоков: копай, собирай ресурсы, крафти кирки, строй.
BLOCKS = {
    # код: (символ, цвет, название, нужный уровень кирки)
    " ": (" ", None, "воздух", 0),
    "g": ('"', "1;32", "трава", 0),
    "d": ("%", "33", "земля", 0),
    "s": ("#", "37", "камень", 1),
    "c": ("*", "1;30", "уголь", 1),
    "i": ("i", "1;37", "железо", 2),
    "o": ("o", "1;33", "золото", 3),
    "v": ("♦", "1;36", "алмаз", 3),
    "w": ("|", "33", "бревно", 0),
    "l": ("&", "32", "листва", 0),
    "p": ("=", "33", "доски", 0),
    "k": ("▓", "31", "кирпич", 1),
    "t": ("!", "1;33", "факел", 0),
    "b": ("█", "2", "бедрок", 99),
}
DROPS = {"g": "d", "l": None}
PICKS = ["руки", "деревянная", "каменная", "железная"]
RECIPES = [
    ("Доски ×4", {"w": 1}, ("p", 4)),
    ("Деревянная кирка", {"p": 3}, ("pick", 1)),
    ("Каменная кирка", {"s": 3, "p": 2}, ("pick", 2)),
    ("Железная кирка", {"i": 3, "p": 2}, ("pick", 3)),
    ("Факелы ×4", {"c": 1, "p": 1}, ("t", 4)),
    ("Кирпич ×2", {"s": 2}, ("k", 2)),
]
WORLD_W, WORLD_H = 90, 26


def _world_path():
    return SCORES_FILE.replace(".mini_console_scores.json", ".blockdig_world.json") if SCORES_FILE else None


def gen_world():
    W, H = WORLD_W, WORLD_H
    w = [[" "] * W for _ in range(H)]
    tops = []
    h = H // 2 - 3
    for x in range(W):
        h = max(6, min(H - 12, h + random.choice((-1, 0, 0, 0, 1))))
        tops.append(h)
        for y in range(h, H):
            depth = y - h
            if depth == 0:
                t = "g"
            elif depth < 3:
                t = "d"
            else:
                r = random.random()
                t = "s"
                if r < 0.07: t = "c"
                elif r < 0.11 and depth > 5: t = "i"
                elif r < 0.13 and depth > 9: t = "o"
                elif r < 0.145 and depth > 11: t = "v"
            w[y][x] = t
        w[H - 1][x] = "b"
    for _ in range(7):  # пещеры
        x, y = random.randrange(W), random.randrange(H // 2 + 2, H - 3)
        for _ in range(random.randint(20, 45)):
            for dx in (0, 1):
                for dy in (0, 1):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < W and tops[xx] + 3 < yy < H - 1:
                        w[yy][xx] = " "
            x = max(1, min(W - 2, x + random.choice((-1, 0, 1))))
            y = max(tops[x] + 4, min(H - 3, y + random.choice((-1, 0, 1))))
    x = 3
    while x < W - 3:  # деревья
        if random.random() < 0.35:
            top = tops[x]
            th = random.randint(3, 4)
            for k in range(1, th + 1):
                w[top - k][x] = "w"
            for dy in (-th - 1, -th, -th + 1):
                for dx in (-1, 0, 1):
                    yy, xx = top + dy, x + dx
                    if w[yy][xx] == " ":
                        w[yy][xx] = "l"
            x += 4
        x += 1
    seen = [[y <= tops[x] for x in range(W)] for y in range(H)]
    px = W // 2
    return {"w": w, "seen": seen, "x": px, "y": tops[px] - 1,
            "inv": {}, "pick": 0, "sel": None, "days": 0}


def blockdig():
    path = _world_path()
    st = None
    header("БЛОКОКОП")
    print("  Песочница: копай, крафти, строй!\n")
    saved = path and os.path.exists(path)
    if saved:
        print("  1  Продолжить свой мир")
        print("  2  Новый мир")
        if ask() == "1":
            try:
                with open(path) as f:
                    d = json.load(f)
                d["w"] = [list(r) for r in d["w"]]
                d["seen"] = [[ch == "1" for ch in r] for r in d["seen"]]
                st = d
            except Exception:
                st = None
    if st is None:
        print(dim("  Генерирую мир…"))
        st = gen_world()
    W, H = WORLD_W, WORLD_H
    w, seen, inv = st["w"], st["seen"], st["inv"]
    msg = "  Добро пожаловать! Сруби дерево: подойди и иди в него."

    def save():
        if not path:
            return
        try:
            d = dict(st)
            d["w"] = ["".join(r) for r in w]
            d["seen"] = ["".join("1" if v else "0" for v in r) for r in seen]
            with open(path, "w") as f:
                json.dump(d, f)
        except Exception:
            pass

    def solid(x, y):
        if x < 0 or x >= W or y >= H:
            return True
        if y < 0:
            return False
        return w[y][x] not in (" ", "t")

    def reveal(cx, cy, rad):
        for y in range(max(0, cy - rad), min(H, cy + rad + 1)):
            for x in range(max(0, cx - rad), min(W, cx + rad + 1)):
                if (x - cx) ** 2 + (y - cy) ** 2 <= rad * rad + 1:
                    seen[y][x] = True

    def mine(x, y):
        if not (0 <= x < W and 0 <= y < H):
            return ""
        b = w[y][x]
        if b == " ":
            return ""
        need = BLOCKS[b][3]
        if need > st["pick"]:
            return red(f"  Нужна кирка получше, чтобы добыть: {BLOCKS[b][2]}")
        w[y][x] = " "
        drop = DROPS.get(b, b)
        if drop:
            inv[drop] = inv.get(drop, 0) + 1
            if drop == "v":
                SCORES["diamonds"] = SCORES.get("diamonds", 0) + 1
                _save()
                return mag("  ♦ АЛМАЗ! Отличная находка!")
            return grn(f"  +1 {BLOCKS[drop][2]}")
        return dim("  Листва рассыпалась")

    def place(x, y):
        sel = st["sel"]
        if not sel or inv.get(sel, 0) <= 0:
            return red("  Выбери блок: команда i")
        if not (0 <= x < W and 0 <= y < H) or w[y][x] != " " or (x, y) == (st["x"], st["y"]):
            return red("  Сюда нельзя поставить")
        w[y][x] = sel
        inv[sel] -= 1
        if inv[sel] == 0:
            del inv[sel]
        if sel == "t":
            reveal(x, y, 5)
        return grn(f"  Поставлен блок: {BLOCKS[sel][2]}")

    def gravity():
        while not solid(st["x"], st["y"] + 1):
            st["y"] += 1

    def draw():
        header("БЛОКОКОП")
        VW, VH = 31, 13
        x0 = max(0, min(W - VW, st["x"] - VW // 2))
        y0 = max(0, min(H - VH, st["y"] - VH // 2))
        for y in range(y0, y0 + VH):
            row = ""
            for x in range(x0, x0 + VW):
                if (x, y) == (st["x"], st["y"]):
                    row += col("1;35", "@")
                elif not seen[y][x]:
                    row += dim("░")
                else:
                    sym, c, _, _ = BLOCKS[w[y][x]]
                    row += col(c, sym) if c else sym
            print(" " + row)
        items = "  ".join(f"{BLOCKS[k][0]}{v}" for k, v in sorted(inv.items()))
        sel = st["sel"]
        print(f" Кирка: {cyn(PICKS[st['pick']])}  Блок: {yel(BLOCKS[sel][2]) if sel else dim('—')}")
        print(f" Глубина: {max(0, st['y'] - 10)}  Сумка: {items or dim('пусто')}")
        if msg:
            print(msg)
        print(dim(" a/d идти·копать  w прыжок  s копать вниз"))
        print(dim(" p+напр. ставить (pd, ps)  i блок  c крафт  q"))

    reveal(st["x"], st["y"], 3)
    while True:
        draw()
        cmd = ask()
        if cmd == "q":
            save()
            print(grn("  Мир сохранён!"))
            time.sleep(0.6)
            return
        if cmd == "i":
            items = [k for k in inv if k in BLOCKS and k not in (" ",)]
            if not items:
                msg = red("  В сумке нет блоков")
                continue
            for j, k in enumerate(items, 1):
                print(f"   {cyn(str(j))} {BLOCKS[k][2]} ×{inv[k]}")
            a = ask("  Какой блок выбрать: ")
            if a.isdigit() and 1 <= int(a) <= len(items):
                st["sel"] = items[int(a) - 1]
                msg = grn(f"  Выбран блок: {BLOCKS[st['sel']][2]}")
            continue
        if cmd == "c":
            header("КРАФТ")
            for j, (name, need, _) in enumerate(RECIPES, 1):
                ok = all(inv.get(k, 0) >= v for k, v in need.items())
                parts = ", ".join(f"{BLOCKS[k][2]} {v}" for k, v in need.items())
                print(f"  {cyn(str(j))} {grn(name) if ok else dim(name)}  ← {parts}")
            a = ask("\n  Что скрафтить (Enter — назад): ")
            if a.isdigit() and 1 <= int(a) <= len(RECIPES):
                name, need, (out, n) = RECIPES[int(a) - 1]
                if all(inv.get(k, 0) >= v for k, v in need.items()):
                    if out == "pick" and st["pick"] >= n:
                        msg = yel("  У тебя уже есть такая или лучше")
                        continue
                    for k, v in need.items():
                        inv[k] -= v
                        if inv[k] == 0:
                            del inv[k]
                    if out == "pick":
                        st["pick"] = n
                    else:
                        inv[out] = inv.get(out, 0) + n
                    msg = grn(f"  Скрафчено: {name}!")
                else:
                    msg = red("  Не хватает ресурсов")
            continue
        msg = ""
        i = 0
        while i < len(cmd):
            k = cmd[i]
            x, y = st["x"], st["y"]
            jumped = False
            if k in "ad":
                dx = -1 if k == "a" else 1
                if solid(x + dx, y):
                    msg = mine(x + dx, y) or msg
                else:
                    st["x"] += dx
            elif k == "w":
                if solid(x, y - 1):
                    msg = mine(x, y - 1) or msg
                elif solid(x, y + 1):
                    st["y"] -= 1
                    jumped = True
            elif k == "s":
                msg = mine(x, y + 1) or msg
            elif k == "p" and i + 1 < len(cmd):
                i += 1
                d = {"a": (-1, 0), "d": (1, 0), "w": (0, -1), "s": (0, 1)}.get(cmd[i])
                if d:
                    msg = place(x + d[0], y + d[1])
            i += 1
            if not jumped:
                gravity()
            reveal(st["x"], st["y"], 3)
        gravity()
        reveal(st["x"], st["y"], 3)


# ═════════════════════════ ОББИ-ПАРК ═════════════════════════
# Паркур по уровням: прыгай по платформам, не наступай в лаву,
# собирай монеты и покупай скины в магазине.
OBBY_LEVELS = [
    ("Разминка", [
        "                                              ",
        "                         o                    ",
        "               o        ###          o      E ",
        " S     o      ###             F     ###   ####",
        "#######^^####^^^^##########^^####^^^####^^####",
    ]),
    ("Башни", [
        "                                   o          ",
        "                 o               #####      E ",
        "               #####   H              H   ####",
        "        o         #    H     o        H   #   ",
        "  S    ###        #    H    ###   F   H   #   ",
        "#####^^^^^^###^^^^#######^^^^^^#######^^^#####",
    ]),
    ("Лавовая река", [
        "                                              ",
        "         o          o         o          o    ",
        "  S                     F                   E ",
        "#####   ###   ##   ###  ###   ##   ###   #####",
        "^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^",
    ]),
    ("Небесный финал", [
        "                                         E    ",
        "                                  o    ####   ",
        "                       H        ####   #      ",
        "              o        H   o         H        ",
        "            ####   F   H  ###        H        ",
        "   S    ##        ###  H        ##   H        ",
        "######^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^",
    ]),
]
SKINS = [("@", "1;35", 0), ("&", "1;32", 15), ("☺", "1;33", 30),
         ("Ω", "1;36", 50), ("♞", "1;31", 80), ("★", "1;34", 120)]
OBBY_MOVES = {"a": [(-1, 0)], "d": [(1, 0)], "w": [(0, -1)] * 3,
              "e": [(0, -1)] * 2 + [(1, 0)] * 4, "q": [(0, -1)] * 2 + [(-1, 0)] * 4,
              "r": [(0, -1)] * 3 + [(1, 0)] * 2, "s": [(0, 1)]}


def obby_grid(rows):
    width = max(len(r) for r in rows)
    return [r.ljust(width) for r in rows]


def obby_move(lv, x, y, k):
    """Один ход. Возвращает (x, y, умер, клетки_по_пути)."""
    H, W = len(lv), len(lv[0])

    def at(xx, yy):
        if xx < 0 or xx >= W:
            return "#"
        if yy < 0:
            return " "
        if yy >= H:
            return "^"
        return lv[yy][xx]

    on_ladder = at(x, y) == "H"
    standing = at(x, y + 1) == "#" or on_ladder or at(x, y + 1) == "H"
    steps = OBBY_MOVES.get(k, [])
    if k in "wqer" and not standing:
        steps = []
    if k == "w" and on_ladder:
        steps = [(0, -1)]
    if k == "s" and not (on_ladder or at(x, y + 1) == "H"):
        steps = []
    path = []
    for dx, dy in steps:
        nx, ny = x + dx, y + dy
        if at(nx, ny) == "#":
            break
        x, y = nx, ny
        path.append((x, y))
        if at(x, y) == "^":
            return x, y, True, path
    while at(x, y) != "H" and at(x, y + 1) not in ("#", "H"):
        y += 1
        path.append((x, y))
        if at(x, y) == "^":
            return x, y, True, path
    return x, y, False, path


def obby():
    data = SCORES.get("obby") or {"coins": 0, "skins": [0], "skin": 0, "done": 0}
    while True:
        header("ОББИ-ПАРК")
        sym, c, _ = SKINS[data["skin"]]
        print(f"  Твой персонаж: {col(c, sym)}   Монеты: {yel(data['coins'])}\n")
        for i, (name, _) in enumerate(OBBY_LEVELS, 1):
            if i <= data["done"] + 1:
                mark = grn("✔") if i <= data["done"] else yel("▶")
                print(f"   {cyn(str(i))}  {name} {mark}")
            else:
                print(f"   {dim(str(i) + '  ' + name + ' 🔒')}")
        print(f"\n   {cyn('m')}  Магазин скинов")
        print(f"   {cyn('q')}  Выход")
        m = ask()
        if m == "q":
            break
        if m == "m":
            while True:
                header("МАГАЗИН СКИНОВ")
                print(f"  Монеты: {yel(data['coins'])}\n")
                for i, (s, cc, price) in enumerate(SKINS, 1):
                    own = i - 1 in data["skins"]
                    tag = grn("надет") if data["skin"] == i - 1 else ("есть" if own else f"{price}💰")
                    print(f"   {cyn(str(i))}  {col(cc, s)}   {tag}")
                a = ask("\n  Номер скина (Enter — назад): ")
                if not (a.isdigit() and 1 <= int(a) <= len(SKINS)):
                    break
                j = int(a) - 1
                if j in data["skins"]:
                    data["skin"] = j
                elif data["coins"] >= SKINS[j][2]:
                    data["coins"] -= SKINS[j][2]
                    data["skins"].append(j)
                    data["skin"] = j
            continue
        if m.isdigit() and 1 <= int(m) <= min(len(OBBY_LEVELS), data["done"] + 1):
            li = int(m) - 1
            res = obby_play(li, data)
            if res and li + 1 > data["done"]:
                data["done"] = li + 1
        SCORES["obby"] = data
        _save()
    SCORES["obby"] = data
    _save()


def obby_play(li, data):
    name, rows = OBBY_LEVELS[li]
    lv = obby_grid(rows)
    H, W = len(lv), len(lv[0])
    sx = sy = 0
    for yy, r in enumerate(lv):
        if "S" in r:
            sx, sy = r.index("S"), yy
    x, y = sx, sy
    check = (sx, sy)
    coins_taken = set()
    deaths = 0
    msg = ""
    sym, c, _ = SKINS[data["skin"]]
    while True:
        header(f"ОББИ: {name}")
        print(f"  Монеты: {yel(len(coins_taken))}   Падений: {red(deaths)}")
        VW = 34
        x0 = max(0, min(W - VW, x - VW // 2))
        for yy in range(H):
            row = ""
            for xx in range(x0, x0 + VW):
                ch = lv[yy][xx]
                if (xx, yy) == (x, y):
                    row += col(c, sym)
                elif ch == "#": row += blu("█")
                elif ch == "^": row += red("▲")
                elif ch == "o": row += " " if (xx, yy) in coins_taken else yel("o")
                elif ch == "H": row += yel("H")
                elif ch == "F": row += grn("F") if (xx, yy) == check else cyn("F")
                elif ch == "E": row += mag("E")
                else: row += " "
            print("  " + row)
        if msg:
            print(msg)
        print(dim("  a/d шаг  e прыжок→  q прыжок←  r высоко→"))
        print(dim("  w вверх  s вниз по лестнице H   x выход"))
        print(dim("  ▲ лава  F чекпоинт  E финиш"))
        cmd = ask()
        if cmd == "x":
            return False
        msg = ""
        for k in cmd:
            x, y, dead, path = obby_move(lv, x, y, k)
            for p in path + [(x, y)]:
                if 0 <= p[1] < H and lv[p[1]][p[0]] == "o":
                    coins_taken.add(p)
            if dead:
                deaths += 1
                x, y = check
                msg = red("  🔥 Лава! Возврат на чекпоинт")
                break
            if 0 <= y < H and lv[y][x] == "F" and check != (x, y):
                check = (x, y)
                msg = grn("  Чекпоинт!")
            if any(0 <= p[1] < H and lv[p[1]][p[0]] == "E" for p in path + [(x, y)]):
                bonus = 5
                data["coins"] += len(coins_taken) + bonus
                header(f"ОББИ: {name}")
                print(grn(f"\n  🏁 Уровень пройден!"))
                print(f"  Монет собрано: {len(coins_taken)} + бонус {bonus}")
                print(f"  Падений: {deaths}")
                pause()
                return True


# ───────────────────────── МЕНЮ ─────────────────────────
LOGO = r"""
  __  __ ___ _  _ ___
 |  \/  |_ _| \| |_ _|
 | |\/| || || .` || |
 |_|  |_|___|_|\_|___|
   C O N S O L E  50
"""

CATEGORIES = [
    ("⛏  Песочницы", [
        ("Блококоп (копай и строй)", blockdig),
        ("Обби-парк (паркур, скины)", obby),
    ]),
    ("🕹  Аркады", [
        ("Змейка", snake_menu),
        ("Гонка", race),
        ("Реакция", reaction),
        ("Рыбалка", fishing),
        ("Кликер", clicker),
        ("Пенальти", penalty),
        ("Лабиринт", maze),
        ("Подземелье (RPG)", dungeon),
    ]),
    ("🧩 Головоломки", [
        ("2048", game_2048),
        ("Сапёр", minesweeper),
        ("Пятнашки", fifteen),
        ("Выключи свет", lights_out),
        ("Ханойская башня", hanoi),
        ("Судоку 4×4", sudoku),
        ("Сокобан", sokoban),
        ("Память (пары)", memory),
        ("Повтори цифры", simon),
        ("Жизнь (автомат)", life),
    ]),
    ("♟  Настольные", [
        ("Крестики-нолики", tic_tac_toe),
        ("4 в ряд", connect4),
        ("Реверси", reversi),
        ("Гомоку (5 в ряд)", gomoku),
        ("Морской бой", battleship),
        ("Спички", matches),
        ("Лестницы и горки", ladders),
        ("Свинья (кости)", pig),
        ("Покер на костях", dice_poker),
    ]),
    ("🃏 Карты и удача", [
        ("Блэкджек 21", blackjack),
        ("Больше-меньше", higher_lower),
        ("Война", war),
        ("Слот-машина", slots),
        ("Рулетка", roulette),
        ("Скачки", horses),
        ("Монетка", coin),
        ("Камень-ножницы-бумага", rps),
    ]),
    ("📚 Слова и ум", [
        ("Виселица", hangman),
        ("Анаграммы", anagrams),
        ("Слово из 5 букв", word5),
        ("Викторина", quiz),
        ("Загадки", riddles),
        ("Быки и коровы", bulls_cows),
        ("Угадай число", guess_number),
        ("Устный счёт", math_quiz),
        ("Печать на скорость", typing),
        ("Охота за сокровищем", treasure),
        ("Обезвредь бомбу", bomb),
    ]),
    ("🐣 Симуляторы", [
        ("Ферма", farm),
        ("Питомец", pet),
    ]),
]

ALL_GAMES = [g for _, games in CATEGORIES for g in games]

RECORDS = [
    ("snake", "Змейка", ""), ("2048", "2048", ""), ("race", "Гонка", ""),
    ("reaction", "Реакция", " мс"), ("fishing", "Рыбалка", " кг"),
    ("dungeon", "Подземелье (этаж)", ""), ("maze", "Лабиринт", " c"),
    ("mines_time", "Сапёр", " c"), ("fifteen", "Пятнашки (ходов)", ""),
    ("lights", "Выключи свет", ""), ("hanoi", "Ханой (ходов)", ""),
    ("sokoban", "Сокобан (шагов)", ""), ("memory", "Память (ходов)", ""),
    ("simon", "Повтори цифры", ""), ("ttt_wins", "Крестики (побед)", ""),
    ("c4_wins", "4 в ряд (побед)", ""), ("reversi_wins", "Реверси (побед)", ""),
    ("gomoku_wins", "Гомоку (побед)", ""), ("bs_wins", "Морской бой", ""),
    ("bj_best", "Блэкджек (фишки)", ""), ("hilo", "Больше-меньше", ""),
    ("slot_best", "Слоты (монеты)", ""), ("roulette", "Рулетка", ""),
    ("coin", "Монетка (серия)", ""), ("hang_wins", "Виселица", ""),
    ("anagram", "Анаграммы", ""), ("word5", "Слово из 5", ""),
    ("quiz", "Викторина", "/10"), ("riddles", "Загадки", "/6"),
    ("bulls", "Быки и коровы", ""), ("guess", "Угадай число", ""),
    ("math", "Устный счёт", ""), ("typing", "Печать", " зн/мин"),
    ("treasure", "Сокровище", ""), ("bomb", "Бомба (сек)", ""),
    ("farm", "Ферма (дней)", ""), ("clicker_best", "Кликер", "💎"),
    ("diamonds", "Блококоп (алмазов)", ""),
]


def show_scores():
    header("РЕКОРДЫ")
    any_rec = False
    for key, name, suf in RECORDS:
        v = SCORES.get(key)
        if v is not None and not isinstance(v, dict):
            print(f"  {name:<22}{yel(str(v) + suf)}")
            any_rec = True
    ob = SCORES.get("obby")
    if ob:
        print(f"  {'Обби (уровней)':<22}{yel(ob.get('done', 0))}")
        any_rec = True
    if not any_rec:
        print(dim("\n  Пока пусто — поиграй!"))
    pause()


def boot():
    clear()
    for line in LOGO.splitlines():
        print(mag(line))
        time.sleep(0.05)
    print(dim("   загрузка "), end="", flush=True)
    for _ in range(12):
        print(grn("▮"), end="", flush=True)
        time.sleep(0.03)
    time.sleep(0.2)


def category_menu(title, games):
    while True:
        header(title.strip())
        for i, (name, _) in enumerate(games, 1):
            print(f"  {cyn(str(i).rjust(2))}  {name}")
        print(f"   {cyn('0')}  Назад")
        m = ask("\n Выбор: ")
        if m in ("0", "q", ""):
            return
        if m.isdigit() and 1 <= int(m) <= len(games):
            games[int(m) - 1][1]()


def main():
    boot()
    while True:
        clear()
        print(mag(LOGO))
        for i, (title, games) in enumerate(CATEGORIES, 1):
            print(f"   {cyn(str(i))}  {title}  {dim('(' + str(len(games)) + ')')}")
        print(f"   {cyn('s')}  🎲 Случайная игра")
        print(f"   {cyn('r')}  🏆 Рекорды")
        print(f"   {cyn('q')}  Выключить")
        print(dim(f"\n   Всего игр: {len(ALL_GAMES)}"))
        m = ask(" Выбор: ")
        if m == "q":
            clear()
            print(mag("  Пока! 👾"))
            return
        if m == "r":
            show_scores()
        elif m == "s":
            name, fn = random.choice(ALL_GAMES)
            header("СЛУЧАЙНАЯ ИГРА")
            print(f"\n  Выпало: {bold(name)}!")
            time.sleep(1.2)
            fn()
        elif m.isdigit() and 1 <= int(m) <= len(CATEGORIES):
            category_menu(*CATEGORIES[int(m) - 1])


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(RST)
        sys.exit(0)
