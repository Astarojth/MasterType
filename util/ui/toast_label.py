"""
Toast Label 窗口模块

基于 Label 组件的浮动消息窗口，适合普通提示消息。
"""
import logging
import os
import tkinter as tk
from tkinter import font
from typing import Optional, Callable, Union

from .toast_base import (
    ToastWindowBase,
    add_zero_width_for_chinese,
)
from .toast_constants import (
    DEFAULT_FONT_FAMILY,
    DEFAULT_PADDING_X,
    DEFAULT_PADDING_Y,
    MIN_WINDOW_HEIGHT,
    LABEL_HEIGHT_PADDING,
)
from .toast_logger import get_toast_logger

# 配置日志（智能检测主程序配置）
logger = get_toast_logger(__name__)


class ToastWindowLabel(ToastWindowBase):
    """基于 Label 组件的浮动消息窗口
    
    适合普通提示消息，支持简单的文本更新。
    
    Features:
        - 简单高效的文本显示
        - 自动换行（使用 wraplength）
        - 支持 Markdown 渲染
    """

    def __init__(
        self,
        parent_root: tk.Tk,
        text: str,
        font_size: int = 14,
        font_family: str = '',
        bg: str = '#075077',
        fg: str = 'white',
        duration: int = 3000,
        initial_width: Union[float, int] = 400,
        initial_height: int = 0,
        streaming: bool = False,
        stop_callback: Optional[Callable[[], None]] = None,
        markdown: bool = False,
        editable: bool = False,
        icon_path: str = '',
        secondary_text: str = '',
        position_y_ratio: float = 0.5,
        border_color: str = '',
        compact: bool = False,
        border_width: int = 3,
        max_width: Union[float, int] = 0,
        max_lines: int = 0,
    ) -> None:
        """创建基于 Label 组件的浮动消息窗口
        
        Args:
            parent_root: 父窗口（Tk 主窗口）
            text: 初始文本内容
            font_size: 字体大小（像素）
            font_family: 字体名称，空字符串使用默认字体
            bg: 背景颜色
            fg: 前景色（文字颜色）
            duration: 自动关闭时长（毫秒）
            initial_width: 初始宽度，0-1 为屏幕比例，>1 为像素值
            initial_height: 初始高度，0 表示自动计算
            streaming: 是否为流式输出模式
            stop_callback: 窗口关闭时的回调函数
            markdown: 是否启用 Markdown 渲染
            editable: Markdown 渲染后是否允许编辑
        """
        # 初始化基类
        super().__init__(
            parent_root, text, font_size, font_family, bg, fg,
            duration, initial_width, initial_height, streaming,
            stop_callback, markdown, editable
        )

        self.position_y_ratio = position_y_ratio
        self.secondary_text = secondary_text
        self.border_color = border_color or bg
        self.icon_path = icon_path
        self.compact = compact
        self.border_width = border_width
        self.max_width = self._resolve_width_value(max_width) if max_width else self._calculate_actual_width()
        self.max_lines = max_lines
        self.icon_image = None
        self.secondary_label = None
        self.anchor_center_x: Optional[int] = None
        self.anchor_top_y: Optional[int] = None

        # 计算实际宽度
        actual_width = self._calculate_actual_width()

        # 用于增量插入
        self.last_char_count = 0

        # 处理文本：在中文字符后添加零宽空格
        processed_text = add_zero_width_for_chinese(text) if text else text

        # 如果未指定字体，使用默认字体
        font_name = font_family if font_family else DEFAULT_FONT_FAMILY
        self._use_card_layout = bool(icon_path or secondary_text or border_color)

        if self._use_card_layout:
            self._build_card_layout(
                processed_text=processed_text,
                font_name=font_name,
                font_size=font_size,
                fg=fg,
                bg=bg,
                actual_width=actual_width,
            )
        else:
            # 创建文字标签
            self.label = tk.Label(
                self.window,
                text=processed_text,
                font=(font_name, font_size),
                fg=fg,
                bg=bg,
                justify=tk.LEFT,
                wraplength=max(actual_width - (DEFAULT_PADDING_X * 2), 120),
                anchor='nw'
            )

            # 使用 fill=BOTH 和 expand=True 填充窗口
            self.label.pack(
                side=tk.TOP,
                fill=tk.BOTH,
                expand=True,
                padx=DEFAULT_PADDING_X,
                pady=DEFAULT_PADDING_Y
            )

        # 初始化字符计数
        if text:
            self.last_char_count = len(text)

        # 强制更新布局
        self.window.update_idletasks()

        # 设置初始窗口位置
        self._set_window_position(initial=True)
        
        # 如果是非流式模式且启用了 Markdown，立即转换
        if not streaming and markdown:
            self.window.update()
            self._switch_to_markdown()

    def _build_card_layout(
        self,
        processed_text: str,
        font_name: str,
        font_size: int,
        fg: str,
        bg: str,
        actual_width: int,
    ) -> None:
        """构建偏卡片式的标签布局。"""
        self.window.configure(bg=self.border_color)

        self.card = tk.Frame(self.window, bg=bg, highlightthickness=0, bd=0)
        card_pad = self.border_width
        self.card.pack(fill=tk.BOTH, expand=True, padx=card_pad, pady=card_pad)

        content = tk.Frame(self.card, bg=bg)
        content.pack(
            fill=tk.BOTH,
            expand=True,
            padx=4 if self.compact else 16,
            pady=3 if self.compact else 14,
        )

        icon_frame = tk.Frame(content, bg=bg)
        icon_frame.pack(side=tk.LEFT, anchor='n', padx=(0, 3 if self.compact else 14))

        bubble_size = 16 if self.compact else 64

        bubble = tk.Frame(
            icon_frame,
            width=bubble_size,
            height=bubble_size,
            bg=self.border_color,
            highlightthickness=0,
            bd=0,
        )
        bubble.pack(side=tk.TOP)
        bubble.pack_propagate(False)

        self._attach_icon(bubble)

        text_frame = tk.Frame(content, bg=bg)
        text_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        title_font = font.Font(family=font_name, size=font_size, weight='bold')
        text_wrap = max(actual_width - (52 if self.compact else 150), 72 if self.compact else 140)
        self.label = tk.Label(
            text_frame,
            text=processed_text,
            font=title_font,
            fg=fg,
            bg=bg,
            justify=tk.LEFT,
            wraplength=text_wrap,
            anchor='w'
        )
        self.label.pack(side=tk.TOP, fill=tk.X, anchor='w')

        if self.secondary_text:
            self.secondary_label = tk.Label(
                text_frame,
                text=self.secondary_text,
                font=(font_name, max(font_size - 3, 10)),
                fg="#6C7280",
                bg=bg,
                justify=tk.LEFT,
                wraplength=text_wrap,
                anchor='w'
            )
            self.secondary_label.pack(side=tk.TOP, fill=tk.X, anchor='w', pady=(6, 0))

    def _attach_icon(self, parent: tk.Frame) -> None:
        """尽量加载 PNG 图标，失败则回退到文字图标。"""
        if self.icon_path and os.path.exists(self.icon_path):
            try:
                from PIL import Image, ImageTk

                icon_size = 10 if self.compact else 44
                pad = 3 if self.compact else 10
                image = Image.open(self.icon_path).convert("RGBA").resize((icon_size, icon_size), Image.Resampling.LANCZOS)
                self.icon_image = ImageTk.PhotoImage(image)
                tk.Label(parent, image=self.icon_image, bg=self.border_color, bd=0).pack(
                    fill=tk.BOTH, expand=True, padx=pad, pady=pad
                )
                return
            except Exception as e:
                logger.debug(f"加载 Toast 图标失败，回退到文本图标: {e}")

        tk.Label(
            parent,
            text="●",
            font=(DEFAULT_FONT_FAMILY, 12 if self.compact else 24, 'bold'),
            fg="white",
            bg=self.border_color,
        ).pack(fill=tk.BOTH, expand=True)

    def _set_window_position(self, initial: bool = False) -> None:
        """设置窗口位置
        
        Args:
            initial: 是否为初始位置（屏幕中央，单行高度）
        """
        try:
            screen_width = self.window.winfo_screenwidth()
            screen_height = self.window.winfo_screenheight()

            # 计算初始宽度
            calculated_width = self._calculate_actual_width()

            # 获取 Label 的理想高度
            base_padding = 8 if self.compact else LABEL_HEIGHT_PADDING
            needed_h = self.label.winfo_reqheight() + base_padding
            if self.secondary_label is not None:
                needed_h += self.secondary_label.winfo_reqheight() + 10
            if self._use_card_layout:
                needed_h = max(needed_h, 36 if self.compact else 96)

            # 如果设置了初始高度，使用较大值
            if self.initial_height > 0:
                window_height = max(self.initial_height, needed_h)
            else:
                window_height = needed_h

            # 紧凑模式允许更矮的状态条
            min_height = 36 if self.compact else MIN_WINDOW_HEIGHT
            window_height = max(window_height, min_height)
            window_width = calculated_width

            if initial:
                # 初始位置：水平居中，垂直位置按比例下移
                x = (screen_width - window_width) // 2
                center_y = int(screen_height * self.position_y_ratio)
                y = max(0, min(screen_height - window_height, center_y - window_height // 2))
                self.anchor_center_x = x + window_width // 2
                self.anchor_top_y = y
            else:
                # 流式预览保持水平居中、从顶部向下扩展
                if self.anchor_center_x is not None and self.anchor_top_y is not None:
                    x = self.anchor_center_x - window_width // 2
                    y = self.anchor_top_y
                else:
                    x = self.window.winfo_x()
                    y = self.window.winfo_y()

            self.window.geometry(f'{window_width}x{window_height}+{x}+{y}')
        except tk.TclError as e:
            logger.warning(f"设置窗口位置失败: {e}")

    def update_text(self, new_text: str) -> None:
        """更新文本内容
        
        Label 不支持增量插入，每次更新都会替换全部文本。
        
        Args:
            new_text: 新的完整文本内容
        """
        if not self.streaming:
            return

        current_char_count = len(new_text)
        self.full_text = new_text

        try:
            current_w = self.window.winfo_width()
            target_w = current_w
            display_text = new_text

            if self.compact:
                raw_font = self.label.cget('font')
                label_font = font.Font(font=raw_font)
                text_width = label_font.measure(new_text or " ")
                desired_w = text_width + 52
                min_width = self._resolve_width_value(self.initial_width)
                target_w = min(max(min_width, desired_w), int(self.max_width))
                wrap_px = max(target_w - 52, 72)
                self.label.config(wraplength=wrap_px)
                if self.max_lines > 0:
                    wrapped_lines = self._wrap_text_by_pixels(new_text, label_font, wrap_px)
                    display_text = "\n".join(wrapped_lines[-self.max_lines:])

            processed_text = add_zero_width_for_chinese(display_text)

            self.label.config(text=processed_text)

            self.window.update_idletasks()

            base_padding = 8 if self.compact else LABEL_HEIGHT_PADDING
            needed_h = self.label.winfo_reqheight() + base_padding
            if self.secondary_label is not None:
                needed_h += self.secondary_label.winfo_reqheight() + 10
            needed_h = max(needed_h, 36 if self.compact else MIN_WINDOW_HEIGHT)

            target_h = max(self.window.winfo_height(), int(needed_h))
            self.window.geometry(f"{target_w}x{target_h}")
            self._set_window_position(initial=False)

            self.last_char_count = current_char_count
        except tk.TclError:
            self.streaming = False

    def _wrap_text_by_pixels(self, text: str, label_font: font.Font, max_px: int) -> list[str]:
        """按像素宽度将文本包装成多行。"""
        if max_px <= 0:
            return [text]

        lines: list[str] = []
        for paragraph in text.splitlines() or [""]:
            if not paragraph:
                lines.append("")
                continue

            current = ""
            for char in paragraph:
                candidate = current + char
                if current and label_font.measure(candidate) > max_px:
                    lines.append(current)
                    current = char
                else:
                    current = candidate
            if current:
                lines.append(current)

        return lines or [text]

    def _destroy_content_widget(self) -> None:
        """销毁 Label 组件"""
        if hasattr(self, 'label'):
            try:
                self.label.destroy()
            except tk.TclError:
                pass
