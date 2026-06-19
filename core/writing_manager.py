"""写作练习业务逻辑"""

from utils.helpers import load_json
from database import db_manager


class WritingSession:
    """写作练习会话"""

    def __init__(self, level="CET4"):
        self.level = level
        self.prompts = []
        self.current_index = 0
        self._load_prompts()

    def _load_prompts(self):
        """加载写作题目"""
        all_prompts = load_json("writing/writing_prompts.json")
        self.prompts = [p for p in all_prompts if p.get("level") == self.level]

    def has_next(self):
        """是否还有下一篇"""
        return self.current_index < len(self.prompts)

    def get_current(self):
        """获取当前写作题目"""
        if not self.has_next():
            return None
        return self.prompts[self.current_index]

    def get_total(self):
        """获取总题数"""
        return len(self.prompts)

    def get_progress(self):
        """获取进度百分比"""
        if not self.prompts:
            return 0
        return round(self.current_index / len(self.prompts) * 100)

    def next_prompt(self):
        """切换到下一篇"""
        if self.has_next():
            self.current_index += 1

    def save_record(self, word_count):
        """保存写作记录"""
        prompt = self.get_current()
        if prompt:
            db_manager.save_writing_record(prompt["id"], word_count)
            db_manager.update_daily_stats("writing")


def get_all_prompts():
    """获取所有写作题目"""
    return load_json("writing/writing_prompts.json")
