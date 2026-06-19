"""词汇学习业务逻辑"""

import random
from database import db_manager
from utils.tts import speak_word
from config import LEVEL_CET4, NEW_WORDS_PER_SESSION, REVIEW_WORDS_PER_SESSION


class VocabSession:
    """词汇学习会话"""

    def __init__(self, level=LEVEL_CET4, mode="new"):
        """
        初始化词汇学习会话
        mode: 'new' 学习新词, 'review' 复习旧词
        """
        self.level = level
        self.mode = mode
        self.words = []
        self.current_index = 0
        self.correct_count = 0
        self.wrong_count = 0
        self._load_words()

    def _load_words(self):
        """加载单词列表"""
        if self.mode == "new":
            self.words = db_manager.get_new_words(self.level, NEW_WORDS_PER_SESSION)
        else:
            self.words = db_manager.get_words_for_review(self.level, REVIEW_WORDS_PER_SESSION)

    def has_next(self):
        """是否还有下一个单词"""
        return self.current_index < len(self.words)

    def get_current_word(self):
        """获取当前单词"""
        if not self.has_next():
            return None
        return self.words[self.current_index]

    def get_total(self):
        """获取单词总数"""
        return len(self.words)

    def get_progress(self):
        """获取当前进度 (0-100)"""
        if not self.words:
            return 0
        return round(self.current_index / len(self.words) * 100)

    def generate_options(self, correct_word):
        """生成四选一选项（中文释义）"""
        if len(self.words) < 4:
            # 单词不够时，从数据库补充
            all_words = db_manager.get_new_words(self.level, 20)
        else:
            all_words = self.words

        # 获取正确答案
        correct_meaning = correct_word["meaning"]

        # 获取干扰选项
        other_words = [w for w in all_words if w["id"] != correct_word["id"]]
        random.shuffle(other_words)
        wrong_meanings = [w["meaning"] for w in other_words[:3]]

        # 组合并打乱
        options = [correct_meaning] + wrong_meanings
        random.shuffle(options)

        correct_index = options.index(correct_meaning)
        return options, correct_index

    def answer(self, is_correct):
        """回答当前单词"""
        word = self.get_current_word()
        if not word:
            return

        # 更新数据库
        db_manager.update_vocab_review(word["id"], is_correct)

        if is_correct:
            self.correct_count += 1
        else:
            self.wrong_count += 1

        self.current_index += 1

    def speak_current(self):
        """朗读当前单词"""
        word = self.get_current_word()
        if word:
            speak_word(word["word"])

    def get_summary(self):
        """获取学习总结"""
        total = self.correct_count + self.wrong_count
        accuracy = round(self.correct_count / total * 100) if total > 0 else 0
        return {
            "total": total,
            "correct": self.correct_count,
            "wrong": self.wrong_count,
            "accuracy": accuracy,
        }


def get_vocab_overview(level):
    """获取词汇学习概览"""
    stats = db_manager.get_vocab_stats(level)
    new_words = db_manager.get_new_words(level, 1)
    review_words = db_manager.get_words_for_review(level, 1)

    return {
        **stats,
        "has_new": len(new_words) > 0,
        "has_review": len(review_words) > 0,
    }
