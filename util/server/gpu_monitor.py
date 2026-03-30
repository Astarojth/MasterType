# coding: utf-8
"""
GPU 显存监控。

当前通过 nvidia-smi 查询 NVIDIA GPU 显存占用。
如果环境中没有 nvidia-smi，则监控自动失效，不影响识别流程。
"""

from __future__ import annotations

import shutil
import subprocess
import time
from dataclasses import dataclass
from typing import List, Optional

from . import logger


@dataclass
class GPUMemorySnapshot:
    max_ratio: float
    details: List[str]


class GPUMemoryMonitor:
    def __init__(self, threshold: float, min_interval_seconds: float = 2.0):
        self.threshold = threshold
        self.min_interval_seconds = min_interval_seconds
        self._available = shutil.which('nvidia-smi') is not None
        self._warned_unavailable = False
        self._last_check = 0.0
        self._last_snapshot: Optional[GPUMemorySnapshot] = None

    def snapshot(self, force: bool = False) -> Optional[GPUMemorySnapshot]:
        now = time.monotonic()
        if not force and self._last_snapshot is not None:
            if now - self._last_check < self.min_interval_seconds:
                return self._last_snapshot

        self._last_check = now

        if not self._available:
            if not self._warned_unavailable:
                logger.warning("未找到 nvidia-smi，跳过显存阈值监控")
                self._warned_unavailable = True
            return None

        try:
            result = subprocess.run(
                [
                    'nvidia-smi',
                    '--query-gpu=memory.used,memory.total',
                    '--format=csv,noheader,nounits',
                ],
                capture_output=True,
                text=True,
                timeout=3,
                check=True,
            )
        except FileNotFoundError:
            self._available = False
            if not self._warned_unavailable:
                logger.warning("nvidia-smi 不可用，跳过显存阈值监控")
                self._warned_unavailable = True
            return None
        except Exception as exc:
            logger.warning(f"查询显存占用失败，跳过本次检查: {exc}")
            return self._last_snapshot

        max_ratio = 0.0
        details: List[str] = []
        for index, line in enumerate(result.stdout.splitlines(), start=1):
            parts = [part.strip() for part in line.split(',')]
            if len(parts) != 2:
                continue
            try:
                used = float(parts[0])
                total = float(parts[1])
            except ValueError:
                continue
            if total <= 0:
                continue
            ratio = used / total
            max_ratio = max(max_ratio, ratio)
            details.append(f"GPU{index}: {used:.0f}/{total:.0f} MiB ({ratio:.1%})")

        if not details:
            return self._last_snapshot

        self._last_snapshot = GPUMemorySnapshot(max_ratio=max_ratio, details=details)
        return self._last_snapshot

    def is_over_threshold(self, force: bool = False) -> bool:
        snapshot = self.snapshot(force=force)
        return snapshot is not None and snapshot.max_ratio >= self.threshold
