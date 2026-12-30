```python
import customtkinter as ctk


class AppTheme:
    # Main palette
    BACKGROUND = "#080F1C"
    SIDEBAR = "#0C1728"
    SURFACE = "#111F33"
    SURFACE_HOVER = "#192B42"

    # Accent colors
    PRIMARY = "#19C6C2"
    PRIMARY_HOVER = "#12A6A3"
    GOLD = "#D8B46A"
    GOLD_LIGHT = "#F0D69A"

    # Text colors
    TEXT = "#F4F7FC"
    TEXT_MUTED = "#91A1B7"
    TEXT_DARK = "#65758B"

    # Status colors
    SUCCESS = "#35C98A"
    WARNING = "#F2B84B"
    DANGER = "#F06A78"
    INFO = "#65A9F7"

    # Borders
    BORDER = "#263950"

    # Typography
    FONT_FAMILY = "Segoe UI"
    FONT_SIZE = 13
    TITLE_SIZE = 27
    SUBTITLE_SIZE = 14

    @staticmethod
    def apply():
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        ctk.set_widget_scaling(1.0)
        ctk.set_window_scaling(1.0)
```
