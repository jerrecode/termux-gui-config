"""Public font resource API."""
from ..fonts import resolve_font as resolve, discover_fonts as names, font_report as report, validate_font
__all__=["resolve","names","report","validate_font"]
