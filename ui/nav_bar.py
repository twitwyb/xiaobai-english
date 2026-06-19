"""侧边导航栏"""

import ttkbootstrap as ttk
from ttkbootstrap.constants import *


class NavBar(ttk.Frame):
    """侧边导航栏"""

    def __init__(self, master, on_navigate, **kwargs):
        super().__init__(master, padding=10, bootstyle="dark", **kwargs)
        self.on_navigate = on_navigate
        self.buttons = {}
        self.current_page = None
        self._create_nav()

    def _create_nav(self):
        """创建导航按钮"""
        # Logo / 标题
        title_frame = ttk.Frame(self, bootstyle="dark")
        title_frame.pack(fill="x", pady=(0, 20))
        ttk.Label(
            title_frame,
            text="📚 小白英语",
            font=("Microsoft YaHei UI", 16, "bold"),
            bootstyle="light",
        ).pack()

        # 导航项
        nav_items = [
            ("🏠", "首页", "home"),
            ("📝", "词汇学习", "vocab"),
            ("🎧", "听力练习", "listening"),
            ("📖", "阅读练习", "reading"),
            ("✍️", "写作练习", "writing"),
            ("📋", "模拟考试", "exam"),
            ("📒", "生词本", "wordbook"),
            ("📊", "学习统计", "stats"),
        ]

        for icon, text, page_id in nav_items:
            btn = ttk.Button(
                self,
                text=f" {icon}  {text}",
                bootstyle="dark",
                command=lambda p=page_id: self._on_click(p),
            )
            btn.pack(fill="x", pady=2)
            self.buttons[page_id] = btn

    def _on_click(self, page_id):
        """点击导航按钮"""
        self.set_active(page_id)
        if self.on_navigate:
            self.on_navigate(page_id)

    def set_active(self, page_id):
        """设置当前活跃页面"""
        # 重置所有按钮样式
        for pid, btn in self.buttons.items():
            if pid == page_id:
                btn.configure(bootstyle="light")
            else:
                btn.configure(bootstyle="dark")
        self.current_page = page_id
