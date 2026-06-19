"""生词本页面"""

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ui.widgets import Card, WordCard
from database import db_manager
from utils.tts import speak_word


class WordbookPage(ttk.Frame):
    """生词本页面"""

    def __init__(self, master, **kwargs):
        super().__init__(master, padding=20, **kwargs)
        self._create_widgets()

    def _create_widgets(self):
        """创建界面组件"""
        # 标题
        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 15))
        ttk.Label(
            header,
            text="📒 生词本",
            font=("Microsoft YaHei UI", 18, "bold"),
        ).pack(side="left")

        # 刷新按钮
        ttk.Button(
            header,
            text="🔄 刷新",
            bootstyle="primary-outline",
            command=self.refresh,
        ).pack(side="right")

        # 主容器
        self.main_container = ttk.Frame(self)
        self.main_container.pack(fill="both", expand=True)

        # 刷新显示
        self.refresh()

    def refresh(self):
        """刷新单词列表"""
        for widget in self.main_container.winfo_children():
            widget.destroy()

        words = db_manager.get_wordbook()

        if not words:
            # 空状态
            empty_frame = ttk.Frame(self.main_container)
            empty_frame.pack(expand=True)

            ttk.Label(
                empty_frame,
                text="📒",
                font=("Segoe UI", 48),
            ).pack()
            ttk.Label(
                empty_frame,
                text="生词本是空的",
                font=("Microsoft YaHei UI", 14),
            ).pack(pady=(10, 0))
            ttk.Label(
                empty_frame,
                text="在词汇学习中点击「加入生词本」添加单词",
                font=("Microsoft YaHei UI", 11),
                bootstyle="secondary",
            ).pack()
            return

        # 统计
        stats_label = ttk.Label(
            self.main_container,
            text=f"共 {len(words)} 个单词",
            font=("Microsoft YaHei UI", 11),
            bootstyle="secondary",
        )
        stats_label.pack(anchor="w", pady=(0, 10))

        # 可滚动区域
        canvas = ttk.Canvas(self.main_container)
        scrollbar = ttk.Scrollbar(self.main_container, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # 单词列表
        for word_data in words:
            self._create_word_item(scrollable_frame, word_data)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # 绑定鼠标滚轮
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

    def _create_word_item(self, parent, word_data):
        """创建单词条目"""
        frame = ttk.Frame(parent, padding=10, bootstyle="light")
        frame.pack(fill="x", pady=2)

        # 单词和音标
        word_frame = ttk.Frame(frame)
        word_frame.pack(fill="x")

        ttk.Label(
            word_frame,
            text=word_data["word"],
            font=("Segoe UI", 16, "bold"),
            bootstyle="primary",
        ).pack(side="left")

        # 发音按钮
        ttk.Button(
            word_frame,
            text="🔊",
            bootstyle="info-outline",
            command=lambda w=word_data["word"]: speak_word(w),
            width=3,
        ).pack(side="left", padx=(10, 0))

        # 删除按钮
        ttk.Button(
            word_frame,
            text="删除",
            bootstyle="danger-outline",
            command=lambda wid=word_data["id"]: self._delete_word(wid),
        ).pack(side="right")

        # 释义
        ttk.Label(
            frame,
            text=word_data["meaning"],
            font=("Microsoft YaHei UI", 11),
        ).pack(anchor="w", pady=(5, 0))

        # 例句
        if word_data.get("example"):
            ttk.Label(
                frame,
                text=f"例句：{word_data['example']}",
                font=("Microsoft YaHei UI", 10),
                bootstyle="secondary",
                wraplength=650,
                justify="left",
            ).pack(anchor="w", pady=(5, 0))

    def _delete_word(self, word_id):
        """删除单词"""
        db_manager.remove_from_wordbook(word_id)
        self.refresh()
