"""Sovereign Depth — Builder-UPT's native Tk/ttk product adapter."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

THEME_NAME = "Sovereign Depth"
TOKENS = {
    "canvas": "#0B1017", "surface": "#151F2B", "raised": "#233143",
    "elevated": "#2C3D52", "border": "#3D5065", "text": "#F3F7FB",
    "secondary": "#D7E2EF", "muted": "#A6B6C6", "disabled": "#7B8B9D",
    "accent": "#71A8F8", "accent_hover": "#9BC3FA", "accent_ink": "#101824",
    "success": "#71D3A0", "warning": "#F0C56D", "danger": "#FF7D82",
    "info": "#8CBDEB",
}


def sovereign_palette() -> dict[str, str]:
    """Return an independent copy of the semantic palette."""
    return dict(TOKENS)


def apply_sovereign_theme(
    root: tk.Misc,
    *,
    density: str = "comfortable",
) -> ttk.Style:
    """Apply Builder-UPT's cobalt/amber surface system to the existing workbench."""
    if density not in {"comfortable", "compact"}:
        raise ValueError("invalid density")

    c = TOKENS
    row = 34 if density == "comfortable" else 28
    pad = 8 if density == "comfortable" else 5
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    try:
        root.configure(background=c["canvas"])
        root.option_add("*tearOff", False)
        root.option_add("*Text.background", c["surface"])
        root.option_add("*Text.foreground", c["text"])
        root.option_add("*Text.insertBackground", c["accent"])
        root.option_add("*Text.selectBackground", "#314763")
        root.option_add("*Text.selectForeground", "#FFFFFF")
    except tk.TclError:
        pass

    style.configure(".", background=c["canvas"], foreground=c["text"],
                    font=("Segoe UI", 10), borderwidth=0)
    style.configure("TFrame", background=c["canvas"])
    style.configure("Sovereign.Surface.TFrame", background=c["surface"],
                    relief="solid", borderwidth=1)
    style.configure("Panel.TFrame", background=c["surface"],
                    relief="solid", borderwidth=1)
    style.configure("Sovereign.Depth.TFrame", background=c["raised"],
                    relief="solid", borderwidth=1)
    style.configure("Sovereign.Floating.TFrame", background=c["elevated"],
                    relief="ridge", borderwidth=1)

    style.configure("TLabel", background=c["canvas"], foreground=c["text"])
    style.configure("Sovereign.Muted.TLabel", background=c["surface"], foreground=c["muted"])
    style.configure("Sovereign.Eyebrow.TLabel", background=c["surface"], foreground=c["info"],
                    font=("Segoe UI", 8, "bold"))
    style.configure("Sovereign.Title.TLabel", background=c["canvas"], foreground=c["text"],
                    font=("Segoe UI Variable", 21, "bold"))
    style.configure("Sovereign.Metric.TLabel", background=c["surface"], foreground=c["accent"],
                    font=("Cascadia Mono", 20, "bold"))

    style.configure("TButton", background=c["raised"], foreground=c["text"],
                    padding=(14, pad), borderwidth=1, relief="flat",
                    bordercolor=c["border"], focusthickness=2, focuscolor=c["accent"])
    style.map("TButton", background=[("active", c["elevated"]), ("disabled", c["surface"])],
              foreground=[("disabled", c["disabled"]), ("active", c["text"])])
    style.configure("Sovereign.Primary.TButton", background=c["accent"],
                    foreground=c["accent_ink"], padding=(16, pad),
                    font=("Segoe UI Semibold", 10))
    style.map("Sovereign.Primary.TButton",
              background=[("active", c["accent_hover"]), ("disabled", c["raised"])],
              foreground=[("disabled", c["muted"])])
    style.configure("Accent.TButton", background=c["accent"], foreground=c["accent_ink"],
                    padding=(16, pad), font=("Segoe UI Semibold", 10), borderwidth=0)
    style.map("Accent.TButton", background=[("active", c["accent_hover"]), ("disabled", c["raised"])])
    style.configure("Sovereign.Quiet.TButton", background=c["raised"], foreground=c["text"],
                    padding=(13, pad), bordercolor=c["border"])
    style.map("Sovereign.Quiet.TButton", background=[("active", c["elevated"])])

    style.configure("TEntry", fieldbackground=c["surface"], foreground=c["text"],
                    insertcolor=c["accent"], bordercolor=c["border"], padding=8)
    style.configure("TCombobox", fieldbackground=c["surface"], foreground=c["text"],
                    background=c["raised"], arrowcolor=c["accent"], padding=7)
    style.map("TCombobox", fieldbackground=[("readonly", c["surface"])],
              foreground=[("readonly", c["text"])])

    style.configure("Treeview", background=c["surface"], fieldbackground=c["surface"],
                    foreground=c["text"], rowheight=row, borderwidth=0)
    style.configure("Treeview.Heading", background=c["raised"], foreground=c["muted"],
                    font=("Segoe UI Semibold", 9), relief="flat", padding=(10, pad))
    style.map("Treeview", background=[("selected", "#314763")],
              foreground=[("selected", "#FFFFFF")])
    style.configure("TNotebook", background=c["canvas"], borderwidth=0)
    style.configure("TNotebook.Tab", background=c["raised"], foreground=c["secondary"],
                    padding=(14, pad))
    style.map("TNotebook.Tab", background=[("selected", c["surface"]), ("active", c["elevated"])],
              foreground=[("selected", c["accent"]), ("active", c["text"])])
    style.configure("TProgressbar", troughcolor=c["raised"], background=c["accent"],
                    bordercolor=c["border"], thickness=8)
    style.configure("TScrollbar", background=c["raised"], troughcolor=c["canvas"],
                    bordercolor=c["canvas"], arrowcolor=c["muted"])
    return style


__all__ = ["THEME_NAME", "TOKENS", "apply_sovereign_theme", "sovereign_palette"]
