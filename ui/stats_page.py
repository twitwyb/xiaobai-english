"""学习统计页面"""

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from database import db_manager
from config import LEVEL_CET4, LEVEL_CET6

try:
    import matplotlib
    matplotlib.use("TkAgg")
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


class StatsPage(ttk.Frame):
    """学习统计页面"""

    def __init__(self, master, **kwargs):
        super().__init__(master, padding=20, **kwargs)
        self._create_widgets()

    def _create_widgets(self):
        """创建界面组件"""
        # 标题
        ttk.Label(
            self,
            text="📊 学习统计",
            font=("Microsoft YaHei UI", 18, "bold"),
        ).pack(anchor="w", pady=(0, 15))

        # 主容器
        self.main_container = ttk.Frame(self)
        self.main_container.pack(fill="both", expand=True)

        # 刷新
        self.refresh()

    def refresh(self):
        """刷新统计数据"""
        for widget in self.main_container.winfo_children():
            widget.destroy()

        # 获取数据
        weekly_stats = db_manager.get_weekly_stats()
        cet4_stats = db_manager.get_vocab_stats(LEVEL_CET4)
        cet6_stats = db_manager.get_vocab_stats(LEVEL_CET6)
        streak = db_manager.get_check_in_streak()

        # 概览卡片
        overview_frame = ttk.Frame(self.main_container)
        overview_frame.pack(fill="x", pady=(0, 20))

        from ui.widgets import StatCard
        StatCard(overview_frame, "连续打卡", streak, "天", "success").pack(
            side="left", fill="x", expand=True, padx=(0, 10)
        )
        StatCard(overview_frame, "CET4 已掌握", cet4_stats["mastered"], "个", "info").pack(
            side="left", fill="x", expand=True, padx=(0, 10)
        )
        StatCard(overview_frame, "CET6 已掌握", cet6_stats["mastered"], "个", "primary").pack(
            side="left", fill="x", expand=True
        )

        # 图表区域
        if HAS_MATPLOTLIB:
            self._create_charts(weekly_stats, cet4_stats, cet6_stats)
        else:
            ttk.Label(
                self.main_container,
                text="安装 matplotlib 以显示图表：pip install matplotlib",
                font=("Microsoft YaHei UI", 11),
                bootstyle="warning",
            ).pack(pady=20)

        # 每日详情
        self._create_daily_detail(weekly_stats)

    def _create_charts(self, weekly_stats, cet4_stats, cet6_stats):
        """创建图表"""
        chart_frame = ttk.Frame(self.main_container)
        chart_frame.pack(fill="x", pady=(0, 20))

        # 创建图表
        fig = Figure(figsize=(10, 4), dpi=100)

        # 每日学习时长图表
        ax1 = fig.add_subplot(121)
        if weekly_stats:
            dates = [s["date"][5:] for s in weekly_stats]  # 只显示月-日
            minutes = [s.get("total_minutes", 0) for s in weekly_stats]
            ax1.bar(dates, minutes, color="#4CAF50")
            ax1.set_title("Daily Study Minutes", fontsize=12)
            ax1.set_ylabel("Minutes")
        else:
            ax1.text(0.5, 0.5, "No Data", ha="center", va="center")
            ax1.set_title("Daily Study Minutes", fontsize=12)

        # 词汇掌握分布
        ax2 = fig.add_subplot(122)
        labels = ["CET4", "CET6"]
        mastered = [cet4_stats["mastered"], cet6_stats["mastered"]]
        total = [cet4_stats["total"], cet6_stats["total"]]
        remaining = [t - m for t, m in zip(total, mastered)]

        x = range(len(labels))
        width = 0.35
        ax2.bar(x, mastered, width, label="Mastered", color="#2196F3")
        ax2.bar(x, remaining, width, bottom=mastered, label="Remaining", color="#E0E0E0")
        ax2.set_title("Vocabulary Progress", fontsize=12)
        ax2.set_xticks(x)
        ax2.set_xticklabels(labels)
        ax2.legend()

        fig.tight_layout()

        # 嵌入图表
        canvas = FigureCanvasTkAgg(fig, master=chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="x")

    def _create_daily_detail(self, weekly_stats):
        """创建每日详情表格"""
        detail_frame = ttk.LabelFrame(self.main_container, text="最近 7 天学习详情", padding=10)
        detail_frame.pack(fill="x")

        if not weekly_stats:
            ttk.Label(
                detail_frame,
                text="暂无学习记录",
                font=("Microsoft YaHei UI", 11),
                bootstyle="secondary",
            ).pack(pady=20)
            return

        # 表头
        header_frame = ttk.Frame(detail_frame)
        header_frame.pack(fill="x", pady=(0, 5))

        headers = ["日期", "新词", "复习", "听力(分)", "阅读", "写作", "时长(分)"]
        for header in headers:
            ttk.Label(
                header_frame,
                text=header,
                font=("Microsoft YaHei UI", 10, "bold"),
                width=10,
            ).pack(side="left")

        # 数据行
        for stat in reversed(weekly_stats):  # 最近的在前
            row_frame = ttk.Frame(detail_frame)
            row_frame.pack(fill="x", pady=2)

            ttk.Label(row_frame, text=stat["date"], width=10).pack(side="left")
            ttk.Label(row_frame, text=str(stat.get("vocab_new", 0)), width=10).pack(side="left")
            ttk.Label(row_frame, text=str(stat.get("vocab_review", 0)), width=10).pack(side="left")
            ttk.Label(row_frame, text=str(stat.get("listen_minutes", 0)), width=10).pack(side="left")
            ttk.Label(row_frame, text=str(stat.get("reading_count", 0)), width=10).pack(side="left")
            ttk.Label(row_frame, text=str(stat.get("writing_count", 0)), width=10).pack(side="left")
            ttk.Label(row_frame, text=str(stat.get("total_minutes", 0)), width=10).pack(side="left")
