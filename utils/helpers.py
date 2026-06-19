"""Shared helper functions."""

import json
import os
from datetime import datetime

from config import DATA_DIR


def load_json(filename):
    filepath = os.path.join(DATA_DIR, filename)
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_json(filename, data):
    os.makedirs(DATA_DIR, exist_ok=True)
    filepath = os.path.join(DATA_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def format_duration(seconds):
    seconds = int(seconds)
    if seconds < 60:
        return f"{seconds}秒"
    if seconds < 3600:
        return f"{seconds // 60}分{seconds % 60}秒"
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    return f"{hours}小时{minutes}分"


def get_today():
    return datetime.now().strftime("%Y-%m-%d")


def calculate_progress(current, total):
    if total <= 0:
        return 0
    return min(round(current / total * 100, 1), 100)


def get_mastery_label(level):
    labels = {
        0: "未学习",
        1: "初识",
        2: "了解",
        3: "熟悉",
        4: "掌握",
        5: "精通",
    }
    return labels.get(level, "未知")


def get_mastery_color(level):
    colors = {
        0: "#737373",
        1: "#c2410c",
        2: "#ca8a04",
        3: "#2563eb",
        4: "#16a34a",
        5: "#0f766e",
    }
    return colors.get(level, "#737373")
