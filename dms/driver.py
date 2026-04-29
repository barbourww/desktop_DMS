from __future__ import annotations
import logging
from typing import List

try:
    from rgbmatrix import RGBMatrix, RGBMatrixOptions  # type: ignore
except Exception:  # pragma: no cover
    RGBMatrix = None  # type: ignore
    RGBMatrixOptions = None  # type: ignore

logger = logging.getLogger(__name__)


class MatrixDriver:
    def __init__(self, width: int, height: int, brightness: int):
        self.width = width
        self.height = height
        self.brightness = brightness
        self.matrix = None
        self.canvas = None
        if RGBMatrix:
            try:
                opts = RGBMatrixOptions()
                opts.rows = height
                opts.cols = width
                opts.chain_length = 1
                opts.parallel = 1
                opts.brightness = brightness
                opts.hardware_mapping = "adafruit-hat"
                self.matrix = RGBMatrix(options=opts)
                self.canvas = self.matrix.CreateFrameCanvas()
                logger.info("RGBMatrix initialized")
            except Exception as exc:  # pragma: no cover
                logger.warning("RGBMatrix initialization failed: %s", exc)
        else:
            logger.info("RGBMatrix library not available; running in no-op mode")

    def display(self, image_matrix: List[List[List[int]]]):
        if not self.matrix or not self.canvas:
            logger.debug("No hardware; skipping display update")
            return
        if len(image_matrix) != self.height or len(image_matrix[0]) != self.width:
            logger.warning("Image dimensions do not match matrix; skipping display")
            return
        try:
            for y in range(self.height):
                for x in range(self.width):
                    r, g, b = image_matrix[y][x]
                    self.canvas.SetPixel(x, y, r, g, b)
            self.canvas = self.matrix.SwapOnVSync(self.canvas)
        except Exception as exc:  # pragma: no cover
            logger.error("Failed to draw frame: %s", exc)


__all__ = ["MatrixDriver"]
