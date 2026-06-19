"""阅读练习页面"""

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ui.widgets import Card, OptionButton, ProgressBar, TimerLabel
from core.reading_manager import ReadingSession
from config import LEVEL_CET4, LEVEL_CET6


class ReadingPage(ttk.Frame):
    """阅读练习页面"""

    def __init__(self, master, **kwargs):
        super().__init__(master, padding=20, **kwargs)
        self.session = None
        self.timer = None
        self._create_widgets()

    def _create_widgets(self):
        """创建界面组件"""
        # 标题
        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 15))
        ttk.Label(
            header,
            text="📖 阅读练习",
            font=("Microsoft YaHei UI", 18, "bold"),
        ).pack(side="left")

        # 级别选择
        level_frame = ttk.Frame(header)
        level_frame.pack(side="right")
        self.level_var = ttk.StringVar(value=LEVEL_CET4)
        ttk.Radiobutton(
            level_frame, text="CET4", variable=self.level_var,
            value=LEVEL_CET4, bootstyle="primary"
        ).pack(side="left", padx=(0, 10))
        ttk.Radiobutton(
            level_frame, text="CET6", variable=self.level_var,
            value=LEVEL_CET6, bootstyle="info"
        ).pack(side="left")

        # 主容器
        self.main_container = ttk.Frame(self)
        self.main_container.pack(fill="both", expand=True)

        # 显示开始页面
        self._show_start()

    def _show_start(self):
        """显示开始页面"""
        for widget in self.main_container.winfo_children():
            widget.destroy()

        # 说明卡片
        card = Card(self.main_container, "阅读练习说明")
        card.pack(fill="x", pady=(0, 20))

        ttk.Label(
            card,
            text="• 阅读英文短文，理解文章大意\n"
                 "• 根据文章内容选择正确答案\n"
                 "• 注意文章中的关键词和逻辑\n"
                 "• 练习结束后查看成绩",
            font=("Microsoft YaHei UI", 11),
            justify="left",
        ).pack(anchor="w", pady=10)

        # 开始按钮
        ttk.Button(
            self.main_container,
            text="开始练习",
            bootstyle="primary",
            command=self._start_session,
        ).pack(pady=20)

    def _start_session(self):
        """开始练习会话"""
        level = self.level_var.get()
        self.session = ReadingSession(level)

        if not self.session.passages:
            return

        # 清空容器
        for widget in self.main_container.winfo_children():
            widget.destroy()

        # 顶部信息栏
        info_frame = ttk.Frame(self.main_container)
        info_frame.pack(fill="x", pady=(0, 15))

        # 进度
        self.progress_label = ttk.Label(
            info_frame,
            text=f"第 1/{self.session.get_total()} 篇",
            font=("Microsoft YaHei UI", 12, "bold"),
        )
        self.progress_label.pack(side="left")

        # 计时器
        self.timer = TimerLabel(info_frame)
        self.timer.pack(side="right")
        self.timer.start()

        # 进度条
        self.progress_bar = ProgressBar(
            self.main_container, "答题进度", self.session.get_total()
        )
        self.progress_bar.pack(fill="x", pady=(0, 15))

        # 文章内容区域（可滚动）
        content_frame = ttk.Frame(self.main_container)
        content_frame.pack(fill="both", expand=True, pady=(0, 15))

        # 文章标题
        self.title_label = ttk.Label(
            content_frame,
            text="",
            font=("Microsoft YaHei UI", 14, "bold"),
        )
        self.title_label.pack(anchor="w", pady=(0, 10))

        # 文章正文
        self.passage_text = ttk.Label(
            content_frame,
            text="",
            font=("Microsoft YaHei UI", 11),
            wraplength=700,
            justify="left",
        )
        self.passage_text.pack(anchor="w", pady=(0, 15))

        # 问题
        self.question_label = ttk.Label(
            content_frame,
            text="",
            font=("Microsoft YaHei UI", 12, "bold"),
        )
        self.question_label.pack(anchor="w", pady=(0, 10))

        # 选项
        self.options_frame = ttk.Frame(content_frame)
        self.options_frame.pack(fill="x")

        # 反馈
        self.feedback_label = ttk.Label(
            self.main_container,
            text="",
            font=("Microsoft YaHei UI", 12),
        )
        self.feedback_label.pack(fill="x")

        # 显示第一篇
        self._show_current()

    def _show_current(self):
        """显示当前文章"""
        if not self.session or not self.session.has_next():
            self._show_summary()
            return

        passage = self.session.get_current()

        # 更新进度
        self.progress_label.configure(
            text=f"第 {self.session.current_index + 1}/{self.session.get_total()} 篇"
        )
        self.progress_bar.set_value(self.session.current_index)

        # 更新内容
        self.title_label.configure(text=f"📖 {passage['title']}")
        self.passage_text.configure(text=passage["passage"])
        self.question_label.configure(text=f"❓ {passage['question']}")

        # 清空选项
        for widget in self.options_frame.winfo_children():
            widget.destroy()

        # 创建选项按钮
        self.option_buttons = []
        for i, option in enumerate(passage["options"]):
            btn = OptionButton(
                self.options_frame,
                text=f"{chr(65+i)}. {option}",
                value=i,
                command=lambda idx=i: self._on_answer(idx),
            )
            btn.pack(fill="x", pady=3)
            self.option_buttons.append(btn)

        self.feedback_label.configure(text="")

    def _on_answer(self, selected_index):
        """处理答案"""
        is_correct = self.session.answer(selected_index)

        # 更新按钮样式
        passage = self.session.passages[self.session.current_index - 1]
        correct_index = passage["answer"]
        for i, btn in enumerate(self.option_buttons):
            if i == correct_index:
                btn.set_correct()
            elif i == selected_index and not is_correct:
                btn.set_wrong()

        # 显示反馈
        if is_correct:
            self.feedback_label.configure(text="✅ 正确！", bootstyle="success")
        else:
            self.feedback_label.configure(text="❌ 错误！", bootstyle="danger")

        # 延迟后显示下一篇
        self.after(800, self._show_current)

    def _show_summary(self):
        """显示练习总结"""
        # 停止计时
        duration = 0
        if self.timer:
            duration = self.timer.stop()

        # 保存记录
        if self.session:
            self.session.save_record(duration)

        for widget in self.main_container.winfo_children():
            widget.destroy()

        if not self.session:
            return

        summary = self.session.get_summary()

        # 总结卡片
        card = Card(self.main_container, "练习完成！")
        card.pack(fill="x", pady=(0, 20))

        # 统计
        stats_frame = ttk.Frame(card)
        stats_frame.pack(fill="x", pady=10)

        from ui.widgets import StatCard
        StatCard(stats_frame, "总题数", summary["total"], "篇").pack(
            side="left", fill="x", expand=True, padx=(0, 10)
        )
        StatCard(stats_frame, "正确", summary["correct"], "篇", "success").pack(
            side="left", fill="x", expand=True, padx=(0, 10)
        )
        StatCard(stats_frame, "正确率", f"{summary['accuracy']}%", "", "info").pack(
            side="left", fill="x", expand=True
        )

        # 按钮
        btn_frame = ttk.Frame(self.main_container)
        btn_frame.pack(fill="x", pady=20)

        ttk.Button(
            btn_frame,
            text="再次练习",
            bootstyle="primary",
            command=self._show_start,
        ).pack(side="left", fill="x", expand=True, padx=(0, 10))

        ttk.Button(
            btn_frame,
            text="返回首页",
            bootstyle="secondary",
            command=lambda: self.event_generate("<<GoHome>>"),
        ).pack(side="left", fill="x", expand=True)

        self.session = None
