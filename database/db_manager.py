"""SQLite data access for the English learning app."""

import os
import sqlite3
import threading
from datetime import datetime, timedelta
from contextlib import contextmanager

from config import DATA_DIR, DB_PATH

# 连接池：复用同一连接，避免每次操作开关数据库
_conn = None
_db_lock = threading.Lock()
_initialized = False


def get_connection():
    global _conn
    if _conn is None:
        os.makedirs(DATA_DIR, exist_ok=True)
        _conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _conn.execute("PRAGMA journal_mode=WAL")
        _conn.execute("PRAGMA synchronous=NORMAL")
    return _conn


@contextmanager
def db_cursor():
    """上下文管理器：加锁保护，自动提交/回滚，不关闭连接"""
    with _db_lock:
        conn = get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def init_database():
    with db_cursor() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS vocab_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                word TEXT NOT NULL,
                level TEXT NOT NULL DEFAULT 'CET4',
                meaning TEXT NOT NULL,
                phonetic TEXT DEFAULT '',
                example TEXT DEFAULT '',
                mastery_level INTEGER DEFAULT 0,
                next_review_date TEXT,
                review_count INTEGER DEFAULT 0,
                correct_count INTEGER DEFAULT 0,
                last_review_date TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(word, level)
            );
            CREATE TABLE IF NOT EXISTS daily_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL UNIQUE,
                vocab_new INTEGER DEFAULT 0,
                vocab_review INTEGER DEFAULT 0,
                listen_minutes INTEGER DEFAULT 0,
                reading_count INTEGER DEFAULT 0,
                writing_count INTEGER DEFAULT 0,
                exam_count INTEGER DEFAULT 0,
                total_minutes INTEGER DEFAULT 0,
                words_learned INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS listen_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                material_id TEXT NOT NULL,
                score INTEGER DEFAULT 0,
                duration INTEGER DEFAULT 0,
                completed_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS reading_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                passage_id TEXT NOT NULL,
                score INTEGER DEFAULT 0,
                time_spent INTEGER DEFAULT 0,
                completed_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS writing_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prompt_id TEXT NOT NULL,
                word_count INTEGER DEFAULT 0,
                completed_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS exam_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                exam_id TEXT NOT NULL,
                total_score INTEGER DEFAULT 0,
                listening_score INTEGER DEFAULT 0,
                reading_score INTEGER DEFAULT 0,
                writing_score INTEGER DEFAULT 0,
                time_spent INTEGER DEFAULT 0,
                completed_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS word_book (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                word TEXT NOT NULL UNIQUE,
                meaning TEXT NOT NULL,
                example TEXT DEFAULT '',
                added_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS check_in (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL UNIQUE,
                duration INTEGER DEFAULT 0
            );

            -- 为高频查询添加索引
            CREATE INDEX IF NOT EXISTS idx_vocab_level_review
                ON vocab_records(level, next_review_date, mastery_level);
            CREATE INDEX IF NOT EXISTS idx_vocab_level_count
                ON vocab_records(level, review_count);
            CREATE INDEX IF NOT EXISTS idx_daily_stats_date
                ON daily_stats(date);
            CREATE INDEX IF NOT EXISTS idx_check_in_date
                ON check_in(date);
            """
        )


def seed_vocab(words):
    with db_cursor() as conn:
        conn.executemany(
            """
            INSERT OR IGNORE INTO vocab_records
                (word, level, meaning, phonetic, example, next_review_date)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    item["word"],
                    item.get("level", "CET4"),
                    item["meaning"],
                    item.get("phonetic", ""),
                    item.get("example", ""),
                    datetime.now().strftime("%Y-%m-%d"),
                )
                for item in words
            ],
        )


def add_vocab_record(word, level, meaning, phonetic="", example=""):
    with db_cursor() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO vocab_records
                (word, level, meaning, phonetic, example, next_review_date)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (word, level, meaning, phonetic, example, datetime.now().strftime("%Y-%m-%d")),
        )


