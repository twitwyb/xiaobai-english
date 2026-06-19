"""阅读练习业务逻辑"""

from utils.helpers import load_json
from database import db_manager


class ReadingSession:
    """阅读练习会话"""

    def __init__(self, level="CET4"):
        self.level = level
        self.passages = []
        self.current_index = 0
        self.score = 0
        self.total_questions = 0
        self._load_passages()

    def _load_passages(self):
        """加载阅读材料"""
        all_passages = load_json("reading/reading_passages.json")
        self.passages = [p for p in all_passages if p.get("level") == self.level]
        self.total_questions = len(self.passages)

    def has_next(self):
        """是否还有下一篇"""
        return self.current_index < len(self.passages)

    def get_current(self):
        """获取当前阅读材料"""
        if not self.has_next():
            return None
        return self.passages[self.current_index]

    def get_total(self):
        """获取总题数"""
        return self.total_questions

    def get_progress(self):
        """获取进度百分比"""
        if not self.passages:
            return 0
        return round(self.current_index / len(self.passages) * 100)

    def answer(self, selected_index):
        """回答当前题目，返回是否正确"""
        passage = self.get_current()
        if not passage:
            return False

        is_correct = selected_index == passage["answer"]
        if is_correct:
            self.score += 1

        self.current_index += 1
        return is_correct

    def get_summary(self):
        """获取练习总结"""
        accuracy = round(self.score / self.total_questions * 100) if self.total_questions > 0 else 0
        return {
            "total": self.total_questions,
            "correct": self.score,
            "accuracy": accuracy,
            "level": self.level,
        }

    def save_record(self, time_spent):
        """保存练习记录"""
        if self.total_questions > 0:
            db_manager.save_reading_record(
                f"reading-{self.level}",
                self.score,
                time_spent
            )
            db_manager.update_daily_stats("reading")
