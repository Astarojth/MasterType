# coding: utf-8
"""
录音状态浮窗

复用现有 Toast 基础设施，在客户端录音开始/结束时给出轻量提示。
"""

from __future__ import annotations

import ctypes
from pathlib import Path
from threading import Lock, Timer

from util.client.ui import ToastMessage, ToastMessageManager


ASSET_DIR = Path(__file__).resolve().parents[3] / "assets"
RECORDING_ICON = str(ASSET_DIR / "recording_mic_white.png")
STARTUP_ICON = str(ASSET_DIR / "startup_ready_v3.png")
TOAST_FONT = "Ink Free"
DEFAULT_SCREEN_WIDTH = 1920
TOAST_INITIAL_WIDTH_RATIO = 180 / 3840
TOAST_MAX_WIDTH_RATIO = 0.4
TOAST_FONT_SIZE_RATIO = 20 / 3840
TOAST_FONT_SIZE_MIN = 10
TOAST_FONT_SIZE_MAX = 18
TOAST_MAX_LINES = 5


class RecordingToast:
    """管理录音状态浮窗。"""

    def __init__(self) -> None:
        self._manager = ToastMessageManager()
        self._current_msg_id: str | None = None
        self._lock = Lock()
        self._hide_timer: Timer | None = None

    def show_recording(self) -> None:
        """显示常驻录音中提示。"""
        with self._lock:
            self._cancel_hide_timer_locked()
            self._close_locked()
            self._current_msg_id = self._manager.add_message(self._build_streaming_message("录音中"))

    def show_transcribing(self, text: str = "转写中") -> None:
        """录音结束后保留同一个 toast，继续等待最终结果。"""
        with self._lock:
            self._cancel_hide_timer_locked()
            self._ensure_streaming_toast_locked(text)

    def show_finished(self, text: str = "转写中") -> None:
        """兼容旧接口。"""
        self.show_transcribing(text)

    def show_result(self, text: str, duration_ms: int = 1400) -> None:
        """显示最终文本，短暂停留后自动关闭。"""
        with self._lock:
            preview = (text or "").strip() or "转写完成"
            self._ensure_streaming_toast_locked(preview)
            self._schedule_hide_locked(duration_ms)

    def show_ready(self) -> None:
        """显示客户端启动完成提示。"""
        with self._lock:
            msg = ToastMessage(
                text="系统已就绪",
                font_size=self._get_font_size(),
                font_family=TOAST_FONT,
                bg="#FFF4F1",
                fg="#8F2338",
                duration=1800,
                initial_width=TOAST_INITIAL_WIDTH_RATIO,
                window_type="label",
                markdown=False,
                icon_path=STARTUP_ICON,
                secondary_text="语音输入已准备完成",
                position_y_ratio=0.76,
                border_color="#E65B57",
                compact=True,
                border_width=4,
            )
            self._manager.add_message(msg)

    def hide(self) -> None:
        """仅关闭当前录音提示。"""
        with self._lock:
            self._cancel_hide_timer_locked()
            self._close_locked()

    def update_preview(self, text: str) -> None:
        """实时更新录音预览文本。"""
        with self._lock:
            preview = (text or "").strip() or "录音中"
            self._ensure_streaming_toast_locked(preview)

    def _build_streaming_message(self, text: str) -> ToastMessage:
        return ToastMessage(
            text=text,
            font_size=self._get_font_size(),
            font_family=TOAST_FONT,
            bg="#EEF2F6",
            fg="#205B96",
            duration=60 * 60 * 1000,
            initial_width=TOAST_INITIAL_WIDTH_RATIO,
            max_width=TOAST_MAX_WIDTH_RATIO,
            max_lines=TOAST_MAX_LINES,
            streaming=True,
            window_type="label",
            markdown=False,
            icon_path=RECORDING_ICON,
            secondary_text="",
            position_y_ratio=0.76,
            border_color="#4A9EFF",
            compact=True,
            border_width=2,
        )

    def _ensure_streaming_toast_locked(self, text: str) -> None:
        if not self._current_msg_id:
            self._current_msg_id = self._manager.add_message(self._build_streaming_message(text))
            return
        self._manager.update_toast(self._current_msg_id, text)

    def _schedule_hide_locked(self, duration_ms: int) -> None:
        self._cancel_hide_timer_locked()
        self._hide_timer = Timer(duration_ms / 1000, self.hide)
        self._hide_timer.daemon = True
        self._hide_timer.start()

    def _cancel_hide_timer_locked(self) -> None:
        if self._hide_timer is not None:
            self._hide_timer.cancel()
            self._hide_timer = None

    def _get_screen_width(self) -> int:
        root = getattr(self._manager, "root", None)
        if root is not None:
            try:
                width = root.winfo_screenwidth()
                if width > 0:
                    return width
            except Exception:
                pass

        try:
            width = ctypes.windll.user32.GetSystemMetrics(0)
            if width > 0:
                return width
        except (AttributeError, OSError):
            pass

        return DEFAULT_SCREEN_WIDTH

    def _get_font_size(self) -> int:
        screen_width = self._get_screen_width()
        font_size = round(screen_width * TOAST_FONT_SIZE_RATIO)
        return max(TOAST_FONT_SIZE_MIN, min(TOAST_FONT_SIZE_MAX, font_size))

    def _close_locked(self) -> None:
        if self._current_msg_id:
            self._manager.close_toast(self._current_msg_id)
            self._current_msg_id = None


_recording_toast: RecordingToast | None = None


def get_recording_toast() -> RecordingToast:
    global _recording_toast
    if _recording_toast is None:
        _recording_toast = RecordingToast()
    return _recording_toast
