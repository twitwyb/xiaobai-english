"""Reusable Tkinter widgets."""

import tkinter as tk
import ttkbootstrap as ttk

from config import (
    FONT_NORMAL, FONT_TITLE, FONT_WORD,
    COLOR_CARD_BG, COLOR_CARD_BORDER,
    BOOTSTYLE_COLORS,
)


class Card(tk.Frame):
    """带边框的卡片容器。子组件直接 pack/grid 到此框架。"""

    def __init__(self, master, title="", accent_color=None, **kwargs):
        super().__init__(
            master,
            bg=COLOR_CARD_BG,
            highlightthickness=1,
            highlightbackground=accent_color or COLOR_CARD_BORDER,
            highlightcolor=accent_color or COLOR_CARD_BORDER,
            padx=16, pady=16,
            **kwargs,
        )
        if title:
            ttk.Label(
                self, text=title, font=FONT_TITLE, bootstyle="primary"
            ).pack(anchor="w", pady=(0, 10))


class StatCard(tk.Frame):
    """带彩色顶部条纹的统计卡片"""

    def __init__(self, master, title, value, hint="", color="primary", **kwargs):
        accent = BOOTSTYLE_COLORS.get(color, COLOR_CARD_BORDER)
        super().__init__(
            master,
            bg=COLOR_CARD_BG,
            highlightthickness=1,
            highlightbackground=COLOR_CARD_BORDER,
            highlightcolor=COLOR_CARD_BORDER,
            **kwargs,
        )
        # 顶部彩色条纹
        self._stripe = tk.Frame(self, height=4, bg=accent)
        self._stripe.pack(fill="x")

        # 内容区
        inner = ttk.Frame(self, padding=14)
        inner.pack(fill="both", expand=True)

        self.value_label = ttk.Label(
            inner, text=str(value), font=("Segoe UI", 24, "bold"), bootstyle=color
        )
        self.value_label.pack(anchor="w")
        ttk.Label(inner, text=title, font=(FONT_NORMAL[0], 10, "bold")).pack(anchor="w")
        if hint:
            ttk.Label(inner, text=hint, font=FONT_NORMAL, bootstyle="secondary").pack(anchor="w")

    def update_value(self, value):
        self.value_label.configure(text=str(value))


class ProgressBar(ttk.Frame):
    def __init__(self, master, label="", maximum=100, **kwargs):
        super().__init__(master, **kwargs)
        self.maximum = maximum
        if label:
            ttk.Label(self, text=label, font=FONT_NORMAL).pack(anchor="w")
        self.progress = ttk.Progressbar(self, maximum=maximum, bootstyle="success-striped")
        self.progress.pack(fill="x", pady=(4, 0))
        self.percent_label = ttk.Label(self, text="0%", font=FONT_NORMAL, bootstyle="secondary")
        self.percent_label.pack(anchor="e")

    def set_value(self, value):
        value = min(max(value, 0), self.maximum)
        self.progress["value"] = value
        percent = round(value / self.maximum * 100) if self.maximum else 0
        self.percent_label.configure(text=f"{percent}%")


class WordCard(tk.Frame):
    """带蓝色左边框的单词卡片"""

    def __init__(self, master, on_speak=None, on_add_book=None, **kwargs):
        super().__init__(
            master,
            bg=COLOR_CARD_BG,
            highlightthickness=1,
            highlightbackground="#2563EB",
            highlightcolor="#2563EB",
            padx=22, pady=22,
            **kwargs,
        )
        self.word_data = {}
        self.on_speak = on_speak
        self.on_add_book = on_add_book

        header = ttk.Frame(self)
        header.pack(fill="x")
        self.word_label = ttk.Label(header, text="", font=FONT_WORD, bootstyle="primary")
        self.word_label.pack(side="left")
        self.speak_btn = ttk.Button(header, text="发音", bootstyle="info-outline", command=self._speak)
        self.speak_btn.pack(side="left", padx=(14, 0))

        self.phonetic_label = ttk.Label(self, text="", font=FONT_NORMAL, bootstyle="secondary")
        self.phonetic_label.pack(anchor="w", pady=(6, 0))
        self.meaning_label = ttk.Label(
            self, text="", font=(FONT_NORMAL[0], 14), wraplength=620, justify="left"
        )
        self.meaning_label.pack(anchor="w", pady=(14, 6))
        self.example_label = ttk.Label(
            self,
            text="",
            font=FONT_NORMAL,
            wraplength=620,
            justify="left",
            bootstyle="secondary",
        )
        self.example_label.pack(anchor="w", pady=(0, 12))

        btns = ttk.Frame(self)
        btns.pack(anchor="w")
        self.book_btn = ttk.Button(
            btns, text="加入生词本", bootstyle="warning-outline", command=self._add_book
        )
        self.book_btn.pack(side="left")

    def set_word(self, word_data):
        self.word_data = word_data or {}
        self.word_label.configure(text=self.word_data.get("word", ""))
        self.phonetic_label.configure(text=self.word_data.get("phonetic", ""))
        self.meaning_label.configure(text=self.word_data.get("meaning", ""))
        example = self.word_data.get("example", "")
        self.example_label.configure(text=f"例句：{example}" if example else "")

    def _speak(self):
        if self.on_speak and self.word_data:
            self.on_speak(self.word_data.get("word", ""))

    def _add_book(self):
        if self.on_add_book and self.word_data:
            self.on_add_book(self.word_data)


class OptionButton(ttk.Button):
    def __init__(self, master, text, value, command=None, **kwargs):
        super().__init__(
            master,
            text=text,
            bootstyle="outline",
            command=lambda: command(value) if command else None,
            **kwargs,
        )
        self.value = value

    def set_selected(self, selected=True):
        self.configure(bootstyle="success" if selected else "outline")

    def set_correct(self):
        self.configure(bootstyle="success")

    def set_wrong(self):
        self.configure(bootstyle="danger")


class TimerLabel(ttk.Label):
    def __init__(self, master, **kwargs):
        super().__init__(master, text="00:00", font=("Segoe UI", 16, "bold"), **kwargs)
        self._seconds = 0
        self._running = False
        self._timer_id = None

    def start(self):
        if not self._running:
            self._running = True
            self._tick()

    def _tick(self):
        if self._running:
            self._seconds += 1
            minutes = self._seconds // 60
            seconds = self._seconds % 60
            self.configure(text=f"{minutes:02d}:{seconds:02d}")
            self._timer_id = self.after(1000, self._tick)

    def stop(self):
        self._running = False
        if self._timer_id:
            self.after_cancel(self._timer_id)
            self._timer_id = None
        return self._seconds

    def reset(self):
        self.stop()
        self._seconds = 0
        self.configure(text="00:00")

    def get_seconds(self):
        return self._seconds
