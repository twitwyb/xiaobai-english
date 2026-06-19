"""应用配置常量"""

import os
import sys

# 路径配置（兼容 PyInstaller 打包环境）
if getattr(sys, 'frozen', False):
    # 打包后：只读资源在 _internal，可写数据在 exe 旁边
    _BUNDLE_DIR = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    BASE_DIR = os.path.dirname(sys.executable)
    _SEED_DIR = os.path.join(_BUNDLE_DIR, "data")
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    _SEED_DIR = os.path.join(BASE_DIR, "data")
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "english_learning.db")


def ensure_data_dir():
    """确保数据目录存在，打包环境下首次运行时复制种子数据"""
    os.makedirs(DATA_DIR, exist_ok=True)
    if getattr(sys, 'frozen', False) and _SEED_DIR != DATA_DIR:
        # 打包环境下，将只读种子数据复制到可写目录
        import shutil
        for sub in ["listening", "reading", "writing", "exam"]:
            src_dir = os.path.join(_SEED_DIR, sub)
            dst_dir = os.path.join(DATA_DIR, sub)
            if os.path.isdir(src_dir) and not os.path.isdir(dst_dir):
                shutil.copytree(src_dir, dst_dir)
        for fname in ["vocab_seed.json"]:
            src = os.path.join(_SEED_DIR, fname)
            dst = os.path.join(DATA_DIR, fname)
            if os.path.isfile(src) and not os.path.isfile(dst):
                shutil.copy2(src, dst)
DATA_LISTENING_DIR = os.path.join(DATA_DIR, "listening")
DATA_READING_DIR = os.path.join(DATA_DIR, "reading")
DATA_WRITING_DIR = os.path.join(DATA_DIR, "writing")
DATA_EXAM_DIR = os.path.join(DATA_DIR, "exam")

# 窗口配置
APP_TITLE = "小白英语学习软件 - 四六级备考"
WINDOW_WIDTH = 1180
WINDOW_HEIGHT = 760
MIN_WIDTH = 980
MIN_HEIGHT = 660
THEME = "cosmo"

# 字体配置
FONT_FAMILY = "Microsoft YaHei UI"
FONT_SEGOE = "Segoe UI"
FONT_NORMAL = (FONT_FAMILY, 10)
FONT_BOLD = (FONT_FAMILY, 10, "bold")
FONT_TITLE = (FONT_FAMILY, 15, "bold")
FONT_HEADER = (FONT_FAMILY, 22, "bold")
FONT_WORD = (FONT_SEGOE, 32, "bold")
FONT_LARGE_NUM = (FONT_SEGOE, 24, "bold")
FONT_TIMER = (FONT_SEGOE, 16, "bold")

# 考试级别
LEVEL_CET4 = "CET4"
LEVEL_CET6 = "CET6"
LEVELS = [LEVEL_CET4, LEVEL_CET6]

# 学习配置
NEW_WORDS_PER_SESSION = 20
REVIEW_WORDS_PER_SESSION = 30
QUIZ_OPTIONS_COUNT = 4
QUIZ_POOL_SIZE = 16

# 复习间隔（天）
REVIEW_INTERVALS = [1, 2, 4, 7, 15]
MAX_MASTERY = 5

# 侧边栏
SIDEBAR_WIDTH = 220
SIDEBAR_PADDING = 16

# 内容区
CONTENT_PADDING = 18

# TTS 配置
TTS_RATE = 145
TTS_VOLUME = 0.9

# 自定义配色方案
COLOR_PRIMARY = "#2563EB"
COLOR_SUCCESS = "#16A34A"
COLOR_WARNING = "#CA8A04"
COLOR_DANGER = "#DC2626"
COLOR_INFO = "#0891B2"
COLOR_BG = "#F1F5F9"
COLOR_CARD_BG = "#FFFFFF"
COLOR_CARD_BORDER = "#E2E8F0"
COLOR_SIDEBAR_BG = "#1E293B"
COLOR_SIDEBAR_ACTIVE = "#334155"
COLOR_TEXT = "#1E293B"
COLOR_TEXT_SEC = "#64748B"
COLOR_DIVIDER = "#E2E8F0"

# 配色映射（bootstyle -> hex）
BOOTSTYLE_COLORS = {
    "primary": COLOR_PRIMARY,
    "success": COLOR_SUCCESS,
    "warning": COLOR_WARNING,
    "danger": COLOR_DANGER,
    "info": COLOR_INFO,
}
