"""
音频播放工具 - 使用 pygame 播放听力音频
"""
import threading
import os

try:
    import pygame
    HAS_PYGAME = True
except ImportError:
    HAS_PYGAME = False


class AudioPlayer:
    """音频播放器"""

    def __init__(self):
        self._initialized = False
        self._playing = False
        self._paused = False
        self._current_file = None
        self._duration = 0
        self._position = 0
        self._init_pygame()

    def _init_pygame(self):
        """初始化 pygame mixer"""
        if HAS_PYGAME:
            try:
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=4096)
                self._initialized = True
            except Exception:
                self._initialized = False

    def load(self, filepath):
        """加载音频文件"""
        if not self._initialized or not os.path.exists(filepath):
            return False
        try:
            pygame.mixer.music.load(filepath)
            self._current_file = filepath
            self._playing = False
            self._paused = False
            return True
        except Exception:
            return False

    def play(self):
        """播放"""
        if not self._initialized:
            return False
        try:
            if self._paused:
                pygame.mixer.music.unpause()
                self._paused = False
            else:
                pygame.mixer.music.play()
            self._playing = True
            return True
        except Exception:
            return False

    def pause(self):
        """暂停"""
        if self._initialized and self._playing:
            pygame.mixer.music.pause()
            self._paused = True
            self._playing = False

    def stop(self):
        """停止"""
        if self._initialized:
            pygame.mixer.music.stop()
            self._playing = False
            self._paused = False

    def set_volume(self, volume):
        """设置音量 0.0 ~ 1.0"""
        if self._initialized:
            pygame.mixer.music.set_volume(max(0.0, min(1.0, volume)))

    def is_playing(self):
        """是否正在播放"""
        return self._playing

    def is_paused(self):
        """是否暂停"""
        return self._paused


# 全局播放器实例
_player_instance = None


def get_player():
    """获取全局播放器实例"""
    global _player_instance
    if _player_instance is None:
        _player_instance = AudioPlayer()
    return _player_instance
