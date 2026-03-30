# coding: utf-8
"""
剪贴板工具模块

提供统一的剪贴板操作接口，包括：
1. 安全读取剪贴板（支持多种编码）
2. 安全写入剪贴板
3. 剪贴板保存/恢复上下文管理器
4. 粘贴文本（模拟 Ctrl+V）
"""
import asyncio
import ctypes
import platform
from contextlib import contextmanager
import pyclip
from pynput import keyboard
from config_client import ClientConfig as Config
from util.tools.window_detector import get_active_window_info, is_likely_browser, is_likely_editor
from . import logger


# 支持的编码列表
CLIPBOARD_ENCODINGS = ['utf-8', 'gbk', 'utf-16', 'latin1']


class RECT(ctypes.Structure):
    _fields_ = [
        ('left', ctypes.c_long),
        ('top', ctypes.c_long),
        ('right', ctypes.c_long),
        ('bottom', ctypes.c_long),
    ]


class GUITHREADINFO(ctypes.Structure):
    _fields_ = [
        ('cbSize', ctypes.c_ulong),
        ('flags', ctypes.c_ulong),
        ('hwndActive', ctypes.c_void_p),
        ('hwndFocus', ctypes.c_void_p),
        ('hwndCapture', ctypes.c_void_p),
        ('hwndMenuOwner', ctypes.c_void_p),
        ('hwndMoveSize', ctypes.c_void_p),
        ('hwndCaret', ctypes.c_void_p),
        ('rcCaret', RECT),
    ]


def safe_paste() -> str:
    """
    安全地从剪贴板读取并解码文本

    尝试多种编码方式，确保能够正确读取

    Returns:
        解码后的文本字符串，失败返回空字符串
    """
    try:
        clipboard_data = pyclip.paste()

        if clipboard_data is None:
            return ""

        if isinstance(clipboard_data, str):
            return clipboard_data

        # 尝试多种编码方式
        for encoding in CLIPBOARD_ENCODINGS:
            try:
                return clipboard_data.decode(encoding)
            except (UnicodeDecodeError, AttributeError):
                continue

        # 如果所有编码都失败，返回空字符串
        logger.debug(f"剪贴板解码失败，尝试了编码: {CLIPBOARD_ENCODINGS}")
        return ""

    except Exception as e:
        logger.warning(f"剪贴板读取失败: {e}")
        return ""


def safe_copy(content: str) -> bool:
    """
    安全地复制内容到剪贴板

    Args:
        content: 要复制的内容

    Returns:
        是否成功
    """
    if not content:
        return False

    try:
        pyclip.copy(content)
        logger.debug(f"剪贴板写入成功，长度: {len(content)}")
        return True
    except Exception as e:
        logger.warning(f"剪贴板写入失败: {e}")
        return False


def copy_to_clipboard(content: str):
    """
    复制内容到剪贴板（兼容旧 API）

    Args:
        content: 要复制的内容
    """
    safe_copy(content)


def _get_restore_mode() -> str:
    mode = getattr(Config, 'restore_clip_mode', 'always')
    if isinstance(mode, str):
        mode = mode.lower().strip()
    if mode not in ('always', 'on_success', 'never'):
        mode = 'always'
    return mode


def _get_class_name(hwnd: int) -> str:
    if not hwnd:
        return ''

    try:
        buffer = ctypes.create_unicode_buffer(256)
        ctypes.windll.user32.GetClassNameW(ctypes.c_void_p(hwnd), buffer, len(buffer))
        return buffer.value or ''
    except Exception:
        return ''


