import tkinter as tk
import urllib.request
import json
import html
import random

# ================= CONFIG =================
WINDOW_W, WINDOW_H = 600, 530
TIMER_TICK = 0.1

DEFAULT_LIVES = 3
DEFAULT_TIME = 10.0

CATEGORIES = {
    "General Knowledge": 9,
    "Science & Computers": 18,
    "Video Games": 15,
    "Movies": 11,
    "Anime": 31
}

BASE_URL = "https://opentdb.com/api.php"

BG_MAIN = "#1e1e1e"
BG_TOP = "#111111"
BTN_BG = "#2d2d2d"

METER_WIDTH = 420
METER_HEIGHT = 18


# ================= APP =================
class TriviaGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Trivia Game")
        self.root.geometry(f"{WINDOW_W}x{WINDOW_H}")
        self.root.resizable(False, False)
        self.root.configure(bg=BG_MAIN)

        self.container = tk.Frame(root, bg=BG_MAIN)
        self.container.pack(fill="both", expand=True)

        # Settings
        self.start_lives = DEFAULT_LIVES
        self.question_time = DEFAULT_TIME

        # Meter animation state
        self.meter_value = 0.0
        self.meter_target = 0.0
        self.meter_settle = 0.0
        self.meter_anim_job = None
        self.current_rank = "—"

        self.resetRun()
        self.showMainMenu()

    # ---------- STATE ----------
    def resetRun(self):
        self.score = 0
        self.combo = 0
        self.max_combo = 0
        self.best_rank = "—"
        self.lives = self.start_lives

        self.category_id = None
        self.correct_answer = ""

        self.time_left = self.question_time
        self.timer_job = None

        self.question_queue = []

        self.meter_value = 0.0
        self.meter_target = 0.0
        self.meter_settle = 0.0
        self.current_rank = "—"

    # ---------- UTIL ----------
    def clearScreen(self):
        if self.timer_job:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None
        if self.meter_anim_job:
            self.root.after_cancel(self.meter_anim_job)
            self.meter_anim_job = None
        for w in self.container.winfo_children():
            w.destroy()

    def menuButton(self, text, command):
        return tk.Button(
            self.container,
            text=text,
            font=("Impact", 14),
            width=26,
            bg="#333333",
            fg="white",
            activebackground="#555555",
            command=command
        )

    # ================= MENUS =================
    def showMainMenu(self):
        self.clearScreen()

        tk.Label(self.container, text="TRIVIA GAME",
                 font=("Impact Black", 30), fg="white", bg=BG_MAIN).pack(pady=30)

        self.menuButton("Start Game", self.showCategoryMenu).pack(pady=6)
        self.menuButton("How to Play", self.showHowtoPlay).pack(pady=6)
        self.menuButton("Settings", self.showSettings).pack(pady=6)
        self.menuButton("Credits", self.showCredit).pack(pady=6)
        self.menuButton("Quit", self.root.destroy).pack(pady=20)

    def showCategoryMenu(self):
        self.clearScreen()

        tk.Label(self.container, text="Select Category",
                 font=("Impact Black", 24), fg="white", bg=BG_MAIN).pack(pady=20)

        for name, cid in CATEGORIES.items():
            self.menuButton(name, lambda c=cid: self.startGame(c)).pack(pady=5)

        self.menuButton("← Back", self.showMainMenu).pack(pady=20)

    def showHowtoPlay(self):
        self.clearScreen()

        tk.Label(self.container, text="HOW TO PLAY",
                 font=("Impact Black", 24), fg="white", bg=BG_MAIN).pack(pady=20)

        rules = [
            "Answer before time runs out",
            "Correct answers build combo",
            "Higher combo = harder questions",
            "Style meter shows performance",
            "Lose a life on mistakes or timeout",
            "Game ends at 0 lives"
        ]

        for r in rules:
            tk.Label(self.container, text=f"• {r}",
                     font=("Impact", 13), fg="#dddddd",
                     bg=BG_MAIN).pack(anchor="w", padx=40, pady=3)

        self.menuButton("← Back", self.showMainMenu).pack(pady=30)

    def showSettings(self):
        self.clearScreen()

        tk.Label(self.container, text="SETTINGS",
                 font=("Impact Black", 24), fg="white", bg=BG_MAIN).pack(pady=20)

        tk.Label(self.container, text="Starting Lives",
                 fg="#bbbbbb", bg=BG_MAIN).pack()
        lives = tk.Scale(self.container, from_=2, to=5, orient="horizontal",
                         bg=BG_MAIN, fg="white", highlightthickness=0)
        lives.set(self.start_lives)
        lives.pack()

        tk.Label(self.container, text="Question Time (seconds)",
                 fg="#bbbbbb", bg=BG_MAIN).pack(pady=(10, 0))
        time = tk.Scale(self.container, from_=8, to=15, orient="horizontal",
                        bg=BG_MAIN, fg="white", highlightthickness=0)
        time.set(int(self.question_time))
        time.pack()

        def apply():
            self.start_lives = lives.get()
            self.question_time = float(time.get())
            self.showMainMenu()

        self.menuButton("Apply", apply).pack(pady=10)
        self.menuButton("← Back", self.showMainMenu).pack()

    def showCredit(self):
        self.clearScreen()

        tk.Label(self.container, text="CREDITS",
                 font=("Impact Black", 24), fg="white", bg=BG_MAIN).pack(pady=20)

        for c in ["Questions: Open Trivia DB", "Design & Code:", "Rave Andrew D. Millete"]:
            tk.Label(self.container, text=c,
                     font=("Impact", 14), fg="#dddddd",
                     bg=BG_MAIN).pack(pady=5)

        self.menuButton("← Back", self.showMainMenu).pack(pady=30)

    # ================= GAMEPLAY =================
    def startGame(self, category_id):
        self.resetRun()
        self.category_id = category_id
        self.showGameUI()
        self.loadQuestions()

    def showGameUI(self):
        self.clearScreen()

        top = tk.Frame(self.container, bg=BG_TOP)
        top.pack(fill="x")

        tk.Button(top, text="← Menu", bg="#222222", fg="white",
                  command=self.showMainMenu).pack(side="left", padx=10)

        self.lives_label = tk.Label(top, text=f"Lives: {self.lives}",
                                    fg="#ff5555", bg=BG_TOP)
        self.lives_label.pack(side="left", padx=10)

        self.score_label = tk.Label(top, text="Score: 0",
                                    fg="white", bg=BG_TOP)
        self.score_label.pack(side="right", padx=10)

        self.rank_label = tk.Label(self.container, text="—",
                                   font=("Impact Black", 22),
                                   fg="#666666", bg=BG_MAIN)
        self.rank_label.pack(pady=(12, 4))

        self.rank_meter = tk.Canvas(self.container, width=METER_WIDTH,
                                     height=METER_HEIGHT,
                                     bg="#333333", highlightthickness=0)
        self.rank_meter.pack()
        self.rank_fill = self.rank_meter.create_rectangle(
            0, 0, 0, METER_HEIGHT, fill="#666666")

        self.timer_bar = tk.Canvas(self.container, width=METER_WIDTH,
                                    height=8, bg="#222222",
                                    highlightthickness=0)
        self.timer_bar.pack(pady=(6, 0))
        self.timer_fill = self.timer_bar.create_rectangle(
            0, 0, METER_WIDTH, 8, fill="#4caf50")

        self.question_label = tk.Label(self.container, text="",
                                       wraplength=540,
                                       font=("Impact", 16),
                                       fg="white", bg=BG_MAIN)
        self.question_label.pack(pady=22)

        self.buttons = []
        for i in range(4):
            b = tk.Button(self.container, text="",
                          font=("Impact", 13), width=42, height=2,
                          bg=BTN_BG, fg="white",
                          command=lambda i=i: self.verifyAnswer(i))
            b.pack(pady=6)
            self.buttons.append(b)

        self.feedback = tk.Label(self.container, text="",
                                 font=("Impact", 14), bg=BG_MAIN)
        self.feedback.pack(pady=10)

    # ---------- Difficulty ----------
    def getDiff(self):
        if self.combo >= 8:
            return "hard"
        elif self.combo >= 3:
            return "medium"
        return "easy"

    # ---------- Questions ----------
    def getQuestions(self, amount=10):
        url = (f"{BASE_URL}?amount={amount}&type=multiple"
               f"&category={self.category_id}"
               f"&difficulty={self.getDiff()}")
        with urllib.request.urlopen(url) as r:
            self.question_queue.extend(json.loads(r.read())["results"])

    def loadQuestions(self):
        if self.lives <= 0:
            self.showSummary()
            return

        self.time_left = self.question_time
        self.updTimer()

        if len(self.question_queue) < 3:
            self.getQuestions()

        q = self.question_queue.pop(0)
        self.correct_answer = html.unescape(q["correct_answer"])

        answers = [html.unescape(a) for a in q["incorrect_answers"]] + [self.correct_answer]
        random.shuffle(answers)

        self.question_label.config(text=html.unescape(q["question"]))
        for b, a in zip(self.buttons, answers):
            b.config(text=a, state="normal")

        self.tickTimer()

    # ---------- Timer ----------
    def tickTimer(self):
        self.time_left -= TIMER_TICK
        self.updTimer()

        if self.time_left <= 0:
            self.deductLife("⏱ Time Up!")
        else:
            self.timer_job = self.root.after(
                int(TIMER_TICK * 1000), self.tickTimer)

    def updTimer(self):
        ratio = max(self.time_left / self.question_time, 0)
        self.timer_bar.coords(self.timer_fill, 0, 0,
                              int(METER_WIDTH * ratio), 8)

    # ---------- Answers ----------
    def verifyAnswer(self, index):
        if self.timer_job:
            self.root.after_cancel(self.timer_job)

        for b in self.buttons:
            b.config(state="disabled")

        if self.buttons[index].cget("text") == self.correct_answer:
            self.combo += 1
            self.max_combo = max(self.max_combo, self.combo)
            mult, rank, color = self.getRank()
            self.score += mult
            self.best_rank = rank
            self.feedback.config(text=f"+{mult} ✔ Correct!", fg=color)
        else:
            self.deductLife(f"✖ {self.correct_answer}")
            return

        self.score_label.config(text=f"Score: {self.score}")
        self.rankmeterUpdate()
        self.root.after(1400, self.loadQuestions)

    # ---------- Lives ----------
    def deductLife(self, message):
        self.lives -= 1
        self.lives_label.config(text=f"Lives: {self.lives}")
        self.combo = max(self.combo - 2, 0)
        self.feedback.config(text=message, fg="#f44336")
        self.rankmeterUpdate()
        self.root.after(1400, self.loadQuestions)

    # ---------- Rank ----------
    def getRank(self):
        c = self.combo
        if c >= 8:
            return 4, "Genius!", "#ffd700"
        elif c >= 5:
            return 3, "Knowledgeable!", "#9c27b0"
        elif c >= 3:
            return 2, "You're Good!", "#2196f3"
        elif c >= 1:
            return 1, "Wow", "#aaaaaa"
        return 1, "—", "#666666"

    # ---------- Meter ----------
    def rankmeterUpdate(self):
        _, rank, color = self.getRank()
        logical = min(self.combo / 8, 1.0)

        self.rank_label.config(text=rank, fg=color)
        self.rank_meter.itemconfig(self.rank_fill, fill=color)

        if logical > self.meter_settle:
            self.meter_target = min(logical * 1.06, 1.0)
        else:
            self.meter_target = logical

        self.meter_settle = logical

        if self.meter_anim_job:
            self.root.after_cancel(self.meter_anim_job)
        self.meterAnimate()

    def meterAnimate(self):
        self.meter_value += (self.meter_target - self.meter_value) * 0.22
        if abs(self.meter_value - self.meter_target) < 0.004:
            self.meter_target = self.meter_settle

        self.rank_meter.coords(self.rank_fill, 0, 0,
                               int(METER_WIDTH * self.meter_value), METER_HEIGHT)

        if abs(self.meter_value - self.meter_settle) > 0.002:
            self.meter_anim_job = self.root.after(16, self.meterAnimate)
        else:
            self.meter_value = self.meter_settle

    # ---------- Summary ----------
    def showSummary(self):
        self.clearScreen()
        grade = self.calcGrade()

        tk.Label(self.container, text="RUN COMPLETE",
                 font=("Impact Black", 28),
                 fg="white", bg=BG_MAIN).pack(pady=30)

        for t in [
            f"Final Score: {self.score}",
            f"Max Combo: x{self.max_combo}",
            f"Highest Rank: {self.best_rank}",
            f"Final Grade: {grade}"
        ]:
            tk.Label(self.container, text=t,
                     font=("Impact", 16),
                     fg="#dddddd", bg=BG_MAIN).pack(pady=6)

        self.menuButton("Back to Menu", self.showMainMenu).pack(pady=30)

    def calcGrade(self):
        if self.score >= 40 or self.max_combo >= 8:
            return "A"
        elif self.score >= 25 or self.max_combo >= 5:
            return "B"
        elif self.score >= 10:
            return "C"
        return "D"


# ================= RUN =================
if __name__ == "__main__":
    root = tk.Tk()
    TriviaGame(root)
    root.mainloop()