def get_new_words(level, limit=20):
    with db_cursor() as conn:
        rows = conn.execute(
            "SELECT * FROM vocab_records WHERE level=? AND review_count=0 ORDER BY id ASC LIMIT ?",
            (level, limit),
        ).fetchall()
        return [dict(row) for row in rows]


def get_words_for_review(level, limit=30):
    today = datetime.now().strftime("%Y-%m-%d")
    with db_cursor() as conn:
        rows = conn.execute(
            "SELECT * FROM vocab_records WHERE level=? AND next_review_date <= ? AND mastery_level < 5 ORDER BY next_review_date ASC, mastery_level ASC LIMIT ?",
            (level, today, limit),
        ).fetchall()
        return [dict(row) for row in rows]


def get_vocab_by_mastery(level, mastery_level, limit=20):
    with db_cursor() as conn:
        rows = conn.execute(
            "SELECT * FROM vocab_records WHERE level=? AND mastery_level=? ORDER BY RANDOM() LIMIT ?",
            (level, mastery_level, limit),
        ).fetchall()
        return [dict(row) for row in rows]


def get_random_words(level, limit=20):
    with db_cursor() as conn:
        rows = conn.execute(
            "SELECT * FROM vocab_records WHERE level=? ORDER BY RANDOM() LIMIT ?",
            (level, limit),
        ).fetchall()
        return [dict(row) for row in rows]


def search_vocab(level, keyword, limit=30):
    pattern = f"%{keyword.strip()}%"
    with db_cursor() as conn:
        rows = conn.execute(
            "SELECT * FROM vocab_records WHERE level=? AND (word LIKE ? OR meaning LIKE ?) ORDER BY review_count ASC, word ASC LIMIT ?",
            (level, pattern, pattern, limit),
        ).fetchall()
        return [dict(row) for row in rows]


def update_vocab_review(word_id, is_correct):
    intervals = [1, 2, 4, 7, 15]
    today = datetime.now()
    with db_cursor() as conn:
        row = conn.execute("SELECT * FROM vocab_records WHERE id=?", (word_id,)).fetchone()
        if not row:
            return

        mastery = row["mastery_level"]
        review_count = row["review_count"] + 1
        correct_count = row["correct_count"] + (1 if is_correct else 0)

        if is_correct:
            mastery = min(mastery + 1, 5)
            days = intervals[mastery - 1] if mastery <= len(intervals) else 30
        else:
            mastery = max(mastery - 1, 0)
            days = 1

        conn.execute(
            """
            UPDATE vocab_records
            SET mastery_level=?, review_count=?, correct_count=?,
                next_review_date=?, last_review_date=?
            WHERE id=?
            """,
            (mastery, review_count, correct_count,
             (today + timedelta(days=days)).strftime("%Y-%m-%d"),
             today.strftime("%Y-%m-%d"), word_id),
        )


