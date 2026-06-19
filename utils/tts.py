"""Text-to-speech helpers for word pronunciation."""

import re
import subprocess
import threading

try:
    import pyttsx3
    HAS_PYTTSX3 = True
except ImportError:
    HAS_PYTTSX3 = False

from config import TTS_RATE, TTS_VOLUME


class TTSEngine:
    """TTS 引擎单例，延迟初始化，避免重复创建"""

    def __init__(self):
        self._engine = None
        self._initialized = False
        self._lock = threading.Lock()

    def _ensure_init(self):
        """延迟初始化：首次调用时才创建引擎"""
        if self._initialized:
            return
        with self._lock:
            if self._initialized:
                return
            self._initialized = True
            if not HAS_PYTTSX3:
                return
            try:
                self._engine = pyttsx3.init()
                voices = self._engine.getProperty("voices")
                for voice in voices:
                    voice_text = f"{voice.id} {voice.name}".lower()
                    if "en" in voice_text or "english" in voice_text:
                        self._engine.setProperty("voice", voice.id)
                        break
                self._engine.setProperty("rate", TTS_RATE)
                self._engine.setProperty("volume", TTS_VOLUME)
            except Exception:
                self._engine = None

    def speak(self, text):
        self._ensure_init()
        thread = threading.Thread(target=self._speak_sync, args=(text,), daemon=True)
        thread.start()

    def _speak_sync(self, text):
        if self._engine:
            try:
                self._engine.say(text)
                self._engine.runAndWait()
                return
            except Exception:
                pass
        self._speak_with_windows_sapi(text)

    def _speak_with_windows_sapi(self, text):
        # 移除 PowerShell 特殊字符，保留中英文和基本标点
        safe_text = re.sub(r"[`$|;&]", "", text).strip()
        if not safe_text:
            return
        # 转义单引号以防止 PowerShell 注入
        safe_text = safe_text.replace("'", "''")
        # 检测是否包含中文来选择语音
        has_chinese = bool(re.search(r"[一-鿿㐀-䶿]", safe_text))
        voice_hint = ("Chinese", "Adult", 0, "zh-CN") if has_chinese else ("Female", "Adult", 0, "en-US")
        script = (
            "Add-Type -AssemblyName System.Speech; "
            "$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$synth.SelectVoiceByHints('{voice_hint[0]}','Adult',{voice_hint[2]},'{voice_hint[3]}'); "
            f"$synth.Speak('{safe_text}')"
        )
        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-Command", script],
                capture_output=True, timeout=10, check=False,
            )
        except Exception:
            pass

    def set_rate(self, rate):
        self._ensure_init()
        if self._engine:
            self._engine.setProperty("rate", rate)

    def set_volume(self, volume):
        self._ensure_init()
        if self._engine:
            self._engine.setProperty("volume", volume)


_tts_instance = None


def get_tts():
    global _tts_instance
    if _tts_instance is None:
        _tts_instance = TTSEngine()
    return _tts_instance


def speak_word(word):
    get_tts().speak(word)
