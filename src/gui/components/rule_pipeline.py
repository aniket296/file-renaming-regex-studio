"""Stackable rule pipeline builder sidebar with live regex validation and token chips."""

from __future__ import annotations

import copy
import re
import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional
import uuid

from src.gui.styles import COLOR_CARD_BG, COLOR_SLATE_BORDER, COLOR_TEXT, FONT_MONO
from src.models.rename_rule import (
    CASE_MODE_LABELS,
    RULE_TYPE_LABELS,
    CaseMode,
    RenameRule,
    RuleType,
)

LABEL_TO_RULE_TYPE: dict[str, RuleType] = {v: k for k, v in RULE_TYPE_LABELS.items()}
LABEL_TO_CASE_MODE: dict[str, CaseMode] = {v: k for k, v in CASE_MODE_LABELS.items()}

TOKEN_CHIPS: tuple[str, ...] = (
    "{Date}",
    "{EXIF_Date}",
    "{Parent}",
    "{Counter}",
    "{Ext}",
)


class RulePipelinePanel(ttk.Frame):
    """Left-hand composable rule pipeline builder with context-sensitive editor."""

    def __init__(
        self,
        parent: tk.Misc,
        on_rules_changed: Callable[[], None],
    ) -> None:
        super().__init__(parent, padding=(4, 4))
        self._on_rules_changed = on_rules_changed
        self._rules: list[RenameRule] = []
        self._selected_index: Optional[int] = None
        self._loading_editor = False
        self._active_token_entry: Optional[ttk.Entry] = None

        self._build_add_bar()
        self._build_rule_list()
        self._build_editor_frame()
        self._build_token_chips()

    def _build_add_bar(self) -> None:
        header = ttk.LabelFrame(self, text="Rule Pipeline", padding=(8, 8))
        header.pack(fill=tk.X, pady=(0, 6))

        row = ttk.Frame(header, style="Card.TFrame")
        row.pack(fill=tk.X)

        self._new_rule_type_var = tk.StringVar(
            value=RULE_TYPE_LABELS[RuleType.REGEX_REPLACE]
        )
        self._rule_type_combo = ttk.Combobox(
            row,
            textvariable=self._new_rule_type_var,
            values=list(RULE_TYPE_LABELS.values()),
            state="readonly",
            width=20,
        )
        self._rule_type_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))

        ttk.Button(
            row,
            text="+ Add Rule",
            style="Primary.TButton",
            command=self._handle_add_rule,
        ).pack(side=tk.RIGHT)

    def _build_rule_list(self) -> None:
        list_card = ttk.Frame(self, style="Card.TFrame", padding=(8, 8))
        list_card.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

        list_container = ttk.Frame(list_card, style="Card.TFrame")
        list_container.pack(fill=tk.BOTH, expand=True)

        self._listbox = tk.Listbox(
            list_container,
            height=9,
            activestyle="none",
            exportselection=False,
            font=FONT_MONO,
            bg=COLOR_CARD_BG,
            fg=COLOR_TEXT,
            selectbackground="#DBEAFE",
            selectforeground="#0F172A",
            highlightthickness=1,
            highlightcolor=COLOR_SLATE_BORDER,
            relief="flat",
        )
        scrollbar = ttk.Scrollbar(
            list_container, orient=tk.VERTICAL, command=self._listbox.yview
        )
        self._listbox.configure(yscrollcommand=scrollbar.set)
        self._listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self._listbox.bind("<<ListboxSelect>>", self._handle_select)

        controls = ttk.Frame(list_card, style="Card.TFrame")
        controls.pack(fill=tk.X, pady=(6, 0))

        ttk.Button(
            controls, text="Enable / Disable", command=self.toggle_selected
        ).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(
            controls, text="▲ Up", width=6, command=self.move_selected_up
        ).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(
            controls, text="▼ Down", width=7, command=self.move_selected_down
        ).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(
            controls, text="🗑 Delete", command=self.delete_selected
        ).pack(side=tk.RIGHT)

    def _build_editor_frame(self) -> None:
        self._editor_card = ttk.LabelFrame(
            self, text="Selected Rule Editor", padding=(8, 8)
        )
        self._editor_card.pack(fill=tk.X, pady=(0, 6))

        self._editor_body = ttk.Frame(self._editor_card, style="Card.TFrame")
        self._editor_body.pack(fill=tk.X)

        self._regex_badge = ttk.Label(
            self._editor_card,
            text="Select or add a rule above to edit parameters.",
            style="Muted.TLabel",
            wraplength=310,
        )
        self._regex_badge.pack(fill=tk.X, pady=(6, 0))

    def _build_token_chips(self) -> None:
        chips_card = ttk.LabelFrame(
            self, text="Dynamic Metadata Token Chips", padding=(8, 6)
        )
        chips_card.pack(fill=tk.X)

        ttk.Label(
            chips_card,
            text="Click a chip to insert into the active replacement/prefix/suffix field:",
            style="Muted.TLabel",
            wraplength=310,
        ).pack(anchor=tk.W, pady=(0, 4))

        row = ttk.Frame(chips_card, style="Card.TFrame")
        row.pack(fill=tk.X)
        for token in TOKEN_CHIPS:
            ttk.Button(
                row,
                text=f"+ {token}",
                style="Chip.TButton",
                command=lambda tok=token: self._insert_token(tok),
            ).pack(side=tk.LEFT, padx=(0, 4), pady=2)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def get_rules(self) -> list[RenameRule]:
        """Return a deep copy of the ordered rule list."""
        return copy.deepcopy(self._rules)

    def set_rules(self, rules: list[RenameRule]) -> None:
        """Replace the current pipeline with a new list of rules."""
        self._rules = copy.deepcopy(rules)
        self._selected_index = 0 if self._rules else None
        self._refresh_listbox()
        self._render_editor()
        self._on_rules_changed()

    def add_rule(self, rule_type: RuleType) -> RenameRule:
        """Append a new rule of the specified type, select it, and emit change."""
        rule = RenameRule(rule_id=uuid.uuid4().hex[:8], rule_type=rule_type)
        self._rules.append(rule)
        self._selected_index = len(self._rules) - 1
        self._refresh_listbox()
        self._render_editor()
        self._on_rules_changed()
        return rule

    def toggle_selected(self) -> None:
        """Toggle enabled/disabled state on the currently selected rule."""
        if self._selected_index is None or not (0 <= self._selected_index < len(self._rules)):
            return
        self._rules[self._selected_index].enabled = not self._rules[self._selected_index].enabled
        self._refresh_listbox()
        self._on_rules_changed()

    def move_selected_up(self) -> None:
        """Move the selected rule one position earlier in the pipeline."""
        if self._selected_index is None or self._selected_index <= 0:
            return
        idx = self._selected_index
        self._rules[idx - 1], self._rules[idx] = self._rules[idx], self._rules[idx - 1]
        self._selected_index = idx - 1
        self._refresh_listbox()
        self._on_rules_changed()

    def move_selected_down(self) -> None:
        """Move the selected rule one position later in the pipeline."""
        if self._selected_index is None or self._selected_index >= len(self._rules) - 1:
            return
        idx = self._selected_index
        self._rules[idx + 1], self._rules[idx] = self._rules[idx], self._rules[idx + 1]
        self._selected_index = idx + 1
        self._refresh_listbox()
        self._on_rules_changed()

    def delete_selected(self) -> None:
        """Remove the currently selected rule from the pipeline."""
        if self._selected_index is None or not (0 <= self._selected_index < len(self._rules)):
            return
        del self._rules[self._selected_index]
        if not self._rules:
            self._selected_index = None
        else:
            self._selected_index = min(self._selected_index, len(self._rules) - 1)
        self._refresh_listbox()
        self._render_editor()
        self._on_rules_changed()

    # ------------------------------------------------------------------
    # Internal UI handlers
    # ------------------------------------------------------------------
    def _handle_add_rule(self) -> None:
        label = self._new_rule_type_var.get()
        rule_type = LABEL_TO_RULE_TYPE.get(label, RuleType.REGEX_REPLACE)
        self.add_rule(rule_type)

    def _handle_select(self, _event: tk.Event[tk.Misc]) -> None:
        selection = self._listbox.curselection()
        if not selection:
            return
        idx = int(selection[0])
        if idx != self._selected_index:
            self._selected_index = idx
            self._render_editor()

    def _refresh_listbox(self) -> None:
        self._listbox.delete(0, tk.END)
        for idx, rule in enumerate(self._rules, start=1):
            self._listbox.insert(tk.END, f"{idx}. {rule.summary()}")
        if self._selected_index is not None and 0 <= self._selected_index < len(self._rules):
            self._listbox.selection_clear(0, tk.END)
            self._listbox.selection_set(self._selected_index)
            self._listbox.see(self._selected_index)

    def _clear_editor(self) -> None:
        for child in self._editor_body.winfo_children():
            child.destroy()
        self._active_token_entry = None

    def _track_token_target(self, entry: ttk.Entry) -> None:
        self._active_token_entry = entry
        entry.bind("<FocusIn>", lambda _e, w=entry: setattr(self, "_active_token_entry", w))

    def _insert_token(self, token: str) -> None:
        if self._active_token_entry is None:
            return
        try:
            pos = self._active_token_entry.index(tk.INSERT)
            self._active_token_entry.insert(pos, token)
            self._active_token_entry.focus_set()
        except tk.TclError:
            return

    def _render_editor(self) -> None:
        self._clear_editor()
        if self._selected_index is None or not (0 <= self._selected_index < len(self._rules)):
            self._regex_badge.configure(
                text="Select or add a rule above to edit parameters.",
                style="Muted.TLabel",
            )
            return

        rule = self._rules[self._selected_index]
        self._loading_editor = True

        if rule.rule_type in (RuleType.REGEX_REPLACE, RuleType.FIND_REPLACE):
            pat_label = "Regex Pattern:" if rule.rule_type == RuleType.REGEX_REPLACE else "Find Text:"
            ttk.Label(self._editor_body, text=pat_label, style="CardBold.TLabel").pack(anchor=tk.W)
            pat_var = tk.StringVar(value=rule.pattern)
            pat_entry = ttk.Entry(self._editor_body, textvariable=pat_var, style="Mono.TEntry")
            pat_entry.pack(fill=tk.X, pady=(2, 6))

            ttk.Label(self._editor_body, text="Replacement:", style="CardBold.TLabel").pack(anchor=tk.W)
            rep_var = tk.StringVar(value=rule.replacement)
            rep_entry = ttk.Entry(self._editor_body, textvariable=rep_var, style="Mono.TEntry")
            rep_entry.pack(fill=tk.X, pady=(2, 6))
            self._track_token_target(rep_entry)

            flags_row = ttk.Frame(self._editor_body, style="Card.TFrame")
            flags_row.pack(fill=tk.X)
            cs_var = tk.BooleanVar(value=rule.case_sensitive)
            ext_var = tk.BooleanVar(value=rule.apply_to_extension)
            ttk.Checkbutton(flags_row, text="Case Sensitive", variable=cs_var, style="Card.TCheckbutton").pack(side=tk.LEFT, padx=(0, 10))
            ttk.Checkbutton(flags_row, text="Apply to Extension", variable=ext_var, style="Card.TCheckbutton").pack(side=tk.LEFT)

            def _sync_pattern(*_args: object) -> None:
                if self._loading_editor:
                    return
                rule.pattern = pat_var.get()
                rule.replacement = rep_var.get()
                rule.case_sensitive = cs_var.get()
                rule.apply_to_extension = ext_var.get()
                self._update_regex_badge(rule)
                self._refresh_listbox()
                self._on_rules_changed()

            for var in (pat_var, rep_var, cs_var, ext_var):
                var.trace_add("write", _sync_pattern)
            self._update_regex_badge(rule)

        elif rule.rule_type == RuleType.CASE_TRANSFORM:
            ttk.Label(self._editor_body, text="Case Mode:", style="CardBold.TLabel").pack(anchor=tk.W)
            mode_var = tk.StringVar(value=CASE_MODE_LABELS[rule.case_mode])
            combo = ttk.Combobox(
                self._editor_body,
                textvariable=mode_var,
                values=list(CASE_MODE_LABELS.values()),
                state="readonly",
            )
            combo.pack(fill=tk.X, pady=(2, 6))

            ext_var = tk.BooleanVar(value=rule.apply_to_extension)
            ttk.Checkbutton(
                self._editor_body,
                text="Apply to Extension",
                variable=ext_var,
                style="Card.TCheckbutton",
            ).pack(anchor=tk.W)

            def _sync_case(*_args: object) -> None:
                if self._loading_editor:
                    return
                rule.case_mode = LABEL_TO_CASE_MODE.get(mode_var.get(), CaseMode.SNAKE_CASE)
                rule.apply_to_extension = ext_var.get()
                self._refresh_listbox()
                self._on_rules_changed()

            mode_var.trace_add("write", _sync_case)
            ext_var.trace_add("write", _sync_case)
            self._regex_badge.configure(text="✅ Case transform active", style="ValidBadge.TLabel")

        elif rule.rule_type == RuleType.PREFIX_SUFFIX:
            ttk.Label(self._editor_body, text="Prefix:", style="CardBold.TLabel").pack(anchor=tk.W)
            pre_var = tk.StringVar(value=rule.prefix)
            pre_entry = ttk.Entry(self._editor_body, textvariable=pre_var, style="Mono.TEntry")
            pre_entry.pack(fill=tk.X, pady=(2, 6))
            self._track_token_target(pre_entry)

            ttk.Label(self._editor_body, text="Suffix:", style="CardBold.TLabel").pack(anchor=tk.W)
            suf_var = tk.StringVar(value=rule.suffix)
            suf_entry = ttk.Entry(self._editor_body, textvariable=suf_var, style="Mono.TEntry")
            suf_entry.pack(fill=tk.X, pady=(2, 6))
            suf_entry.bind("<FocusIn>", lambda _e, w=suf_entry: setattr(self, "_active_token_entry", w))

            ext_var = tk.BooleanVar(value=rule.apply_to_extension)
            ttk.Checkbutton(
                self._editor_body,
                text="Apply to Extension",
                variable=ext_var,
                style="Card.TCheckbutton",
            ).pack(anchor=tk.W)

            def _sync_affix(*_args: object) -> None:
                if self._loading_editor:
                    return
                rule.prefix = pre_var.get()
                rule.suffix = suf_var.get()
                rule.apply_to_extension = ext_var.get()
                self._refresh_listbox()
                self._on_rules_changed()

            for var in (pre_var, suf_var, ext_var):
                var.trace_add("write", _sync_affix)
            self._regex_badge.configure(text="✅ Prefix / Suffix active (tokens supported)", style="ValidBadge.TLabel")

        elif rule.rule_type == RuleType.AUTO_NUMBER:
            grid = ttk.Frame(self._editor_body, style="Card.TFrame")
            grid.pack(fill=tk.X, pady=(0, 6))

            start_var = tk.StringVar(value=str(rule.start_number))
            step_var = tk.StringVar(value=str(rule.step))
            pad_var = tk.StringVar(value=str(rule.zero_pad))

            ttk.Label(grid, text="Start:", style="CardBold.TLabel").grid(row=0, column=0, sticky=tk.W, padx=(0, 4))
            ttk.Spinbox(grid, from_=0, to=999999, textvariable=start_var, width=7).grid(row=0, column=1, padx=(0, 8))
            ttk.Label(grid, text="Step:", style="CardBold.TLabel").grid(row=0, column=2, sticky=tk.W, padx=(0, 4))
            ttk.Spinbox(grid, from_=1, to=1000, textvariable=step_var, width=6).grid(row=0, column=3, padx=(0, 8))
            ttk.Label(grid, text="Zero Pad:", style="CardBold.TLabel").grid(row=0, column=4, sticky=tk.W, padx=(0, 4))
            ttk.Spinbox(grid, from_=1, to=10, textvariable=pad_var, width=5).grid(row=0, column=5)

            ttk.Label(self._editor_body, text="Optional Suffix / Template:", style="CardBold.TLabel").pack(anchor=tk.W)
            suf_var = tk.StringVar(value=rule.suffix)
            suf_entry = ttk.Entry(self._editor_body, textvariable=suf_var, style="Mono.TEntry")
            suf_entry.pack(fill=tk.X, pady=(2, 0))
            self._track_token_target(suf_entry)

            def _sync_num(*_args: object) -> None:
                if self._loading_editor:
                    return
                try:
                    rule.start_number = int(start_var.get())
                except ValueError:
                    return
                try:
                    rule.step = max(1, int(step_var.get()))
                except ValueError:
                    return
                try:
                    rule.zero_pad = max(1, int(pad_var.get()))
                except ValueError:
                    return
                rule.suffix = suf_var.get()
                self._refresh_listbox()
                self._on_rules_changed()

            for var in (start_var, step_var, pad_var, suf_var):
                var.trace_add("write", _sync_num)
            self._regex_badge.configure(text="✅ Auto-Numbering active", style="ValidBadge.TLabel")

        elif rule.rule_type == RuleType.CHANGE_EXT:
            ttk.Label(self._editor_body, text="New Extension (e.g. jpg, webp, md):", style="CardBold.TLabel").pack(anchor=tk.W)
            ext_str_var = tk.StringVar(value=rule.new_extension)
            ttk.Entry(self._editor_body, textvariable=ext_str_var, style="Mono.TEntry").pack(fill=tk.X, pady=(2, 0))

            def _sync_ext(*_args: object) -> None:
                if self._loading_editor:
                    return
                rule.new_extension = ext_str_var.get().strip()
                self._refresh_listbox()
                self._on_rules_changed()

            ext_str_var.trace_add("write", _sync_ext)
            self._regex_badge.configure(text="✅ Extension change active", style="ValidBadge.TLabel")

        self._loading_editor = False

    def _update_regex_badge(self, rule: RenameRule) -> None:
        if rule.rule_type != RuleType.REGEX_REPLACE:
            self._regex_badge.configure(
                text="✅ Literal Find & Replace active", style="ValidBadge.TLabel"
            )
            return
        if not rule.pattern:
            self._regex_badge.configure(
                text="✅ Valid Regex (empty pattern — no-op)", style="ValidBadge.TLabel"
            )
            return
        flags = 0 if rule.case_sensitive else re.IGNORECASE
        try:
            re.compile(rule.pattern, flags)
            self._regex_badge.configure(text="✅ Valid Regex", style="ValidBadge.TLabel")
        except re.error as exc:
            self._regex_badge.configure(
                text=f"❌ Regex Error: {exc}", style="ErrorBadge.TLabel"
            )
