"""Canonical paths; no filesystem mutation."""
from dataclasses import dataclass
from pathlib import Path
import os

@dataclass(frozen=True, slots=True)
class Paths:
    home: Path
    config: Path
    data: Path
    state: Path
    cache: Path

    @classmethod
    def discover(cls, home=None):
        h = Path(home or Path.home()).absolute()
        def xdg(key, default):
            value = os.environ.get(key) if home is None else None
            return Path(value) if value and Path(value).is_absolute() else h / default
        return cls(h, xdg("XDG_CONFIG_HOME", ".config"), xdg("XDG_DATA_HOME", ".local/share"),
                   xdg("XDG_STATE_HOME", ".local/state"), xdg("XDG_CACHE_HOME", ".cache"))

    @property
    def gui(self):
        return self.home / ".termux/gui"

    @property
    def font_store(self):
        return self.home / ".termux/fonts"

    def exports(self):
        g = self.gui
        return {k: str(v) for k,v in {
            "TERMUX_GUI_HOME":g, "TERMUX_GUI_CONFIG_DIR":g,
            "TERMUX_GUI_APPEARANCE_CONFIG":g/"appearance.toml",
            "TERMUX_GUI_FONT_CONFIG":g/"fonts.toml",
            "TERMUX_GUI_FILETYPES_CONFIG":g/"filetypes.toml",
            "TERMUX_GUI_PALETTES_DIR":g/"palettes",
            "TERMUX_GUI_ICONS_DIR":g/"icons",
            "TERMUX_GUI_FONTS_DIR":g/"fonts",
            "TERMUX_GUI_FONT_STORE_DIR":self.font_store,
            "TERMUX_GUI_CONFIG":g, "TERMUX_GUI_FONTS":g/"fonts",
            "TERMUX_GUI_ICONS":g/"icons", "TERMUX_GUI_COLORPALETTES":g/"palettes",
        }.items()}
