"""Bundled report fonts for preview HTML and PDF export.

Liberation Serif / Sans are OFL-licensed metric-compatible substitutes for
Times New Roman / Arial. Georgia, Cambria, Calibri, and Helvetica map onto
these families so ReportLab and Chromium both embed real Unicode TTFs instead
of the Latin-1 built-in PDF fonts that render dashes as black squares.
"""
from __future__ import annotations

import base64
import logging
from functools import lru_cache
from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

logger = logging.getLogger(__name__)

_FONT_DIR = Path(__file__).resolve().parent.parent / "fonts" / "liberation"

_SERIF_FILES = {
    "regular": "LiberationSerif-Regular.ttf",
    "bold": "LiberationSerif-Bold.ttf",
    "italic": "LiberationSerif-Italic.ttf",
    "bold_italic": "LiberationSerif-BoldItalic.ttf",
}
_SANS_FILES = {
    "regular": "LiberationSans-Regular.ttf",
    "bold": "LiberationSans-Bold.ttf",
    "italic": "LiberationSans-Italic.ttf",
    "bold_italic": "LiberationSans-BoldItalic.ttf",
}

# Format Studio / template names → bundled family
_FAMILY_MAP = {
    "times new roman": "serif",
    "times": "serif",
    "georgia": "serif",
    "cambria": "serif",
    "arial": "sans",
    "helvetica": "sans",
    "calibri": "sans",
}

SERIF_FAMILY = "EventScribeSerif"
SANS_FAMILY = "EventScribeSans"


def _family_key(font_family: str | None) -> str:
    key = (font_family or "Times New Roman").strip().lower()
    return _FAMILY_MAP.get(key, "serif")


def font_files_for(font_family: str | None) -> dict[str, Path]:
    files = _SERIF_FILES if _family_key(font_family) == "serif" else _SANS_FILES
    return {style: _FONT_DIR / name for style, name in files.items()}


def css_family_name(font_family: str | None) -> str:
    return SERIF_FAMILY if _family_key(font_family) == "serif" else SANS_FAMILY


def display_font_name(font_family: str | None) -> str:
    """Keep the Format Studio label for CSS font-family preference lists."""
    return (font_family or "Times New Roman").strip() or "Times New Roman"


@lru_cache(maxsize=1)
def register_reportlab_fonts() -> dict[str, dict[str, str]]:
    """Register Liberation TTFs with ReportLab once. Returns family → style → fontName."""
    registered: dict[str, dict[str, str]] = {"serif": {}, "sans": {}}
    families = {
        "serif": (SERIF_FAMILY, _SERIF_FILES),
        "sans": (SANS_FAMILY, _SANS_FILES),
    }
    for key, (prefix, files) in families.items():
        for style, filename in files.items():
            path = _FONT_DIR / filename
            font_name = f"{prefix}-{style}"
            if not path.exists():
                logger.warning("Missing report font file: %s", path)
                continue
            try:
                if font_name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(font_name, str(path)))
                registered[key][style] = font_name
            except Exception:
                logger.exception("Could not register font %s", path)
        if registered[key]:
            try:
                pdfmetrics.registerFontFamily(
                    prefix,
                    normal=registered[key].get("regular"),
                    bold=registered[key].get("bold"),
                    italic=registered[key].get("italic"),
                    boldItalic=registered[key].get("bold_italic"),
                )
            except Exception:
                logger.exception("Could not register font family %s", prefix)
    return registered


def reportlab_font_names(font_family: str | None) -> dict[str, str]:
    """Return ReportLab font names for regular/bold/italic/bold_italic."""
    registered = register_reportlab_fonts()
    key = _family_key(font_family)
    fonts = registered.get(key) or registered.get("serif") or {}
    if not fonts:
        # Last resort: built-ins (Latin-1 only). Callers should still normalize text.
        serif = key == "serif"
        return {
            "regular": "Times-Roman" if serif else "Helvetica",
            "bold": "Times-Bold" if serif else "Helvetica-Bold",
            "italic": "Times-Italic" if serif else "Helvetica-Oblique",
            "bold_italic": "Times-BoldItalic" if serif else "Helvetica-BoldOblique",
        }
    return {
        "regular": fonts.get("regular") or next(iter(fonts.values())),
        "bold": fonts.get("bold") or fonts.get("regular") or next(iter(fonts.values())),
        "italic": fonts.get("italic") or fonts.get("regular") or next(iter(fonts.values())),
        "bold_italic": fonts.get("bold_italic") or fonts.get("bold") or fonts.get("regular") or next(iter(fonts.values())),
    }


def font_face_css(font_family: str | None, include_sans: bool = True) -> str:
    """CSS @font-face rules with base64 data URLs for Chromium/PDF HTML.

    Embeds the selected body family in all four styles, plus Liberation Sans
    regular/bold for chrome (headers, tables, citations). Keeps the HTML
    payload smaller than embedding every Liberation face twice.
    """
    blocks: list[str] = []
    style_map = {
        "regular": ("normal", "400"),
        "bold": ("normal", "700"),
        "italic": ("italic", "400"),
        "bold_italic": ("italic", "700"),
    }
    body_key = _family_key(font_family)
    embeds: list[tuple[str, dict[str, str], set[str]]] = [
        (
            SERIF_FAMILY if body_key == "serif" else SANS_FAMILY,
            _SERIF_FILES if body_key == "serif" else _SANS_FILES,
            {"regular", "bold", "italic", "bold_italic"},
        )
    ]
    if include_sans:
        embeds.append((SANS_FAMILY, _SANS_FILES, {"regular", "bold"}))
    seen: set[tuple[str, str]] = set()
    for css_name, files, styles in embeds:
        for style in styles:
            filename = files[style]
            marker = (css_name, style)
            if marker in seen:
                continue
            seen.add(marker)
            path = _FONT_DIR / filename
            if not path.exists():
                continue
            font_style, font_weight = style_map[style]
            b64 = base64.b64encode(path.read_bytes()).decode("ascii")
            blocks.append(
                f"""@font-face {{
  font-family: '{css_name}';
  src: url('data:font/ttf;base64,{b64}') format('truetype');
  font-style: {font_style};
  font-weight: {font_weight};
  font-display: swap;
}}"""
            )
    return "\n".join(blocks)


def normalize_pdf_text(text: str) -> str:
    """Keep meaning while mapping rare punctuation that some viewers mishandle.

    Embedded Liberation fonts cover dashes and smart quotes. This only rewrites
    characters that still fail in PDF pipelines (zero-width, private-use, etc.).
    """
    if not text:
        return ""
    replacements = {
        "\u00a0": " ",  # nbsp
        "\u202f": " ",  # narrow nbsp
        "\u2009": " ",  # thin space
        "\u200b": "",  # zero-width space
        "\ufeff": "",  # bom
        "\u2010": "-",  # hyphen
        "\u2011": "-",  # non-breaking hyphen
        "\u2212": "-",  # minus
        "\u00ad": "",  # soft hyphen
    }
    out = text
    for src, dst in replacements.items():
        out = out.replace(src, dst)
    return out
