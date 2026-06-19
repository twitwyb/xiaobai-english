"""模拟考试页面"""

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ui.widgets import Card, OptionButton, StatCard, TimerLabel
from core.exam_manager import ExamSession, get_exam_history
from config import LEVEL_CET4, LEVEL_CET6


class ExamPage(ttk.Frame):
    """模拟考试页面"""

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
            text="📋 模拟考试",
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

        # 考试说明
        card = Card(self.main_container, "模拟考试说明")
        card.pack(fill="x", pady=(0, 20))

        ttk.Label(
            card,
            text="• 模拟真实四六级考试流程\n"
                 "• 包含听力、阅读、写作三个部分\n"
                 "• 考试结束后显示各部分得分\n"
                 "• 建议在安静环境下完成",
            font=("Microsoft YaHei UI", 11),
            justify="left",
        ).pack(anchor="w", pady=10)

        # 开始按钮
        ttk.Button(
            self.main_container,
            text="开始考试",
            bootstyle="danger",
            command=self._start_exam,
        ).pack(pady=10)

        # 考试历史
        history = get_exam_history()
        if history:
            history_frame = ttk.LabelFrame(self.main_container, text="考试历史", padding=10)
            history_frame.pack(fill="x", pady=(20, 0))

            for record in history[:5]:  # 只显示最近5次
                row = ttk.Frame(history_frame)
                row.pack(fill="x", pady=2)

                ttk.Label(
                    row,
                    text=record["exam_id"],
                    font=("Microsoft YaHei UI", 10),
                ).pack(side="left")

                ttk.Label(
                    row,
                    text=f"总分：{record['total_score']}",
                    font=("Microsoft YaHei UI", 10, "bold"),
                    bootstyle="primary" if record["total_score"] >= 180 else "danger",
                ).pack(side="right")

    def _start_exam(self):
        """开始考试"""
        level = self.level_var.get()
        self.session = ExamSession(level)

        if not self.session.exam_data:
            return

        # 清空容器
        for widget in self.main_container.winfo_children():
            widget.destroy()

        # 顶部信息栏
        info_frame = ttk.Frame(self.main_container)
        info_frame.pack(fill="x", pady=(0, 15))

        # 考试状态
        self.section_label = ttk.Label(
            info_frame,
            text="第一部分：听力",
            font=("Microsoft YaHei UI", 14, "bold"),
        )
        self.section_label.pack(side="left")

        # 计时器
        self.timer = TimerLabel(info_frame)
        self.timer.pack(side="right")
        self.timer.start()

        # 内容区域
        self.content_frame = ttk.Frame(self.main_container)
        self.content_frame.pack(fill="both", expand=True)

        # 显示听力部分
        self._show_listening()

    def _show_listening(self):
        """显示听力部分"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        self.section_label.configure(text="第一部分：听力理解")

        listening = self.session.get_listening()
        if not listening:
            return

        # 听力材料
        card = Card(self.content_frame)
        card.pack(fill="x", pady=(0, 15))

        ttk.Label(
            card,
            text=f"❓ {listening['question']}",
            font=("Microsoft YaHei UI", 13, "bold"),
        ).pack(anchor="w", pady=(0, 15))

        # 选项
        self.option_buttons = []
        for i, option in enumerate(listening["options"]):
            btn = OptionButton(
                card,
                text=f"{chr(65+i)}. {option}",
                value=i,
                command=lambda idx=i: self._answer_listening(idx),
            )
            btn.pack(fill="x", pady=3)
            self.option_buttons.append(btn)

    def _answer_listening(self, selected_index):
        """回答听力"""
        is_correct = self.session.answer_listening(selected_index)

        # 更新按钮样式
        listening = self.session.exam_data["listening"]
        correct_index = listening["answer"]
        for i, btn in enumerate(self.option_buttons):
            if i == correct_index:
                btn.set_correct()
            elif i == selected_index and not is_correct:
                btn.set_wrong()

        # 延迟后显示阅读部分
        self.after(800, self._show_reading)

    def _show_reading(self):
        """显示阅读部分"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        self.section_label.configure(text="第二部分：阅读理解")

        reading = self.session.get_reading()
        if not reading:
            return

        # 阅读材料
        card = Card(self.content_frame)
        card.pack(fill="x", pady=(0, 15))

        # 文章
        ttk.Label(
            card,
            text=reading["passage"],
            font=("Microsoft YaHei UI", 11),
            wraplength=700,
            justify="left",
        ).pack(anchor="w", pady=(0, 15))

        # 问题
        ttk.Label(
            card,
            text=f"❓ {reading['question']}",
            font=("Microsoft YaHei UI", 13, "bold"),
        ).pack(anchor="w", pady=(0, 15))

        # 选项
        self.option_buttons = []
        for i, option in enumerate(reading["options"]):
            btn = OptionButton(
                card,
                text=f"{chr(65+i)}. {option}",
                value=i,
                command=lambda idx=i: self._answer_reading(idx),
            )
            btn.pack(fill="x", pady=3)
            self.option_buttons.append(btn)

    def _answer_reading(self, selected_index):
        """回答阅读"""
        is_correct = self.session.answer_reading(selected_index)

        # 更新按钮样式
        reading = self.session.exam_data["reading"]
        correct_index = reading["answer"]
        for i, btn in enumerate(self.option_buttons):
            if i == correct_index:
                btn.set_correct()
            elif i == selected_index and not is_correct:
                btn.set_wrong()

        # 延迟后显示写作部分
        self.after(800, self._show_writing)

    def _show_writing(self):
        """显示写作部分"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        self.section_label.configure(text="第三部分：写作")

        writing = self.session.get_writing()
        if not writing:
            return

        # 写作题目
        card = Card(self.content_frame)
        card.pack(fill="x", pady=(0, 15))

        ttk.Label(
            card,
            text=f"📝 {writing['prompt']}",
            font=("Microsoft YaHei UI", 13, "bold"),
            wraplength=700,
            justify="left",
        ).pack(anchor="w", pady=(0, 15))

        # 输入区域
        input_frame = ttk.LabelFrame(card, text="在此输入", padding=10)
        input_frame.pack(fill="both", expand=True)

        self.text_input = ttk.Text(
            input_frame,
            font=("Microsoft YaHei UI", 12),
            wrap="word",
            height=6,
        )
        self.text_input.pack(fill="both", expand=True)

        # 字数统计
        self.word_count_label = ttk.Label(
            card,
            text="字数：0",
            font=("Microsoft YaHei UI", 10),
        )
        self.word_count_label.pack(anchor="w", pady=(5, 0))

        self.text_input.bind("<KeyRelease>", self._update_word_count)

        # 提交按钮
        ttk.Button(
            card,
            text="提交考试",
            bootstyle="success",
            command=self._submit_exam,
        ).pack(pady=(10, 0))

    def _update_word_count(self, event=None):
        """更新字数统计"""
        text = self.text_input.get("1.0", "end-1c").strip()
        word_count = len(text.split()) if text else 0
        self.word_count_label.configure(text=f"字数：{word_count}")

    def _submit_exam(self):
        """提交考试"""
        text = self.text_input.get("1.0", "end-1c").strip()
        word_count = len(text.split()) if text else 0

        # 停止计时
        duration = 0
        if self.timer:
            duration = self.timer.stop()

        # 提交写作
        self.session.submit_writing(word_count)

        # 保存记录
        self.session.save_record(duration)

        # 显示结果
        self._show_result()

    def _show_result(self):
        """显示考试结果"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        self.section_label.configure(text="考试结束")

        scores = self.session.get_scores()

        # 结果卡片
        card = Card(self.content_frame, "考试成绩")
        card.pack(fill="x", pady=(0, 20))

        # 各部分得分
        stats_frame = ttk.Frame(card)
        stats_frame.pack(fill="x", pady=10)

        StatCard(stats_frame, "听力", scores["listening"], "分").pack(
            side="left", fill="x", expand=True, padx=(0, 10)
        )
        StatCard(stats_frame, "阅读", scores["reading"], "分").pack(
            side="left", fill="x", expand=True, padx=(0, 10)
        )
        StatCard(stats_frame, "写作", scores["writing"], "分").pack(
            side="left", fill="x", expand=True, padx=(0, 10)
        )

        # 总分
        total_frame = ttk.Frame(card)
        total_frame.pack(fill="x", pady=(10, 0))

        total_style = "success" if scores["total"] >= 180 else "danger"
        StatCard(
            total_frame, "总分", scores["total"], "分", total_style
        ).pack(fill="x")

        # 评价
        if scores["total"] >= 240:
            comment = "优秀！继续保持！"
        elif scores["total"] >= 180:
            comment = "良好，还有提升空间。"
        else:
            comment = "继续努力，不要放弃！"

        ttk.Label(
            card,
            text=comment,
            font=("Microsoft YaHei UI", 12),
            bootstyle=total_style,
        ).pack(pady=(10, 0))

        # 按钮
        btn_frame = ttk.Frame(self.main_container)
        btn_frame.pack(fill="x", pady=20)

        ttk.Button(
            btn_frame,
            text="再次考试",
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
