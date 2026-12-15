"""语音子包：TTS 合成与流式推送。"""

from app.voice.streaming import stream_audio
from app.voice.tts_client import TTSClient

__all__ = ["TTSClient", "stream_audio"]
