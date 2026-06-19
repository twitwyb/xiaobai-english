"""模拟考试业务逻辑"""

from utils.helpers import load_json
from database import db_manager


class ExamSession:
    """模拟考试会话"""

    def __init__(self, level="CET4"):
        self.level = level
        self.exam_data = None
        self.current_section = "listening"  # listening -> reading -> writing
        self.listening_answered = False
        self.reading_answered = False
        self.writing_submitted = False

        self.listening_correct = False
        self.reading_correct = False

        self._load_exam()

    def _load_exam(self):
        """加载考试数据"""
        exams = load_json("exam/mock_exam.json")
        # 找到对应级别的考试
        for exam in exams:
            if exam.get("level") == self.level:
                self.exam_data = exam
                break
        if not self.exam_data and exams:
            self.exam_data = exams[0]

    def get_current_section(self):
        """获取当前考试部分"""
        return self.current_section

    def get_listening(self):
        """获取听力部分"""
        if self.exam_data:
            return self.exam_data.get("listening")
        return None

    def get_reading(self):
        """获取阅读部分"""
        if self.exam_data:
            return self.exam_data.get("reading")
        return None

    def get_writing(self):
        """获取写作部分"""
        if self.exam_data:
            return self.exam_data.get("writing")
        return None

    def answer_listening(self, selected_index):
        """回答听力部分"""
        listening = self.get_listening()
        if listening:
            self.listening_correct = selected_index == listening["answer"]
            self.listening_answered = True
            self.current_section = "reading"
            return self.listening_correct
        return False

    def answer_reading(self, selected_index):
        """回答阅读部分"""
        reading = self.get_reading()
        if reading:
            self.reading_correct = selected_index == reading["answer"]
            self.reading_answered = True
            self.current_section = "writing"
            return self.reading_correct
        return False

    def submit_writing(self, word_count):
        """提交写作部分"""
        self.writing_submitted = True
        return word_count

    def is_finished(self):
        """考试是否结束"""
        return self.listening_answered and self.reading_answered and self.writing_submitted

    def get_scores(self):
        """获取各部分分数"""
        # 简化计分：每部分满分 100
        listening_score = 100 if self.listening_correct else 0
        reading_score = 100 if self.reading_correct else 0
        # 写作根据字数给分（简化）
        writing_score = 80 if self.writing_submitted else 0

        total = listening_score + reading_score + writing_score

        return {
            "listening": listening_score,
            "reading": reading_score,
            "writing": writing_score,
            "total": total,
        }

    def save_record(self, time_spent):
        """保存考试记录"""
        scores = self.get_scores()
        db_manager.save_exam_record(
            f"exam-{self.level}",
            scores["total"],
            scores["listening"],
            scores["reading"],
            scores["writing"],
            time_spent
        )
        db_manager.update_daily_stats("exam")


def get_exam_history():
    """获取考试历史"""
    return db_manager.get_exam_history()
