"""词汇学习页面"""

import random
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ui.widgets import Card, WordCard, OptionButton, ProgressBar, StatCard
from core.vocab_manager import VocabSession, get_vocab_overview
from utils.tts import speak_word
from database import db_manager
from config import LEVEL_CET4, LEVEL_CET6


class VocabPage(ttk.Frame):
    """词汇学习页面"""

    def __init__(self, master, **kwargs):
        super().__init__(master, padding=20, **kwargs)
        self.session = None
        self.option_buttons = []
        self._create_widgets()

    def _create_widgets(self):
        """创建界面组件"""
        # 标题
        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 15))
        ttk.Label(
            header,
            text="📝 词汇学习",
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

        # 显示模式选择页面
        self._show_mode_select()

    def _show_mode_select(self):
        """显示模式选择页面"""
        # 清空容器
        for widget in self.main_container.winfo_children():
            widget.destroy()

        level = self.level_var.get()
        overview = get_vocab_overview(level)

        # 概览卡片
        overview_frame = ttk.Frame(self.main_container)
        overview_frame.pack(fill="x", pady=(0, 20))

        StatCard(
            overview_frame, "总词汇", overview["total"], "个单词"
        ).pack(side="left", fill="x", expand=True, padx=(0, 10))
        StatCard(
            overview_frame, "已学习", overview["learned"], "个", "info"
        ).pack(side="left", fill="x", expand=True, padx=(0, 10))
        StatCard(
            overview_frame, "已掌握", overview["mastered"], "个", "success"
        ).pack(side="left", fill="x", expand=True, padx=(0, 10))
        StatCard(
            overview_frame, "待复习", overview["review_due"], "个", "warning"
        ).pack(side="left", fill="x", expand=True)

        # 模式选择按钮
        btn_frame = ttk.Frame(self.main_container)
        btn_frame.pack(fill="x", pady=20)

        # 学习新词按钮
        new_btn = ttk.Button(
            btn_frame,
            text="📚 学习新词",
            bootstyle="primary",
            command=lambda: self._start_session("new"),
        )
        new_btn.pack(side="left", fill="x", expand=True, padx=(0, 10))

        if not overview["has_new"]:
            new_btn.configure(state="disabled", text="📚 暂无新词")

        # 复习旧词按钮
        review_btn = ttk.Button(
            btn_frame,
            text="🔄 复习旧词",
            bootstyle="warning",
            command=lambda: self._start_session("review"),
        )
        review_btn.pack(side="left", fill="x", expand=True)

        if not overview["has_review"]:
            review_btn.configure(state="disabled", text="🔄 暂无待复习")

    def _start_session(self, mode):
        """开始学习会话"""
        level = self.level_var.get()
        self.session = VocabSession(level, mode)

        if not self.session.words:
            return

        # 清空容器
        for widget in self.main_container.winfo_children():
            widget.destroy()

        # 进度条
        self.progress = ProgressBar(self.main_container, "学习进度", self.session.get_total())
        self.progress.pack(fill="x", pady=(0, 15))

        # 单词卡片
        self.word_card = WordCard(
            self.main_container,
            on_speak=lambda w: speak_word(w),
            on_add_book=lambda d: self._add_to_wordbook(d),
        )
        self.word_card.pack(fill="x", pady=(0, 15))

        # 选项区域
        self.options_frame = ttk.LabelFrame(self.main_container, text="选择正确释义", padding=15)
        self.options_frame.pack(fill="x", pady=(0, 15))

        # 反馈标签
        self.feedback_label = ttk.Label(
            self.main_container,
            text="",
            font=("Microsoft YaHei UI", 12),
        )
        self.feedback_label.pack(fill="x")

        # 显示第一个单词
        self._show_current_word()

    def _show_current_word(self):
        """显示当前单词"""
        if not self.session or not self.session.has_next():
            self._show_summary()
            return

        word = self.session.get_current_word()
        self.word_card.set_word(word)

        # 更新进度
        self.progress.set_value(self.session.current_index)

        # 生成选项
        options, correct_index = self.session.generate_options(word)
        self._correct_index = correct_index

        # 清空选项
        for widget in self.options_frame.winfo_children():
            widget.destroy()
        self.option_buttons.clear()

        # 创建选项按钮
        for i, option in enumerate(options):
            btn = OptionButton(
                self.options_frame,
                text=f"{chr(65+i)}. {option}",
                value=i,
                command=self._on_answer,
            )
            btn.pack(fill="x", pady=3)
            self.option_buttons.append(btn)

        self.feedback_label.configure(text="")

    def _on_answer(self, selected_index):
        """处理答案"""
        is_correct = selected_index == self._correct_index

        # 更新按钮样式
        for i, btn in enumerate(self.option_buttons):
            if i == self._correct_index:
                btn.set_correct()
            elif i == selected_index and not is_correct:
                btn.set_wrong()

        # 显示反馈
        if is_correct:
            self.feedback_label.configure(text="✅ 正确！", bootstyle="success")
        else:
            self.feedback_label.configure(text="❌ 错误！", bootstyle="danger")

        # 更新数据库
        self.session.answer(is_correct)

        # 延迟后显示下一个
        self.after(800, self._show_current_word)

    def _add_to_wordbook(self, word_data):
        """添加到生词本"""
        db_manager.add_to_wordbook(
            word_data["word"],
            word_data["meaning"],
            word_data.get("example", ""),
        )

    def _show_summary(self):
        """显示学习总结"""
        for widget in self.main_container.winfo_children():
            widget.destroy()

        summary = self.session.get_summary()

        # 总结卡片
        summary_card = Card(self.main_container, "学习完成！")
        summary_card.pack(fill="x", pady=(0, 20))

        # 统计信息
        stats_frame = ttk.Frame(summary_card)
        stats_frame.pack(fill="x", pady=10)

        StatCard(stats_frame, "学习单词", summary["total"], "个").pack(
            side="left", fill="x", expand=True, padx=(0, 10)
        )
        StatCard(stats_frame, "回答正确", summary["correct"], "个", "success").pack(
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
            text="继续学习",
            bootstyle="primary",
            command=self._show_mode_select,
        ).pack(side="left", fill="x", expand=True, padx=(0, 10))

        ttk.Button(
            btn_frame,
            text="返回首页",
            bootstyle="secondary",
            command=lambda: self.event_generate("<<GoHome>>"),
        ).pack(side="left", fill="x", expand=True)

        # 清空 session
        self.session = None