def _has_probable_text_caret_windows() -> bool:
    """
    检测当前前台线程是否处于可输入文本的状态。

    启发式：
    - 能拿到 hwndCaret，基本可视为存在闪烁插入点
    - 或者当前 focus 落在常见文本输入控件类上
    """
    try:
        user32 = ctypes.windll.user32
        hwnd_foreground = user32.GetForegroundWindow()
        if not hwnd_foreground:
            return False

        thread_id = user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd_foreground), None)
        if not thread_id:
            return False

        info = GUITHREADINFO(cbSize=ctypes.sizeof(GUITHREADINFO))
        if not user32.GetGUIThreadInfo(thread_id, ctypes.byref(info)):
            return False

        if info.hwndCaret:
            return True

        focus_class = _get_class_name(info.hwndFocus).lower()
        editable_classes = (
            'edit',
            'richedit',
            'richedit20w',
            'richedit50w',
            'scintilla',
            'chrome_renderwidgethosthwnd',
            'mozilla',
        )
        if any(token in focus_class for token in editable_classes):
            return True

        return _is_likely_text_target_window(get_active_window_info())
    except Exception as exc:
        logger.debug(f"检测文本插入点失败: {exc}")
        return _is_likely_text_target_window(get_active_window_info())


def _is_likely_text_target_window(window_info: dict) -> bool:
    """
    当系统级 caret 检测不稳定时，使用窗口信息做保守的可输入目标判断。
    """
    if not window_info:
        return False

    if is_likely_editor(window_info) or is_likely_browser(window_info):
        return True

    title = window_info.get('title', '').lower()
    class_name = window_info.get('class_name', '').lower()
    process_name = window_info.get('process_name', '').lower()
    app_name = window_info.get('app_name', '').lower()
    combined = ' '.join(part for part in (title, class_name, process_name, app_name) if part)

    likely_input_targets = (
        'wechat',
        'weixin',
        'qq',
        'telegram',
        'discord',
        'slack',
        'notion',
        'obsidian',
        'windowsterminal',
        'terminal',
        'powershell',
        'cmd',
        'wezterm',
        'alacritty',
        'warp',
        'cursor',
        'code',
        'sublime',
        'notepad',
        'word',
    )

    return any(token in combined for token in likely_input_targets)


def should_restore_clipboard_after_paste() -> bool:
    """
    根据配置和当前输入状态决定是否恢复剪贴板。
    """
    if not Config.restore_clip:
        return False

    mode = _get_restore_mode()
    if mode == 'never':
        return False
    if mode == 'always':
        return True

    if platform.system() == 'Windows':
        return _has_probable_text_caret_windows()

    # 其它平台缺少统一可靠的插入点检测，保守退回总是恢复。
    return True


@contextmanager
def save_and_restore_clipboard():
    """
    剪贴板保存/恢复上下文管理器

    用法:
        with save_and_restore_clipboard():
            # 在这里操作剪贴板
            pyclip.copy("临时内容")
        # 退出后剪贴板恢复原内容
    """
    original = safe_paste()
    try:
        yield
    finally:
        if original:
            pyclip.copy(original)
            logger.debug("剪贴板已恢复")


async def paste_text(text: str, restore_clipboard: bool = True):
    """
    通过模拟 Ctrl+V 粘贴文本

    Args:
        text: 要粘贴的文本
        restore_clipboard: 粘贴后是否恢复原剪贴板内容
    """
    # 记录粘贴前目标窗口状态，用于判断是否应在成功输入后恢复原剪贴板。
    should_restore = restore_clipboard and should_restore_clipboard_after_paste()

    # 保存剪切板
    original = ''
    original_captured = False
    if restore_clipboard:
        try:
            original = safe_paste()
            original_captured = True
        except Exception:
            pass

    # 复制要粘贴的文本
    pyclip.copy(text)
    logger.debug(f"已复制文本到剪贴板，长度: {len(text)}")

    # 粘贴结果（使用 pynput 模拟 Ctrl+V）
    controller = keyboard.Controller()
    if platform.system() == 'Darwin':
        # macOS: Command+V
        with controller.pressed(keyboard.Key.cmd):
            controller.tap('v')
    else:
        # Windows/Linux: Ctrl+V
        with controller.pressed(keyboard.Key.ctrl):
            controller.tap('v')
    
    logger.debug("已发送粘贴命令 (Ctrl+V)")

    # 还原剪贴板
    if should_restore and original_captured:
        await asyncio.sleep(0.1)
        pyclip.copy(original)
        logger.debug("剪贴板已恢复")
    elif restore_clipboard and not should_restore:
        logger.debug("未检测到可靠的文本输入插入点，保留识别结果在剪贴板")
