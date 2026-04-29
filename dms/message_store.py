from __future__ import annotations
from threading import Lock
from typing import List, Optional


class MessageStore:
    """Thread-safe in-memory store for current sign state."""

    def __init__(self, width: int, height: int):
        self._lock = Lock()
        self._text: str = ""
        self._html: str = ""
        self._layout: str = "compact"
        self._image: List[List[List[int]]] = self._empty_image(width, height)

    @staticmethod
    def _empty_image(width: int, height: int) -> List[List[List[int]]]:
        return [[[0, 0, 0] for _ in range(width)] for _ in range(height)]

    def get_text(self) -> str:
        with self._lock:
            return self._text

    def get_html(self) -> str:
        with self._lock:
            return self._html

    def get_image(self) -> List[List[List[int]]]:
        with self._lock:
            # shallow copy to avoid accidental mutation
            return [row[:] for row in self._image]

    def get_layout(self) -> str:
        with self._lock:
            return self._layout

    def update(self, text: str, html: str, image: List[List[List[int]]], layout: str = "compact"):
        with self._lock:
            self._text = text
            self._html = html
            self._layout = layout
            self._image = image
