from __future__ import annotations
import logging
import os
import re
from typing import Dict, List, Tuple
from PIL import Image, ImageDraw, ImageFont
from bs4 import BeautifulSoup, NavigableString, Tag

from .config import settings

_ALLOWED_TAGS = {"b", "strong", "i", "u", "span", "br"}
_COLOR_RE = re.compile(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})")
logger = logging.getLogger(__name__)


class RenderResult:
    def __init__(self, image_matrix: List[List[List[int]]], resolved_text: str, sanitized_html: str):
        self.image_matrix = image_matrix
        self.resolved_text = resolved_text
        self.sanitized_html = sanitized_html


class Renderer:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.default_color = settings.default_color
        self.background_color = settings.background_color
        self._fonts: Dict[str, ImageFont.FreeTypeFont | ImageFont.ImageFont] = {
            "compact": self._load_font(settings.font_path, settings.default_font_size),
            "large": self._load_font(settings.font_path, settings.large_font_size),
        }

    def _load_font(self, path: str | None, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        candidate_paths = []
        if path:
            candidate_paths.append(path)
        candidate_paths.extend(
            [
                "DejaVuSans.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
                "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
            ]
        )

        for candidate in candidate_paths:
            try:
                font = ImageFont.truetype(candidate, size=size)
                logger.info("Loaded font '%s' at size %s", candidate, size)
                return font
            except Exception:
                continue

        logger.warning(
            "No scalable font found; falling back to Pillow default font. "
            "Set DMS_FONT_PATH to a .ttf file to enable large text rendering."
        )
        return ImageFont.load_default()

    def sanitize_html(self, html: str) -> Tuple[str, list[Tuple[str, str]]]:
        soup = BeautifulSoup(html, "html.parser")

        for tag in soup.find_all(True):
            if tag.name not in _ALLOWED_TAGS:
                tag.decompose()
                continue
            if tag.name == "span":
                color = self._extract_color(tag.get("style"))
                if color:
                    tag["data-color"] = color
                if "style" in tag.attrs:
                    del tag.attrs["style"]

        sanitized = soup.decode_contents()
        tokens: list[Tuple[str, str]] = []
        self._gather_tokens(soup, self.default_color, tokens)
        return sanitized, tokens

    def _extract_color(self, style: str | None) -> str | None:
        if not style:
            return None
        match = re.search(r"color\s*:\s*(#[0-9a-fA-F]{3,6})", style)
        if match and _COLOR_RE.fullmatch(match.group(1)):
            return match.group(1).lower()
        return None

    def _gather_tokens(self, element, current_color: str, tokens: list[Tuple[str, str]]):
        for child in element.children:
            if isinstance(child, NavigableString):
                text = str(child)
                if text:
                    tokens.append((text, current_color))
            elif isinstance(child, Tag):
                if child.name == "br":
                    tokens.append(("\n", current_color))
                    continue
                color = child.get("data-color", current_color)
                self._gather_tokens(child, color, tokens)

    def render(self, html: str, plain_text: str, layout: str = "compact") -> RenderResult:
        sanitized_html, tokens = self.sanitize_html(html)
        # fallback to plain text if tokens empty
        if not tokens:
            tokens = [(plain_text, self.default_color)]
        font = self._fonts.get(layout, self._fonts["compact"])
        if layout == "large":
            lines = [self._fit_single_line(tokens, font)]
        else:
            lines = self._wrap_tokens(tokens, font)
        image = Image.new("RGB", (self.width, self.height), self.background_color)
        draw = ImageDraw.Draw(image)
        line_height = self._line_height(font)
        max_lines = max(1, self.height // line_height)
        for idx, segments in enumerate(lines[:max_lines]):
            if layout == "large":
                y = max(0, (self.height - line_height) // 2)
                x = self._centered_x(draw, segments, font)
            else:
                y = idx * line_height
                x = 0
            for segment, color in segments:
                draw.text((x, y), segment, font=font, fill=color)
                x += draw.textlength(segment, font=font)
        image_matrix = self._image_to_matrix(image)
        resolved_text = "\n".join("".join(seg for seg, _ in line) for line in lines[:max_lines])
        return RenderResult(image_matrix=image_matrix, resolved_text=resolved_text, sanitized_html=sanitized_html)

    def _line_height(self, font: ImageFont.FreeTypeFont | ImageFont.ImageFont) -> int:
        bbox = font.getbbox("Ay")
        return bbox[3] - bbox[1]

    def _wrap_tokens(
        self,
        tokens: list[Tuple[str, str]],
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    ) -> list[list[Tuple[str, str]]]:
        lines: list[list[Tuple[str, str]]] = [[]]
        draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
        max_width = self.width
        line_height = self._line_height(font)
        used_height = line_height

        x = 0
        for text, color in tokens:
            parts = re.split(r"(\s+)", text)
            for part in parts:
                if part == "":
                    continue
                if "\n" in part:
                    for ch in part:
                        if ch == "\n":
                            lines.append([])
                            x = 0
                            used_height += line_height
                        else:
                            w = draw.textlength(ch, font=font)
                            if x + w > max_width and lines[-1]:
                                lines.append([])
                                x = 0
                                used_height += line_height
                            lines[-1].append((ch, color))
                            x += w
                    continue
                w = draw.textlength(part, font=font)
                if w > max_width:
                    for ch in part:
                        cw = draw.textlength(ch, font=font)
                        if x + cw > max_width and lines[-1]:
                            lines.append([])
                            x = 0
                            used_height += line_height
                        lines[-1].append((ch, color))
                        x += cw
                    continue
                if x + w > max_width and lines[-1]:
                    lines.append([])
                    x = 0
                    used_height += line_height
                lines[-1].append((part, color))
                x += w
            if used_height >= self.height:
                break
        return lines

    def _fit_single_line(
        self,
        tokens: list[Tuple[str, str]],
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    ) -> list[Tuple[str, str]]:
        draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
        flattened: list[Tuple[str, str]] = []

        for text, color in tokens:
            cleaned = text.replace("\n", " ")
            if cleaned:
                flattened.append((cleaned, color))

        collapsed: list[Tuple[str, str]] = []
        pending_space = False
        for text, color in flattened:
            for ch in text:
                if ch.isspace():
                    pending_space = True
                    continue
                if pending_space and collapsed:
                    collapsed.append((" ", color))
                collapsed.append((ch, color))
                pending_space = False

        single_line: list[Tuple[str, str]] = []
        width_used = 0.0
        for segment, color in collapsed:
            segment_width = draw.textlength(segment, font=font)
            if width_used + segment_width > self.width:
                break
            single_line.append((segment, color))
            width_used += segment_width
        return single_line

    def _centered_x(
        self,
        draw: ImageDraw.ImageDraw,
        segments: list[Tuple[str, str]],
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    ) -> int:
        total_width = sum(draw.textlength(segment, font=font) for segment, _ in segments)
        return max(0, int((self.width - total_width) // 2))

    def _image_to_matrix(self, image: Image.Image) -> List[List[List[int]]]:
        pixels = image.convert("RGB").load()
        width, height = image.size
        matrix: List[List[List[int]]] = []
        for y in range(height):
            row: List[List[int]] = []
            for x in range(width):
                row.append(list(pixels[x, y]))
            matrix.append(row)
        return matrix
