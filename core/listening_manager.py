"""听力练习业务逻辑"""

from utils.helpers import load_json
from database import db_manager


class ListeningSession:
    """听力练习会话"""

    def __init__(self, level="CET4"):
        self.level = level
        self.materials = []
        self.current_index = 0
        self.score = 0
        self.total_questions = 0
        self._load_materials()

    def _load_materials(self):
        """加载听力材料"""
        all_materials = load_json("listening/listening_materials.json")
        self.materials = [m for m in all_materials if m.get("level") == self.level]
        self.total_questions = len(self.materials)

    def has_next(self):
        """是否还有下一题"""
        return self.current_index < len(self.materials)

    def get_current(self):
        """获取当前听力材料"""
        if not self.has_next():
            return None
        return self.materials[self.current_index]

    def get_total(self):
        """获取总题数"""
        return self.total_questions

    def get_progress(self):
        """获取进度百分比"""
        if not self.materials:
            return 0
        return round(self.current_index / len(self.materials) * 100)

    def answer(self, selected_index):
        """回答当前题目，返回是否正确"""
        material = self.get_current()
        if not material:
            return False

        is_correct = selected_index == material["answer"]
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

    def save_record(self, duration):
        """保存练习记录"""
        if self.total_questions > 0:
            db_manager.save_listen_record(
                f"listen-{self.level}",
                self.score,
                duration
            )
            db_manager.update_daily_stats("listen", duration // 60)
