"""写作练习页面"""

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ui.widgets import Card, ProgressBar, TimerLabel
from core.writing_manager import WritingSession
from config import LEVEL_CET4, LEVEL_CET6


class WritingPage(ttk.Frame):
    """写作练习页面"""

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
            text="✍️ 写作练习",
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
        card = Card(self.main_container, "写作练习说明")
        card.pack(fill="x", pady=(0, 20))

        ttk.Label(
            card,
            text="• 根据题目要求进行英文写作\n"
                 "• 参考写作提示组织文章结构\n"
                 "• 注意语法和拼写的正确性\n"
                 "• 写完后查看字数统计",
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
        self.session = WritingSession(level)

        if not self.session.prompts:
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
            self.main_container, "写作进度", self.session.get_total()
        )
        self.progress_bar.pack(fill="x", pady=(0, 15))

        # 题目区域
        self.prompt_frame = Card(self.main_container)
        self.prompt_frame.pack(fill="x", pady=(0, 15))

        # 题目标题
        self.title_label = ttk.Label(
            self.prompt_frame,
            text="",
            font=("Microsoft YaHei UI", 14, "bold"),
        )
        self.title_label.pack(anchor="w", pady=(0, 10))

        # 写作提示
        self.tips_frame = ttk.LabelFrame(self.prompt_frame, text="写作提示", padding=10)
        self.tips_frame.pack(fill="x", pady=(0, 10))
        self.tips_label = ttk.Label(
            self.tips_frame,
            text="",
            font=("Microsoft YaHei UI", 11),
            wraplength=650,
            justify="left",
        )
        self.tips_label.pack(anchor="w")

        # 输入区域
        input_frame = ttk.LabelFrame(self.main_container, text="在此输入你的作文", padding=10)
        input_frame.pack(fill="both", expand=True, pady=(0, 15))

        self.text_input = ttk.Text(
            input_frame,
            font=("Microsoft YaHei UI", 12),
            wrap="word",
            height=10,
        )
        self.text_input.pack(fill="both", expand=True)

        # 字数统计
        stats_frame = ttk.Frame(self.main_container)
        stats_frame.pack(fill="x", pady=(0, 15))

        self.word_count_label = ttk.Label(
            stats_frame,
            text="字数：0",
            font=("Microsoft YaHei UI", 11),
        )
        self.word_count_label.pack(side="left")

        # 绑定输入事件
        self.text_input.bind("<KeyRelease>", self._update_word_count)

        # 按钮区域
        btn_frame = ttk.Frame(self.main_container)
        btn_frame.pack(fill="x")

        ttk.Button(
            btn_frame,
            text="提交作文",
            bootstyle="success",
            command=self._submit_writing,
        ).pack(side="left", padx=(0, 10))

        ttk.Button(
            btn_frame,
            text="下一篇",
            bootstyle="primary-outline",
            command=self._next_prompt,
        ).pack(side="left")

        # 显示第一篇
        self._show_current()

    def _show_current(self):
        """显示当前题目"""
        if not self.session or not self.session.has_next():
            self._show_summary()
            return

        prompt = self.session.get_current()

        # 更新进度
        self.progress_label.configure(
            text=f"第 {self.session.current_index + 1}/{self.session.get_total()} 篇"
        )
        self.progress_bar.set_value(self.session.current_index)

        # 更新内容
        self.title_label.configure(text=f"📝 {prompt['title']}")

        # 显示提示
        tips = prompt.get("tips", [])
        tips_text = "\n".join([f"• {tip}" for tip in tips])
        self.tips_label.configure(text=tips_text)

        # 清空输入
        self.text_input.delete("1.0", "end")
        self._update_word_count()

    def _update_word_count(self, event=None):
        """更新字数统计"""
        text = self.text_input.get("1.0", "end-1c").strip()
        if text:
            # 简单统计：按空格分词
            word_count = len(text.split())
        else:
            word_count = 0
        self.word_count_label.configure(text=f"字数：{word_count}")

    def _submit_writing(self):
        """提交作文"""
        text = self.text_input.get("1.0", "end-1c").strip()
        if not text:
            return

        word_count = len(text.split())

        # 保存记录
        if self.session:
            self.session.save_record(word_count)

        # 显示提交成功
        self.text_input.configure(state="disabled")
        ttk.Messagebox.show_info(
            title="提交成功",
            message=f"作文已提交！\n字数：{word_count}",
        )

    def _next_prompt(self):
        """切换到下一篇"""
        if self.session:
            self.session.next_prompt()
            self.text_input.configure(state="normal")
            self._show_current()

    def _show_summary(self):
        """显示练习总结"""
        # 停止计时
        if self.timer:
            self.timer.stop()

        for widget in self.main_container.winfo_children():
            widget.destroy()

        # 总结卡片
        card = Card(self.main_container, "写作练习完成！")
        card.pack(fill="x", pady=(0, 20))

        ttk.Label(
            card,
            text="恭喜你完成了写作练习！\n坚持练习，写作能力会不断提高。",
            font=("Microsoft YaHei UI", 12),
            justify="center",
        ).pack(pady=20)

        # 按钮
        btn_frame = ttk.Frame(self.main_container)
        btn_frame.pack(fill="x", pady=20)

        ttk.Button(
            btn_frame,
            text="继续练习",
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
