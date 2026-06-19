"""听力练习页面"""

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ui.widgets import Card, OptionButton, ProgressBar, TimerLabel
from core.listening_manager import ListeningSession
from config import LEVEL_CET4, LEVEL_CET6


class ListeningPage(ttk.Frame):
    """听力练习页面"""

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
            text="🎧 听力练习",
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
        card = Card(self.main_container, "听力练习说明")
        card.pack(fill="x", pady=(0, 20))

        ttk.Label(
            card,
            text="• 听对话或短文，选择正确答案\n"
                 "• 可以点击播放按钮听音频\n"
                 "• 也可以查看原文辅助理解\n"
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
        self.session = ListeningSession(level)

        if not self.session.materials:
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
            text=f"第 1/{self.session.get_total()} 题",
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

        # 听力材料卡片
        self.material_card = Card(self.main_container)
        self.material_card.pack(fill="x", pady=(0, 15))

        # 标题
        self.title_label = ttk.Label(
            self.material_card,
            text="",
            font=("Microsoft YaHei UI", 14, "bold"),
        )
        self.title_label.pack(anchor="w", pady=(0, 10))

        # 原文区域（可展开）
        self.script_frame = ttk.LabelFrame(self.material_card, text="听力原文", padding=10)
        self.script_frame.pack(fill="x", pady=(0, 10))

        self.script_text = ttk.Label(
            self.script_frame,
            text="",
            font=("Microsoft YaHei UI", 11),
            wraplength=600,
            justify="left",
        )
        self.script_text.pack(anchor="w")

        # 显示/隐藏原文按钮
        self.script_visible = False
        self.toggle_script_btn = ttk.Button(
            self.material_card,
            text="显示原文",
            bootstyle="secondary-outline",
            command=self._toggle_script,
        )
        self.toggle_script_btn.pack(anchor="w", pady=(0, 10))

        # 问题
        self.question_label = ttk.Label(
            self.material_card,
            text="",
            font=("Microsoft YaHei UI", 12, "bold"),
        )
        self.question_label.pack(anchor="w", pady=(0, 10))

        # 选项
        self.options_frame = ttk.Frame(self.material_card)
        self.options_frame.pack(fill="x")

        # 反馈
        self.feedback_label = ttk.Label(
            self.main_container,
            text="",
            font=("Microsoft YaHei UI", 12),
        )
        self.feedback_label.pack(fill="x")

        # 显示第一题
        self._show_current()

    def _show_current(self):
        """显示当前题目"""
        if not self.session or not self.session.has_next():
            self._show_summary()
            return

        material = self.session.get_current()

        # 更新进度
        self.progress_label.configure(
            text=f"第 {self.session.current_index + 1}/{self.session.get_total()} 题"
        )
        self.progress_bar.set_value(self.session.current_index)

        # 更新内容
        self.title_label.configure(text=f"📖 {material['title']}")
        self.script_text.configure(text=material["script"])
        self.script_frame.pack_forget()  # 默认隐藏原文
        self.script_visible = False
        self.toggle_script_btn.configure(text="显示原文")
        self.question_label.configure(text=f"❓ {material['question']}")

        # 清空选项
        for widget in self.options_frame.winfo_children():
            widget.destroy()

        # 创建选项按钮
        self.option_buttons = []
        for i, option in enumerate(material["options"]):
            btn = OptionButton(
                self.options_frame,
                text=f"{chr(65+i)}. {option}",
                value=i,
                command=lambda idx=i: self._on_answer(idx),
            )
            btn.pack(fill="x", pady=3)
            self.option_buttons.append(btn)

        self.feedback_label.configure(text="")

    def _toggle_script(self):
        """切换原文显示"""
        if self.script_visible:
            self.script_frame.pack_forget()
            self.toggle_script_btn.configure(text="显示原文")
        else:
            self.script_frame.pack(fill="x", pady=(0, 10))
            self.toggle_script_btn.configure(text="隐藏原文")
        self.script_visible = not self.script_visible

    def _on_answer(self, selected_index):
        """处理答案"""
        is_correct = self.session.answer(selected_index)

        # 更新按钮样式
        material = self.session.materials[self.session.current_index - 1]
        correct_index = material["answer"]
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

        # 延迟后显示下一题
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
        StatCard(stats_frame, "总题数", summary["total"], "题").pack(
            side="left", fill="x", expand=True, padx=(0, 10)
        )
        StatCard(stats_frame, "正确", summary["correct"], "题", "success").pack(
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