def get_vocab_stats(level):
    today = datetime.now().strftime("%Y-%m-%d")
    with db_cursor() as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN review_count > 0 THEN 1 ELSE 0 END) AS learned,
                SUM(CASE WHEN mastery_level >= 4 THEN 1 ELSE 0 END) AS mastered,
                SUM(CASE WHEN next_review_date <= ? AND mastery_level < 5 THEN 1 ELSE 0 END) AS review_due
            FROM vocab_records WHERE level=?
            """,
            (today, level),
        ).fetchone()
        return {
            "total": row["total"],
            "learned": row["learned"],
            "mastered": row["mastered"],
            "review_due": row["review_due"],
        }


def add_to_wordbook(word, meaning, example=""):
    with db_cursor() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO word_book (word, meaning, example) VALUES (?, ?, ?)",
            (word, meaning, example),
        )


def get_wordbook():
    with db_cursor() as conn:
        rows = conn.execute("SELECT * FROM word_book ORDER BY added_at DESC").fetchall()
        return [dict(row) for row in rows]


def remove_from_wordbook(word_id):
    with db_cursor() as conn:
        conn.execute("DELETE FROM word_book WHERE id=?", (word_id,))


def update_daily_stats(module, count=1):
    today = datetime.now().strftime("%Y-%m-%d")
    # 白名单：模块名 -> 数据库列名（防止 SQL 注入）
    field_map = {
        "vocab_new": "vocab_new",
        "vocab_review": "vocab_review",
        "listen": "listen_minutes",
        "reading": "reading_count",
        "writing": "writing_count",
        "exam": "exam_count",
        "minutes": "total_minutes",
        "words": "words_learned",
    }
    field = field_map.get(module)
    if not field:
        return
    sql = f"UPDATE daily_stats SET {field}={field}+? WHERE date=?"
    with db_cursor() as conn:
        conn.execute("INSERT OR IGNORE INTO daily_stats (date) VALUES (?)", (today,))
        conn.execute(sql, (count, today))


def check_in(duration):
    today = datetime.now().strftime("%Y-%m-%d")
    with db_cursor() as conn:
        conn.execute(
            "INSERT INTO check_in (date, duration) VALUES (?, ?) ON CONFLICT(date) DO UPDATE SET duration=duration+?",
            (today, duration, duration),
        )


def get_check_in_streak():
    with db_cursor() as conn:
        # 只取最近 60 天的打卡记录，避免全表扫描
        cutoff = (datetime.now() - timedelta(days=60)).strftime("%Y-%m-%d")
        rows = conn.execute(
            "SELECT date FROM check_in WHERE date >= ? ORDER BY date DESC",
            (cutoff,),
        ).fetchall()
        streak = 0
        today = datetime.now().date()
        for row in rows:
            check_date = datetime.strptime(row["date"], "%Y-%m-%d").date()
            expected_date = today - timedelta(days=streak)
            if check_date == expected_date:
                streak += 1
            elif check_date < expected_date:
                break
        return streak


def get_weekly_stats():
    week_ago = (datetime.now() - timedelta(days=6)).strftime("%Y-%m-%d")
    with db_cursor() as conn:
        rows = conn.execute(
            "SELECT * FROM daily_stats WHERE date >= ? ORDER BY date ASC",
            (week_ago,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_today_stats():
    today = datetime.now().strftime("%Y-%m-%d")
    with db_cursor() as conn:
        row = conn.execute("SELECT * FROM daily_stats WHERE date=?", (today,)).fetchone()
        if row is None:
            # 仅在首次访问时创建今日记录
            conn.execute("INSERT INTO daily_stats (date) VALUES (?)", (today,))
            row = conn.execute("SELECT * FROM daily_stats WHERE date=?", (today,)).fetchone()
        return dict(row)


def save_listen_record(material_id, score, duration):
    with db_cursor() as conn:
        conn.execute(
            "INSERT INTO listen_records (material_id, score, duration) VALUES (?, ?, ?)",
            (material_id, score, duration),
        )


def save_reading_record(passage_id, score, time_spent):
    with db_cursor() as conn:
        conn.execute(
            "INSERT INTO reading_records (passage_id, score, time_spent) VALUES (?, ?, ?)",
            (passage_id, score, time_spent),
        )


def save_writing_record(prompt_id, word_count):
    with db_cursor() as conn:
        conn.execute(
            "INSERT INTO writing_records (prompt_id, word_count) VALUES (?, ?)",
            (prompt_id, word_count),
        )


def save_exam_record(exam_id, total, listening, reading, writing, time_spent):
    with db_cursor() as conn:
        conn.execute(
            """
            INSERT INTO exam_records
                (exam_id, total_score, listening_score, reading_score, writing_score, time_spent)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (exam_id, total, listening, reading, writing, time_spent),
        )


def get_exam_history(limit=20):
    with db_cursor() as conn:
        rows = conn.execute(
            "SELECT * FROM exam_records ORDER BY completed_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def ensure_initialized():
    """确保数据库已初始化（延迟调用，不在 import 时执行）"""
    global _initialized
    if not _initialized:
        init_database()
        _initialized = True
