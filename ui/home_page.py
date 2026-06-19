"""首页/仪表盘"""

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from database import db_manager
from utils.helpers import get_today, format_duration, calculate_progress
from config import LEVEL_CET4, LEVEL_CET6


class HomePage(ttk.Frame):
    """首页"""

    def __init__(self, master, on_navigate, **kwargs):
        super().__init__(master, padding=20, **kwargs)
        self.on_navigate = on_navigate
        self._create_widgets()
        self.refresh()

    def _create_widgets(self):
        """创建界面组件"""
        # 标题
        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 20))
        ttk.Label(
            header,
            text="欢迎回来，开始今天的学习吧！",
            font=("Microsoft YaHei UI", 18, "bold"),
        ).pack(side="left")

        # 打卡按钮
        self.checkin_btn = ttk.Button(
            header,
            text="✅ 打卡",
            bootstyle="success",
            command=self._check_in,
        )
        self.checkin_btn.pack(side="right")

        # 统计卡片区域
        stats_frame = ttk.Frame(self)
        stats_frame.pack(fill="x", pady=(0, 20))

        # 打卡天数
        self.streak_card = self._create_stat_card(
            stats_frame, "连续打卡", "0", "天", "success"
        )
        self.streak_card.pack(side="left", fill="x", expand=True, padx=(0, 10))

        # 今日新词
        self.new_words_card = self._create_stat_card(
            stats_frame, "今日新词", "0", "个", "info"
        )
        self.new_words_card.pack(side="left", fill="x", expand=True, padx=(0, 10))

        # 今日复习
        self.review_card = self._create_stat_card(
            stats_frame, "今日复习", "0", "个", "warning"
        )
        self.review_card.pack(side="left", fill="x", expand=True, padx=(0, 10))

        # 学习时长
        self.duration_card = self._create_stat_card(
            stats_frame, "学习时长", "0", "分钟", "primary"
        )
        self.duration_card.pack(side="left", fill="x", expand=True)

        # 词汇进度
        progress_frame = ttk.LabelFrame(self, text="词汇掌握进度", padding=15)
        progress_frame.pack(fill="x", pady=(0, 20))

        # CET4 进度
        cet4_frame = ttk.Frame(progress_frame)
        cet4_frame.pack(fill="x", pady=(0, 10))
        ttk.Label(cet4_frame, text="CET4", width=8, font=("Microsoft YaHei UI", 10, "bold")).pack(side="left")
        self.cet4_progress = ttk.Progressbar(cet4_frame, maximum=100, bootstyle="success-striped")
        self.cet4_progress.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.cet4_label = ttk.Label(cet4_frame, text="0%", width=8)
        self.cet4_label.pack(side="left")

        # CET6 进度
        cet6_frame = ttk.Frame(progress_frame)
        cet6_frame.pack(fill="x")
        ttk.Label(cet6_frame, text="CET6", width=8, font=("Microsoft YaHei UI", 10, "bold")).pack(side="left")
        self.cet6_progress = ttk.Progressbar(cet6_frame, maximum=100, bootstyle="info-striped")
        self.cet6_progress.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.cet6_label = ttk.Label(cet6_frame, text="0%", width=8)
        self.cet6_label.pack(side="left")

        # 功能入口
        entry_frame = ttk.LabelFrame(self, text="开始学习", padding=15)
        entry_frame.pack(fill="x")

        # 第一行
        row1 = ttk.Frame(entry_frame)
        row1.pack(fill="x", pady=(0, 10))

        self._create_entry_btn(row1, "📝 词汇学习", "vocab", "primary")
        self._create_entry_btn(row1, "🎧 听力练习", "listening", "info")
        self._create_entry_btn(row1, "📖 阅读练习", "reading", "success")
        self._create_entry_btn(row1, "✍️ 写作练习", "writing", "warning")

        # 第二行
        row2 = ttk.Frame(entry_frame)
        row2.pack(fill="x")

        self._create_entry_btn(row2, "📋 模拟考试", "exam", "danger")
        self._create_entry_btn(row2, "📒 生词本", "wordbook", "secondary")
        self._create_entry_btn(row2, "📊 学习统计", "stats", "info")

    def _create_stat_card(self, parent, title, value, unit, style):
        """创建统计卡片"""
        card = ttk.Frame(parent, padding=15, bootstyle="light")
        ttk.Label(card, text=title, font=("Microsoft YaHei UI", 9)).pack(anchor="w")

        value_frame = ttk.Frame(card)
        value_frame.pack(anchor="w")
        ttk.Label(
            value_frame,
            text=value,
            font=("Segoe UI", 24, "bold"),
            bootstyle=style,
        ).pack(side="left")
        ttk.Label(value_frame, text=unit, font=("Microsoft YaHei UI", 9)).pack(
            side="left", padx=(4, 0), anchor="s"
        )
        return card

    def _create_entry_btn(self, parent, text, page_id, style):
        """创建功能入口按钮"""
        btn = ttk.Button(
            parent,
            text=text,
            bootstyle=f"{style}-outline",
            command=lambda: self._navigate(page_id),
        )
        btn.pack(side="left", fill="x", expand=True, padx=(0, 10))

    def _navigate(self, page_id):
        """跳转到指定页面"""
        if self.on_navigate:
            self.on_navigate(page_id)

    def _check_in(self):
        """每日打卡"""
        db_manager.check_in(0)
        db_manager.update_daily_stats("minutes", 0)
        self.refresh()
        self.checkin_btn.configure(text="✅ 已打卡", state="disabled")

    def refresh(self):
        """刷新页面数据"""
        # 获取打卡连续天数
        streak = db_manager.get_check_in_streak()
        self.streak_card.winfo_children()[1].winfo_children()[0].configure(text=str(streak))

        # 获取今日统计
        stats = db_manager.get_weekly_stats()
        today = get_today()
        today_stats = None
        for s in stats:
            if s["date"] == today:
                today_stats = s
                break

        if today_stats:
            self.new_words_card.winfo_children()[1].winfo_children()[0].configure(
                text=str(today_stats.get("vocab_new", 0))
            )
            self.review_card.winfo_children()[1].winfo_children()[0].configure(
                text=str(today_stats.get("vocab_review", 0))
            )
            self.duration_card.winfo_children()[1].winfo_children()[0].configure(
                text=str(today_stats.get("total_minutes", 0))
            )

        # 获取词汇进度
        cet4_stats = db_manager.get_vocab_stats(LEVEL_CET4)
        cet6_stats = db_manager.get_vocab_stats(LEVEL_CET6)

        cet4_progress = calculate_progress(cet4_stats["mastered"], cet4_stats["total"])
        cet6_progress = calculate_progress(cet6_stats["mastered"], cet6_stats["total"])

        self.cet4_progress["value"] = cet4_progress
        self.cet4_label.configure(text=f"{cet4_progress}%")

        self.cet6_progress["value"] = cet6_progress
        self.cet6_label.configure(text=f"{cet6_progress}%")
