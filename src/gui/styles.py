"""Slate-Amber TTK precision theme and typography definitions for the Studio UI."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

# Color Palette — Slate-Amber Precision Theme
COLOR_SLATE_HEADER = "#0F172A"
COLOR_SLATE_SURFACE = "#1E293B"
COLOR_SLATE_MUTED = "#64748B"
COLOR_SLATE_BORDER = "#CBD5E1"
COLOR_BG = "#F8FAFC"
COLOR_CARD_BG = "#FFFFFF"
COLOR_TEXT = "#1E293B"
COLOR_TEXT_INVERSE = "#F8FAFC"

COLOR_AMBER = "#D97706"
COLOR_AMBER_HOVER = "#B45309"
COLOR_AMBER_SOFT = "#FEF3C7"

COLOR_EMERALD = "#10B981"
COLOR_EMERALD_BG = "#ECFDF5"
COLOR_EMERALD_TEXT = "#065F46"

COLOR_RED = "#EF4444"
COLOR_RED_BG = "#FEF2F2"
COLOR_RED_TEXT = "#991B1B"

COLOR_UNCHANGED_BG = "#F8FAFC"
COLOR_UNCHANGED_TEXT = "#64748B"

# Typography
FONT_UI = ("Segoe UI", 9)
FONT_UI_BOLD = ("Segoe UI", 9, "bold")
FONT_HEADER = ("Segoe UI", 11, "bold")
FONT_SUBHEADER = ("Segoe UI", 10, "bold")
FONT_MONO = ("Consolas", 9)
FONT_MONO_BOLD = ("Consolas", 9, "bold")
FONT_SMALL = ("Segoe UI", 8)


def configure_studio_theme(root: tk.Misc) -> ttk.Style:
    """Apply the Slate-Amber clam theme to the root Tk window."""
    style = ttk.Style(root)
    style.theme_use("clam")

    root.configure(background=COLOR_BG)

    style.configure(".", background=COLOR_BG, foreground=COLOR_TEXT, font=FONT_UI)
    style.configure("TFrame", background=COLOR_BG)
    style.configure("Card.TFrame", background=COLOR_CARD_BG, relief="solid", borderwidth=1)
    style.configure("Header.TFrame", background=COLOR_SLATE_HEADER)
    style.configure("StatusBar.TFrame", background=COLOR_SLATE_SURFACE)

    style.configure("TLabel", background=COLOR_BG, foreground=COLOR_TEXT, font=FONT_UI)
    style.configure("Card.TLabel", background=COLOR_CARD_BG, foreground=COLOR_TEXT, font=FONT_UI)
    style.configure("CardBold.TLabel", background=COLOR_CARD_BG, foreground=COLOR_TEXT, font=FONT_UI_BOLD)
    style.configure("Muted.TLabel", background=COLOR_BG, foreground=COLOR_SLATE_MUTED, font=FONT_SMALL)
    style.configure(
        "HeaderTitle.TLabel",
        background=COLOR_SLATE_HEADER,
        foreground=COLOR_TEXT_INVERSE,
        font=FONT_HEADER,
    )
    style.configure(
        "HeaderSub.TLabel",
        background=COLOR_SLATE_HEADER,
        foreground="#94A3B8",
        font=FONT_SMALL,
    )
    style.configure(
        "StatusBar.TLabel",
        background=COLOR_SLATE_SURFACE,
        foreground=COLOR_TEXT_INVERSE,
        font=FONT_SMALL,
        padding=(8, 4),
    )

    # Validation Badges
    style.configure(
        "ValidBadge.TLabel",
        background=COLOR_EMERALD_BG,
        foreground=COLOR_EMERALD_TEXT,
        font=FONT_UI_BOLD,
        padding=(6, 3),
    )
    style.configure(
        "ErrorBadge.TLabel",
        background=COLOR_RED_BG,
        foreground=COLOR_RED_TEXT,
        font=FONT_UI_BOLD,
        padding=(6, 3),
    )
    style.configure(
        "Kpi.TLabel",
        background=COLOR_CARD_BG,
        foreground=COLOR_TEXT,
        font=FONT_UI_BOLD,
        padding=(10, 4),
    )

    # Buttons
    style.configure(
        "TButton",
        background="#E2E8F0",
        foreground=COLOR_TEXT,
        font=FONT_UI,
        padding=(10, 5),
        borderwidth=1,
    )
    style.map(
        "TButton",
        background=[("active", "#CBD5E1"), ("disabled", "#F1F5F9")],
        foreground=[("disabled", "#94A3B8")],
    )

    style.configure(
        "Primary.TButton",
        background=COLOR_AMBER,
        foreground="#FFFFFF",
        font=FONT_UI_BOLD,
        padding=(12, 6),
        borderwidth=0,
    )
    style.map(
        "Primary.TButton",
        background=[("active", COLOR_AMBER_HOVER), ("disabled", "#CBD5E1")],
        foreground=[("disabled", "#64748B")],
    )

    style.configure(
        "Danger.TButton",
        background=COLOR_RED,
        foreground="#FFFFFF",
        font=FONT_UI_BOLD,
        padding=(10, 5),
        borderwidth=0,
    )
    style.map(
        "Danger.TButton",
        background=[("active", "#DC2626"), ("disabled", "#CBD5E1")],
        foreground=[("disabled", "#64748B")],
    )

    style.configure(
        "Chip.TButton",
        background=COLOR_AMBER_SOFT,
        foreground="#92400E",
        font=FONT_MONO,
        padding=(6, 2),
        borderwidth=1,
    )
    style.map(
        "Chip.TButton",
        background=[("active", "#FDE68A")],
    )

    # Inputs & Checkboxes
    style.configure("TCheckbutton", background=COLOR_BG, foreground=COLOR_TEXT, font=FONT_UI)
    style.configure("Header.TCheckbutton", background=COLOR_SLATE_HEADER, foreground=COLOR_TEXT_INVERSE, font=FONT_UI)
    style.map(
        "Header.TCheckbutton",
        background=[("active", COLOR_SLATE_HEADER)],
        foreground=[("active", COLOR_TEXT_INVERSE)],
    )
    style.configure("Card.TCheckbutton", background=COLOR_CARD_BG, foreground=COLOR_TEXT, font=FONT_UI)
    style.configure("Mono.TEntry", font=FONT_MONO, padding=(4, 3))
    style.configure("TCombobox", padding=(4, 3))

    # Notebook
    style.configure("TNotebook", background=COLOR_BG, borderwidth=0)
    style.configure(
        "TNotebook.Tab",
        background="#E2E8F0",
        foreground=COLOR_TEXT,
        font=FONT_UI_BOLD,
        padding=(14, 6),
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", COLOR_CARD_BG)],
        foreground=[("selected", COLOR_SLATE_HEADER)],
    )

    # Treeview
    style.configure(
        "Treeview",
        background=COLOR_CARD_BG,
        fieldbackground=COLOR_CARD_BG,
        foreground=COLOR_TEXT,
        font=FONT_MONO,
        rowheight=26,
        borderwidth=1,
    )
    style.configure(
        "Treeview.Heading",
        background=COLOR_SLATE_SURFACE,
        foreground=COLOR_TEXT_INVERSE,
        font=FONT_UI_BOLD,
        padding=(8, 6),
        relief="flat",
    )
    style.map(
        "Treeview.Heading",
        background=[("active", COLOR_SLATE_HEADER)],
    )
    style.map(
        "Treeview",
        background=[("selected", "#DBEAFE")],
        foreground=[("selected", COLOR_SLATE_HEADER)],
    )

    # LabelFrame
    style.configure(
        "TLabelframe",
        background=COLOR_CARD_BG,
        bordercolor=COLOR_SLATE_BORDER,
        borderwidth=1,
    )
    style.configure(
        "TLabelframe.Label",
        background=COLOR_CARD_BG,
        foreground=COLOR_SLATE_HEADER,
        font=FONT_UI_BOLD,
    )

    return style
