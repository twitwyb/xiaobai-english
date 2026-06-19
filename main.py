"""小白英语学习软件 - 主入口"""

import random
import re
import tkinter as tk
from datetime import datetime
from tkinter import messagebox

import ttkbootstrap as ttk
from ttkbootstrap.widgets.scrolled import ScrolledFrame

from config import (
    APP_TITLE, COLOR_DIVIDER, COLOR_SIDEBAR_ACTIVE, CONTENT_PADDING, FONT_BOLD,
    FONT_HEADER, FONT_NORMAL, FONT_WORD, LEVEL_CET4, LEVEL_CET6, MAX_MASTERY,
    MIN_HEIGHT, MIN_WIDTH, NEW_WORDS_PER_SESSION, QUIZ_OPTIONS_COUNT,
    QUIZ_POOL_SIZE, REVIEW_WORDS_PER_SESSION, SIDEBAR_PADDING, SIDEBAR_WIDTH,
    THEME, WINDOW_HEIGHT, WINDOW_WIDTH, ensure_data_dir,
)
from database import db_manager as db
from ui.widgets import Card, ProgressBar, StatCard, TimerLabel, WordCard
from utils.helpers import calculate_progress, format_duration, get_mastery_label, load_json
from utils.tts import speak_word


class EnglishLearningApp(ttk.Window):
    def __init__(self):
        super().__init__(themename=THEME)
        self.title(APP_TITLE)
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(MIN_WIDTH, MIN_HEIGHT)

        self.level_var = tk.StringVar(value=LEVEL_CET4)
        self.current_page = None
        self.current_word = None
        self.word_queue = []
        self.quiz_answer = None
        self.selected_listening = None
        self.selected_reading = None
        self.selected_writing = None
        self._active_timer = None  # 追踪当前页面的计时器，防止内存泄漏

        ensure_data_dir()  # 确保数据目录存在（打包环境首次运行时复制种子数据）

        self.listening_materials = load_json("listening/listening_materials.json")
        self.reading_passages = load_json("reading/reading_passages.json")
        self.writing_prompts = load_json("writing/writing_prompts.json")
        self.mock_exams = load_json("exam/mock_exam.json")

        # 数据加载校验
        for name, data in [
            ("听力材料", self.listening_materials),
            ("阅读材料", self.reading_passages),
            ("写作题库", self.writing_prompts),
            ("模拟考试", self.mock_exams),
        ]:
            if not data:
                print(f"[警告] {name}数据为空，请检查 data/ 目录下的文件。")

        # 学习时间追踪
        self._session_start_time = None
        self._is_study_timer_running = False

        self._seed_data()
        self._build_layout()
        self._bind_shortcuts()
        self._start_study_timer()
        self.show_dashboard()

    def _seed_data(self):
        db.ensure_initialized()
        db.seed_vocab(load_json("vocab_seed.json"))

    def _bind_shortcuts(self):
        """绑定键盘快捷键"""
        self.bind("<Control-1>", lambda e: self.show_dashboard())
        self.bind("<Control-2>", lambda e: self.show_vocab())
        self.bind("<Control-3>", lambda e: self.show_listening())
        self.bind("<Control-4>", lambda e: self.show_reading())
        self.bind("<Control-5>", lambda e: self.show_writing())
        self.bind("<Control-6>", lambda e: self.show_exam())
        self.bind("<Control-7>", lambda e: self.show_wordbook())
        self.bind("<Control-8>", lambda e: self.show_stats())
        self.bind("<F5>", lambda e: self._refresh_current_page())

    def _build_layout(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        sidebar = ttk.Frame(self, padding=SIDEBAR_PADDING, bootstyle="dark")
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.grid_propagate(False)
        sidebar.configure(width=SIDEBAR_WIDTH)

        ttk.Label(
            sidebar, text="📚 四六级学习", font=(FONT_HEADER[0], 18, "bold"),
            bootstyle="inverse-dark",
        ).pack(anchor="w", pady=(4, 2))
        ttk.Label(
            sidebar, text="每天一点，稳稳过线",
            font=FONT_NORMAL, bootstyle="inverse-secondary",
        ).pack(anchor="w", pady=(0, 18))

        nav_items = [
            ("🏠 学习首页", self.show_dashboard),
            ("📖 背单词",   self.show_vocab),
            ("🎧 听力训练", self.show_listening),
            ("📝 阅读训练", self.show_reading),
            ("✍️ 写作训练", self.show_writing),
            ("📋 模拟考试", self.show_exam),
            ("🔖 生词本",   self.show_wordbook),
            ("📊 学习统计", self.show_stats),
        ]
        self._nav_buttons = []
        for idx, (label, command) in enumerate(nav_items):
            btn = ttk.Button(
                sidebar, text=label, command=command,
                bootstyle="light-outline", width=18,
            )
            btn.pack(fill="x", pady=3)
            self._nav_buttons.append(btn)

        ttk.Separator(sidebar).pack(fill="x", pady=16)
        ttk.Label(
            sidebar, text="备考级别", font=FONT_NORMAL, bootstyle="inverse-dark"
        ).pack(anchor="w")
        for text, value in [("四级 CET4", LEVEL_CET4), ("六级 CET6", LEVEL_CET6)]:
            ttk.Radiobutton(
                sidebar, text=text, variable=self.level_var, value=value,
                bootstyle="light-toolbutton", command=self._refresh_current_page,
            ).pack(fill="x", pady=(8, 4) if value == LEVEL_CET4 else (0, 0))

        self.content = ttk.Frame(self, padding=CONTENT_PADDING)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.columnconfigure(0, weight=1)
        self.content.rowconfigure(1, weight=1)

    def _highlight_nav(self, index):
        """高亮当前页面的导航按钮"""
        for i, btn in enumerate(self._nav_buttons):
            if i == index:
                btn.configure(bootstyle="light")
            else:
                btn.configure(bootstyle="light-outline")

    def _refresh_current_page(self):
        if self.current_page:
            self.current_page()

    def _clear_content(self):
        # 清理当前页面的计时器，防止内存泄漏
        if self._active_timer:
            self._active_timer.stop()
            self._active_timer = None
        for child in self.content.winfo_children():
            child.destroy()

    def _page_header(self, title, subtitle):
        header = ttk.Frame(self.content)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text=title, font=FONT_HEADER).grid(row=0, column=0, sticky="w")
        ttk.Label(header, text=subtitle, bootstyle="secondary").grid(row=1, column=0, sticky="w")
        ttk.Label(
            header, text=f"当前：{self.level_var.get()}",
            font=(FONT_HEADER[0], 12, "bold"), bootstyle="primary",
        ).grid(row=0, column=1, rowspan=2, sticky="e")
        # 标题底部分隔线
        ttk.Separator(self.content, bootstyle="secondary").grid(
            row=0, column=0, sticky="s", pady=(0, 0)
        )

    def _make_scroller(self):
        scroller = ScrolledFrame(self.content, autohide=True)
        scroller.grid(row=1, column=0, sticky="nsew")
        return scroller

    def _filter_by_level(self, items):
        level = self.level_var.get()
        filtered = [item for item in items if item.get("level", level) == level]
        return filtered or items

    # ── 首页 ──
    def show_dashboard(self):
        self.current_page = self.show_dashboard
        self._highlight_nav(0)
        self._clear_content()
        self._page_header("学习首页", "把单词、听力、阅读、写作拆成小任务，每天完成一点。")
        body = self._make_scroller()
        level = self.level_var.get()
        stats = db.get_vocab_stats(level)
        today = db.get_today_stats()
        progress = calculate_progress(stats["learned"], stats["total"])

        cards = ttk.Frame(body)
        cards.pack(fill="x", pady=(0, 14))
        for idx, (title, value, hint, color) in enumerate([
            ("词库总量", stats["total"], "基础高频词", "primary"),
            ("已学习", stats["learned"], f"进度 {progress}%", "success"),
            ("待复习", stats["review_due"], "今天处理", "warning"),
            ("今日任务", today["vocab_new"] + today["vocab_review"], "已完成词次", "info"),
        ]):
            cards.columnconfigure(idx, weight=1)
            StatCard(cards, title, value, hint, color=color).grid(
                row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 8, 0)
            )

        progress_card = Card(body, "词汇进度")
        progress_card.pack(fill="x", pady=(0, 14))
        bar = ProgressBar(progress_card, f"{level} 已学单词")
        bar.pack(fill="x")
        bar.set_value(progress)

        plan = Card(body, "今日建议")
        plan.pack(fill="x", pady=(0, 14))
        for tip_title, text in [
            ("单词", "新学 10 个，复习到期词。看到例句时跟读一遍。"),
            ("听力", "听一段短对话，先答题，第二遍再看原文。"),
            ("阅读", "做一篇短文，先抓主旨，再回看细节。"),
            ("写作", "照模板写一段，先保证结构完整。"),
        ]:
            row = ttk.Frame(plan)
            row.pack(fill="x", pady=5)
            ttk.Label(row, text=tip_title, width=10, font=FONT_BOLD).pack(side="left")
            ttk.Label(row, text=text, wraplength=760, bootstyle="secondary").pack(side="left")

        actions = ttk.Frame(body)
        actions.pack(fill="x", pady=(4, 20))
        for text, style, cmd in [
            ("开始背单词", "primary", self.show_vocab),
            ("做一篇阅读", "success", self.show_reading),
            ("查看统计", "info", self.show_stats),
            ("今日打卡", "secondary", self._check_in_today),
        ]:
            ttk.Button(actions, text=text, bootstyle=style, command=cmd).pack(side="left", padx=(0, 8))

    def _start_study_timer(self):
        """开始学习计时"""
        if not self._is_study_timer_running:
            self._session_start_time = datetime.now()
            self._is_study_timer_running = True

    def _get_study_minutes(self):
        """获取本次学习时长（分钟）"""
        if self._session_start_time:
            delta = datetime.now() - self._session_start_time
            return max(1, int(delta.total_seconds() / 60))
        return 1

    def _check_in_today(self):
        minutes = self._get_study_minutes()
        db.check_in(minutes)
        db.update_daily_stats("minutes", minutes)
        messagebox.showinfo("打卡成功", f"已记录今天学习 {minutes} 分钟。")
        self._session_start_time = datetime.now()  # 重置计时
        self.show_dashboard()

    # ── 背单词 ──
    def show_vocab(self):
        self.current_page = self.show_vocab
        self._highlight_nav(1)
        self._clear_content()
        self._page_header("背单词", "复习、学新词、词义测验和自定义加词都在这里。")
        body = self._make_scroller()

        toolbar = ttk.Frame(body)
        toolbar.pack(fill="x", pady=(0, 10))
        self.vocab_mode = tk.StringVar(value="review")
        for text, value in [("优先复习", "review"), ("学习新词", "new"), ("词义测验", "quiz")]:
            ttk.Radiobutton(
                toolbar, text=text, variable=self.vocab_mode, value=value,
                bootstyle="primary-toolbutton", command=self._load_word_queue,
            ).pack(side="left", padx=(0, 8))
        ttk.Button(toolbar, text="重新抽取", bootstyle="secondary-outline", command=self._load_word_queue).pack(side="left", padx=(4, 0))

        tools = ttk.Frame(body)
        tools.pack(fill="x", pady=(0, 12))
        search_card = ttk.Labelframe(tools, text="查词", padding=10)
        search_card.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_card, textvariable=self.search_var)
        search_entry.pack(side="left", fill="x", expand=True)
        search_entry.bind("<Return>", lambda e: self._search_vocab())
        ttk.Button(search_card, text="搜索", bootstyle="info-outline", command=self._search_vocab).pack(side="left", padx=(8, 0))
        ttk.Button(search_card, text="清空", bootstyle="secondary-outline", command=self._clear_search).pack(side="left", padx=(8, 0))

        add_card = ttk.Labelframe(tools, text="自定义加词", padding=10)
        add_card.pack(side="left", fill="both", expand=True)
        self.add_word_var = tk.StringVar()
        self.add_meaning_var = tk.StringVar()
        ttk.Entry(add_card, textvariable=self.add_word_var, width=16).pack(side="left")
        ttk.Entry(add_card, textvariable=self.add_meaning_var).pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(add_card, text="加入词库", bootstyle="success-outline", command=self._add_custom_word).pack(side="left")

        self.search_results = ttk.Frame(body)
        self.search_results.pack(fill="x", pady=(0, 10))
        self.word_status = ttk.Label(body, text="", bootstyle="secondary")
        self.word_status.pack(anchor="w", pady=(0, 8))
        self.study_area = ttk.Frame(body)
        self.study_area.pack(fill="x")
        self._load_word_queue()

    def _load_word_queue(self):
        level = self.level_var.get()
        mode = self.vocab_mode.get()
        if mode == "new":
            self.word_queue = db.get_new_words(level, NEW_WORDS_PER_SESSION)
        elif mode == "quiz":
            self.word_queue = db.get_random_words(level, NEW_WORDS_PER_SESSION)
        else:
            self.word_queue = db.get_words_for_review(level, REVIEW_WORDS_PER_SESSION)
            if not self.word_queue:
                self.word_queue = db.get_new_words(level, NEW_WORDS_PER_SESSION)
        self._show_next_word()

    def _clear_study_area(self):
        for child in self.study_area.winfo_children():
            child.destroy()

    def _show_next_word(self):
        self._clear_study_area()
        if not self.word_queue:
            self.current_word = None
            Card(self.study_area, "完成").pack(fill="x")
            ttk.Label(
                self.study_area,
                text="这一组已经完成。可以重新抽取，或切换到听力/阅读继续练习。",
                bootstyle="secondary",
            ).pack(anchor="w", pady=12)
            self.word_status.configure(text="暂无待学单词")
            return

        self.current_word = self.word_queue.pop(0)
        mastery = get_mastery_label(self.current_word.get("mastery_level", 0))
        count = self.current_word.get("review_count", 0)
        self.word_status.configure(text=f"剩余 {len(self.word_queue) + 1} 个 | 掌握度：{mastery} | 已复习 {count} 次")
        if self.vocab_mode.get() == "quiz":
            self._render_vocab_quiz()
        else:
            self._render_vocab_card()

    def _render_vocab_card(self):
        word_card = WordCard(self.study_area, on_speak=speak_word, on_add_book=self._add_word_to_book)
        word_card.pack(fill="x", pady=(0, 12))
        word_card.set_word(self.current_word)
        actions = ttk.Frame(self.study_area)
        actions.pack(fill="x")
        ttk.Button(actions, text="认识", bootstyle="success", command=lambda: self._mark_word(True)).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="不熟", bootstyle="danger-outline", command=lambda: self._mark_word(False)).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="跳过", bootstyle="secondary-outline", command=self._show_next_word).pack(side="left")

    def _render_vocab_quiz(self):
        card = Card(self.study_area, "选择正确释义")
        card.pack(fill="x", pady=(0, 12))
        ttk.Label(card, text=self.current_word["word"], font=FONT_WORD, bootstyle="primary").pack(anchor="w")
        if self.current_word.get("phonetic"):
            ttk.Label(card, text=self.current_word["phonetic"], bootstyle="secondary").pack(anchor="w")
        ttk.Button(card, text="发音", bootstyle="info-outline", command=lambda: speak_word(self.current_word["word"])).pack(anchor="w", pady=(8, 10))

        pool = [item for item in db.get_random_words(self.level_var.get(), QUIZ_POOL_SIZE) if item["id"] != self.current_word["id"]]
        options = [self.current_word["meaning"]] + [item["meaning"] for item in pool[:QUIZ_OPTIONS_COUNT - 1]]
        while len(options) < QUIZ_OPTIONS_COUNT:
            options.append("以上都不是")
        random.shuffle(options)
        self.quiz_answer = options.index(self.current_word["meaning"])
        answered = tk.BooleanVar(value=False)
        result = ttk.Label(card, text="", bootstyle="secondary")
        btn_refs = []

        def choose(index):
            if answered.get():
                return
            answered.set(True)
            correct = index == self.quiz_answer
            # 视觉反馈：正确选项变绿，错误选项变红
            for i, btn in enumerate(btn_refs):
                if i == self.quiz_answer:
                    btn.configure(bootstyle="success")
                elif i == index and not correct:
                    btn.configure(bootstyle="danger")
                else:
                    btn.configure(state="disabled")
            db.update_vocab_review(self.current_word["id"], correct)
            db.update_daily_stats("vocab_review" if self.current_word.get("review_count") else "vocab_new", 1)
            db.update_daily_stats("words", 1)
            result.configure(
                text="答对了，继续。" if correct else f"答错了，正确释义：{self.current_word['meaning']}",
                bootstyle="success" if correct else "danger",
            )
            self.after(1200, self._show_next_word)

        for idx, option in enumerate(options):
            btn = ttk.Button(
                card, text=f"{chr(65 + idx)}. {option}", bootstyle="outline",
                command=lambda i=idx: choose(i),
            )
            btn.pack(fill="x", pady=4)
            btn_refs.append(btn)
        result.pack(anchor="w", pady=(8, 0))

    def _mark_word(self, is_correct):
        if not self.current_word or "id" not in self.current_word:
            return
        db.update_vocab_review(self.current_word["id"], is_correct)
        db.update_daily_stats("vocab_review" if self.current_word.get("review_count") else "vocab_new", 1)
        db.update_daily_stats("words", 1)
        self._show_next_word()

    def _add_word_to_book(self, word_data):
        db.add_to_wordbook(word_data.get("word", ""), word_data.get("meaning", ""), word_data.get("example", ""))
        messagebox.showinfo("已加入", f"{word_data.get('word', '')} 已加入生词本。")

    def _search_vocab(self):
        for child in self.search_results.winfo_children():
            child.destroy()
        keyword = self.search_var.get().strip()
        if not keyword:
            ttk.Label(self.search_results, text="请输入要查的英文或中文释义。", bootstyle="warning").pack(anchor="w")
            return
        rows = db.search_vocab(self.level_var.get(), keyword)
        if not rows:
            ttk.Label(self.search_results, text="没有找到匹配词。可以用右侧自定义加词。", bootstyle="secondary").pack(anchor="w")
            return
        box = ttk.Labelframe(self.search_results, text="搜索结果", padding=10)
        box.pack(fill="x")
        for item in rows[:8]:
            row = ttk.Frame(box)
            row.pack(fill="x", pady=3)
            ttk.Label(row, text=item["word"], width=16, font=(FONT_NORMAL[0], 10, "bold")).pack(side="left")
            ttk.Label(row, text=item["meaning"], bootstyle="secondary").pack(side="left", fill="x", expand=True)
            ttk.Button(row, text="发音", bootstyle="info-outline", command=lambda w=item["word"]: speak_word(w)).pack(side="right", padx=(8, 0))
            ttk.Button(row, text="生词本", bootstyle="warning-outline", command=lambda data=item: self._add_word_to_book(data)).pack(side="right")

    def _clear_search(self):
        self.search_var.set("")
        for child in self.search_results.winfo_children():
            child.destroy()

    def _add_custom_word(self):
        word = self.add_word_var.get().strip()
        meaning = self.add_meaning_var.get().strip()
        if not word or not meaning:
            messagebox.showwarning("信息不完整", "请填写英文单词和中文释义。")
            return
        db.add_vocab_record(word, self.level_var.get(), meaning)
        self.add_word_var.set("")
        self.add_meaning_var.set("")
        messagebox.showinfo("已加入", f"{word} 已加入 {self.level_var.get()} 词库。")
        self._load_word_queue()

    # ── 听力训练 ──
    def show_listening(self):
        self.current_page = self.show_listening
        self._highlight_nav(2)
        self._clear_content()
        self._page_header("听力训练", "先听 TTS 朗读，再答题。需要时可以展开文本做复盘。")
        body = self._make_scroller()
        materials = self._filter_by_level(self.listening_materials)
        if not materials:
            ttk.Label(body, text="当前级别暂无听力材料。").pack(anchor="w")
            return
        self.selected_listening = random.choice(materials)

        top = Card(body, self.selected_listening["title"])
        top.pack(fill="x", pady=(0, 12))
        ttk.Button(top, text="播放朗读", bootstyle="primary", command=lambda: speak_word(self.selected_listening["script"])).pack(side="left", padx=(0, 8))
        ttk.Button(top, text="换一题", bootstyle="secondary-outline", command=self.show_listening).pack(side="left")

        script_box = ttk.Labelframe(body, text="听力原文复盘", padding=12)
        script_box.pack(fill="x", pady=(0, 12))
        script_visible = tk.BooleanVar(value=False)
        script_label = ttk.Label(script_box, text="先听两遍再展开原文。", wraplength=760, bootstyle="secondary")
        script_label.pack(anchor="w")

        def toggle_script():
            script_label.configure(
                text=self.selected_listening["script"] if script_visible.get() else "先听两遍再展开原文。",
                bootstyle="dark" if script_visible.get() else "secondary",
            )

        ttk.Checkbutton(
            script_box, text="显示原文", variable=script_visible,
            command=toggle_script, bootstyle="round-toggle",
        ).pack(anchor="w", pady=(8, 0))

        self._render_question(
            body, self.selected_listening["question"],
            self.selected_listening["options"], self.selected_listening["answer"],
            self._finish_listening,
        )

    def _finish_listening(self, correct):
        score = 100 if correct else 0
        db.save_listen_record(self.selected_listening["id"], score, 3)
        db.update_daily_stats("listen", 3)

    # ── 阅读训练 ──
    def show_reading(self):
        self.current_page = self.show_reading
        self._highlight_nav(3)
        self._clear_content()
        self._page_header("阅读训练", "短文先求看懂主旨，再逐步提高速度和细节准确率。")
        body = self._make_scroller()
        passages = self._filter_by_level(self.reading_passages)
        if not passages:
            ttk.Label(body, text="当前级别暂无阅读材料。").pack(anchor="w")
            return
        self.selected_reading = random.choice(passages)

        passage_card = Card(body, self.selected_reading["title"])
        passage_card.pack(fill="x", pady=(0, 12))
        ttk.Label(
            passage_card, text=self.selected_reading["passage"],
            wraplength=820, justify="left", font=(FONT_NORMAL[0], 11),
        ).pack(anchor="w")
        ttk.Button(passage_card, text="换一篇", bootstyle="secondary-outline", command=self.show_reading).pack(anchor="w", pady=(12, 0))

        self.reading_timer = TimerLabel(body, bootstyle="primary")
        self.reading_timer.pack(anchor="w", pady=(0, 8))
        self.reading_timer.start()
        self._active_timer = self.reading_timer
        self._render_question(
            body, self.selected_reading["question"],
            self.selected_reading["options"], self.selected_reading["answer"],
            self._finish_reading,
        )

    def _finish_reading(self, correct):
        seconds = self.reading_timer.stop()
        score = 100 if correct else 0
        db.save_reading_record(self.selected_reading["id"], score, seconds)
        db.update_daily_stats("reading", 1)

    # ── 写作训练 ──
    def show_writing(self):
        self.current_page = self.show_writing
        self._highlight_nav(4)
        self._clear_content()
        self._page_header("写作训练", "先按模板写完整，再慢慢替换成更准确、更自然的表达。")
        body = self._make_scroller()
        prompts = self._filter_by_level(self.writing_prompts)
        if not prompts:
            ttk.Label(body, text="当前级别暂无写作题。").pack(anchor="w")
            return
        self.selected_writing = random.choice(prompts)

        prompt_card = Card(body, self.selected_writing["title"])
        prompt_card.pack(fill="x", pady=(0, 12))
        ttk.Label(
            prompt_card, text=self.selected_writing["prompt"],
            wraplength=820, justify="left", font=(FONT_NORMAL[0], 11),
        ).pack(anchor="w", pady=(0, 10))
        for tip in self.selected_writing.get("tips", []):
            ttk.Label(prompt_card, text=tip, bootstyle="secondary", wraplength=820).pack(anchor="w")
        ttk.Button(prompt_card, text="换一题", bootstyle="secondary-outline", command=self.show_writing).pack(anchor="w", pady=(12, 0))

        editor_frame = ttk.Labelframe(body, text="我的作文", padding=12)
        editor_frame.pack(fill="both", expand=True)
        self.writing_text = tk.Text(editor_frame, height=12, wrap="word", font=(FONT_NORMAL[0], 11), undo=True)
        self.writing_text.pack(fill="both", expand=True)
        status = ttk.Frame(editor_frame)
        status.pack(fill="x", pady=(10, 0))
        self.word_count_label = ttk.Label(status, text="词数：0", bootstyle="secondary")
        self.word_count_label.pack(side="left")
        ttk.Button(status, text="统计词数", bootstyle="info-outline", command=self._update_writing_count).pack(side="left", padx=(8, 0))
        ttk.Button(status, text="保存练习", bootstyle="success", command=self._save_writing).pack(side="right")

    def _update_writing_count(self):
        text = self.writing_text.get("1.0", "end").strip()
        # 用正则匹配英文单词，更准确地统计词数
        words = re.findall(r"[a-zA-Z]+(?:'[a-zA-Z]+)*", text)
        self.word_count_label.configure(text=f"词数：{len(words)}")
        return len(words)

    def _save_writing(self):
        count = self._update_writing_count()
        db.save_writing_record(self.selected_writing["id"], count)
        db.update_daily_stats("writing", 1)
        messagebox.showinfo("已保存", f"写作练习已记录，当前词数 {count}。")

    # ── 模拟考试 ──
    def show_exam(self):
        self.current_page = self.show_exam
        self._highlight_nav(5)
        self._clear_content()
        self._page_header("模拟考试", "轻量版模拟卷，用来检查今天的学习状态。")
        body = self._make_scroller()
        if not self.mock_exams:
            ttk.Label(body, text="暂无模拟考试。").pack(anchor="w")
            return
        exam = self.mock_exams[0]
        self.exam_timer = TimerLabel(body, bootstyle="primary")
        self.exam_timer.pack(anchor="w", pady=(0, 8))
        self.exam_timer.start()
        self._active_timer = self.exam_timer
        ttk.Label(body, text=exam["title"], font=(FONT_HEADER[0], 15, "bold")).pack(anchor="w", pady=(0, 12))

        self.exam_listening_var = tk.IntVar(value=-1)
        self.exam_reading_var = tk.IntVar(value=-1)

        self._render_exam_choice(body, "听力题", exam["listening"], self.exam_listening_var)
        reading_card = Card(body, "阅读题")
        reading_card.pack(fill="x", pady=(0, 12))
        ttk.Label(
            reading_card, text=exam["reading"]["passage"],
            wraplength=820, justify="left", font=(FONT_NORMAL[0], 11),
        ).pack(anchor="w", pady=(0, 8))
        self._render_exam_choice(reading_card, exam["reading"]["question"], exam["reading"], self.exam_reading_var)

        writing = ttk.Labelframe(body, text="写作题", padding=12)
        writing.pack(fill="both", expand=True, pady=(0, 12))
        ttk.Label(writing, text=exam["writing"]["prompt"], wraplength=820).pack(anchor="w")
        self.exam_writing_text = tk.Text(writing, height=6, wrap="word", font=(FONT_NORMAL[0], 11))
        self.exam_writing_text.pack(fill="both", expand=True, pady=(8, 0))
        ttk.Button(body, text="提交模拟卷", bootstyle="success", command=lambda: self._submit_exam(exam)).pack(anchor="w", pady=(0, 20))

    def _render_exam_choice(self, master, title, item, var):
        card = Card(master, title)
        card.pack(fill="x", pady=(0, 12))
        ttk.Label(card, text=item["question"], wraplength=820, font=(FONT_NORMAL[0], 11, "bold")).pack(anchor="w", pady=(0, 8))
        for idx, option in enumerate(item["options"]):
            ttk.Radiobutton(card, text=option, value=idx, variable=var, bootstyle="primary").pack(anchor="w", pady=3)

    def _submit_exam(self, exam):
        seconds = self.exam_timer.stop()
        listening = 35 if self.exam_listening_var.get() == exam["listening"]["answer"] else 0
        reading = 35 if self.exam_reading_var.get() == exam["reading"]["answer"] else 0
        writing_text = self.exam_writing_text.get("1.0", "end").strip()
        writing_words = len(re.findall(r"[a-zA-Z]+(?:'[a-zA-Z]+)*", writing_text))
        writing = min(30, writing_words // 3)
        total = listening + reading + writing
        db.save_exam_record(exam["id"], total, listening, reading, writing, seconds)
        db.update_daily_stats("exam", 1)
        messagebox.showinfo(
            "模拟卷结果",
            f"总分：{total}/100\n听力：{listening}/35\n阅读：{reading}/35\n写作：{writing}/30\n用时：{format_duration(seconds)}",
        )

    # ── 生词本 ──
    def show_wordbook(self):
        self.current_page = self.show_wordbook
        self._highlight_nav(6)
        self._clear_content()
        self._page_header("生词本", "把不熟的词收进来，集中复盘。")
        body = self._make_scroller()
        rows = db.get_wordbook()
        if not rows:
            ttk.Label(body, text='生词本还是空的。背单词时点"加入生词本"即可收录。').pack(anchor="w")
            return
        for item in rows:
            card = Card(body, item["word"])
            card.pack(fill="x", pady=(0, 8))
            ttk.Label(card, text=item["meaning"], font=(FONT_NORMAL[0], 11)).pack(anchor="w")
            if item.get("example"):
                ttk.Label(card, text=f"例句：{item['example']}", bootstyle="secondary", wraplength=820).pack(anchor="w", pady=(4, 0))
            buttons = ttk.Frame(card)
            buttons.pack(anchor="w", pady=(8, 0))
            ttk.Button(buttons, text="发音", bootstyle="info-outline", command=lambda w=item["word"]: speak_word(w)).pack(side="left", padx=(0, 8))
            ttk.Button(buttons, text="移除", bootstyle="danger-outline", command=lambda word_id=item["id"]: self._remove_wordbook_item(word_id)).pack(side="left")

    def _remove_wordbook_item(self, word_id):
        db.remove_from_wordbook(word_id)
        self.show_wordbook()

    # ── 学习统计 ──
    def show_stats(self):
        self.current_page = self.show_stats
        self._highlight_nav(7)
        self._clear_content()
        self._page_header("学习统计", "看见自己的累计，才更容易坚持。")
        body = self._make_scroller()
        today = db.get_today_stats()
        streak = db.get_check_in_streak()
        rows = db.get_weekly_stats()
        cet4 = db.get_vocab_stats(LEVEL_CET4)
        cet6 = db.get_vocab_stats(LEVEL_CET6)

        cards = ttk.Frame(body)
        cards.pack(fill="x", pady=(0, 14))
        for idx, (title, value, hint, color) in enumerate([
            ("今日单词", today["vocab_new"] + today["vocab_review"], "新学+复习", "primary"),
            ("今日听力", today["listen_minutes"], "分钟", "info"),
            ("阅读篇数", today["reading_count"], "今日完成", "success"),
            ("连续打卡", streak, "天", "warning"),
        ]):
            cards.columnconfigure(idx, weight=1)
            StatCard(cards, title, value, hint, color=color).grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 8, 0))

        vocab = Card(body, "词汇掌握")
        vocab.pack(fill="x", pady=(0, 14))
        for label, stat in [(LEVEL_CET4, cet4), (LEVEL_CET6, cet6)]:
            percent = calculate_progress(stat["mastered"], stat["total"])
            row = ttk.Frame(vocab)
            row.pack(fill="x", pady=6)
            ttk.Label(row, text=label, width=8, font=(FONT_NORMAL[0], 10, "bold")).pack(side="left")
            bar = ttk.Progressbar(row, maximum=100, value=percent, bootstyle="success-striped")
            bar.pack(side="left", fill="x", expand=True, padx=(0, 10))
            ttk.Label(row, text=f"{stat['mastered']}/{stat['total']} 掌握").pack(side="left")

        weekly = Card(body, "近 7 天学习量")
        weekly.pack(fill="x", pady=(0, 20))
        if not rows:
            ttk.Label(weekly, text="还没有统计记录。今天开始就会累积。", bootstyle="secondary").pack(anchor="w")
            return
        max_words = max([row["vocab_new"] + row["vocab_review"] for row in rows] + [1])
        for row_data in rows:
            total_words = row_data["vocab_new"] + row_data["vocab_review"]
            row = ttk.Frame(weekly)
            row.pack(fill="x", pady=5)
            ttk.Label(row, text=row_data["date"], width=12).pack(side="left")
            bar = ttk.Progressbar(row, maximum=max_words, value=total_words, bootstyle="info-striped")
            bar.pack(side="left", fill="x", expand=True, padx=(0, 10))
            ttk.Label(row, text=f"{total_words} 词次 / {row_data['total_minutes']} 分钟", width=18).pack(side="left")

    # ── 通用答题组件 ──
    def _render_question(self, master, question, options, answer, on_finish):
        question_card = Card(master, "练习题")
        question_card.pack(fill="x", pady=(0, 12))
        ttk.Label(question_card, text=question, wraplength=820, font=(FONT_NORMAL[0], 12, "bold")).pack(anchor="w", pady=(0, 10))
        selected = tk.IntVar(value=-1)
        submitted = tk.BooleanVar(value=False)
        radio_refs = []
        for idx, option in enumerate(options):
            rb = ttk.Radiobutton(question_card, text=option, value=idx, variable=selected, bootstyle="primary")
            rb.pack(anchor="w", pady=4)
            radio_refs.append(rb)

        result_label = ttk.Label(question_card, text="", bootstyle="secondary")
        result_label.pack(anchor="w", pady=(8, 0))
        submit_btn = ttk.Button(question_card, text="提交答案", bootstyle="success")
        submit_btn.pack(anchor="w", pady=(10, 0))

        def submit():
            if submitted.get():
                return
            if selected.get() == -1:
                result_label.configure(text="先选择一个答案。", bootstyle="warning")
                return
            submitted.set(True)
            submit_btn.configure(state="disabled")
            correct = selected.get() == answer
            # 视觉反馈：正确选项高亮
            for idx, rb in enumerate(radio_refs):
                if idx == answer:
                    rb.configure(bootstyle="success")
                elif idx == selected.get() and not correct:
                    rb.configure(bootstyle="danger")
            result_label.configure(
                text="答对了。继续保持这个节奏。" if correct else f"答错了。正确答案：{options[answer]}",
                bootstyle="success" if correct else "danger",
            )
            on_finish(correct)

        submit_btn.configure(command=submit)


if __name__ == "__main__":
    app = EnglishLearningApp()
    app.mainloop()
