"""Builder-UPT native project workbench (Tk, no web UI)."""
from __future__ import annotations

import json
import queue
import shutil
import subprocess
import threading
import tkinter as tk
from dataclasses import replace
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from builder_upt.detect import detect_project, inventory
from builder_upt.errors import BuilderError
from builder_upt.executor import default_cache_root, project_cache_path, run_plan
from builder_upt.manifest import load_manifest, write_starter_manifest
from builder_upt.packaging import create_portable_zip
from builder_upt.planner import build_plan
from builder_upt.safety import safe_output_root

BG = "#090B0E"
PANEL = "#13171C"
PANEL_ALT = "#1A2026"
LINE = "#303941"
TEXT = "#F3F5F6"
MUTED = "#929CA5"
ACCENT = "#FFD400"
GREEN = "#8DD89C"
RED = "#FF8C82"


class BuilderWorkbench(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Builder-UPT · Project Foundry")
        self.geometry("1360x860")
        self.minsize(960, 640)
        self.configure(bg=BG)
        self.project = None
        self.manifest: dict | None = None
        self.plan = None
        self.output_path: Path | None = None
        self.busy = False
        self.events: queue.Queue[tuple[str, str]] = queue.Queue()
        self._style()
        self._layout()
        self.bind("<Configure>", self._adapt_panes, add="+")
        self._refresh_toolchains()
        self.after(100, self._poll)
        self.bind("<Control-o>", lambda _event: self.open_project())
        self.bind("<Control-r>", lambda _event: self.prepare_build())
        self.bind("<Control-b>", lambda _event: self.start_build())
        self.after(100, self._poll_events)
        self._refresh_toolchains()

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure(".", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("PanelAlt.TFrame", background=PANEL_ALT)
        style.configure("TLabel", background=PANEL, foreground=TEXT)
        style.configure("Muted.TLabel", background=PANEL, foreground=MUTED)
        style.configure("TLabelFrame", background=PANEL, foreground=ACCENT, bordercolor=LINE, padding=(12, 10))
        style.configure("TLabelFrame.Label", background=PANEL, foreground=ACCENT, font=("Segoe UI Semibold", 9))
        style.configure("TButton", background=PANEL_HI, foreground=TEXT, bordercolor=LINE,
                        focuscolor=ACCENT, focusthickness=2, padding=(13, 11))
        style.map("TButton",
                  background=[("disabled", PANEL), ("pressed", "#252A2E"), ("active", "#29323B")],
                  foreground=[("disabled", MUTED), ("!disabled", TEXT)])
        style.configure("Accent.TButton", background=ACCENT, foreground="#101214", padding=(16, 12),
                        borderwidth=1, bordercolor=ACCENT, focuscolor=ACCENT, focusthickness=2,
                        font=("Segoe UI Semibold", 10))
        style.map("Accent.TButton",
                  background=[("disabled", "#645A20"), ("pressed", "#D5B83F"), ("active", "#FFE27A")],
                  foreground=[("disabled", MUTED), ("!disabled", "#101214")])
        style.configure("Quiet.TButton", background=PANEL_HI, foreground=TEXT, padding=(12, 10),
                        borderwidth=1, bordercolor=LINE, focuscolor=ACCENT)
        style.map("Quiet.TButton",
                  background=[("disabled", PANEL), ("pressed", "#20252A"), ("active", "#29323B")],
                  foreground=[("disabled", MUTED), ("!disabled", TEXT)])
        style.configure("TEntry", fieldbackground=PANEL, foreground=TEXT, insertcolor=ACCENT,
                        bordercolor=LINE, focuscolor=ACCENT, padding=(9, 9))
        style.map("TEntry", bordercolor=[("focus", ACCENT)],
                  fieldbackground=[("disabled", PANEL_HI)], foreground=[("disabled", MUTED)])
        style.configure("TCombobox", fieldbackground=PANEL, background=PANEL_HI, foreground=TEXT,
                        arrowcolor=ACCENT, bordercolor=LINE, focuscolor=ACCENT, padding=(9, 8))
        style.map("TCombobox", fieldbackground=[("readonly", PANEL), ("disabled", PANEL_HI)],
                  foreground=[("readonly", TEXT), ("disabled", MUTED)],
                  bordercolor=[("focus", ACCENT)], arrowcolor=[("disabled", MUTED)])
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT,
                        rowheight=36, borderwidth=0, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background=PANEL_HI, foreground=MUTED, relief="flat",
                        padding=(10, 9), font=("Segoe UI Semibold", 9))
        style.map("Treeview", background=[("selected", "#3B3520")], foreground=[("selected", TEXT)])
        style.configure("TNotebook", background=BG, bordercolor=LINE, tabmargins=(0, 4, 0, 0))
        style.configure("TNotebook.Tab", background=PANEL_HI, foreground=MUTED, padding=(14, 10))
        style.map("TNotebook.Tab", background=[("selected", PANEL), ("active", "#29323B")],
                  foreground=[("selected", ACCENT), ("active", TEXT)])
        style.configure("TProgressbar", background=ACCENT, troughcolor=PANEL_HI, bordercolor=LINE, thickness=8)
        style.configure("TScrollbar", background=PANEL_HI, troughcolor=BG, bordercolor=LINE, arrowcolor=MUTED)

    def _adapt_panes(self, event: tk.Event | None = None) -> None:
        """Rebalance side panes before the central build surface gets cramped."""
        if event is not None and event.widget is not self:
            return
        width = max(self.winfo_width(), 0)
        if width < 1080:
            left_width, right_width = 220, 190
        elif width < 1280:
            left_width, right_width = 250, 220
        else:
            left_width, right_width = 290, 250
        if self._left_pane.winfo_width() != left_width:
            self._left_pane.configure(width=left_width)
        if self._right_pane.winfo_width() != right_width:
            self._right_pane.configure(width=right_width)

        style.configure("Accent.TButton", background=ACCENT, foreground="#101214",
                        padding=(16, 11), borderwidth=0, relief="flat",
                        font=("Segoe UI Semibold", 10))
        style.map("Accent.TButton",
                  background=[("pressed", "#D9B600"), ("active", "#FFE45C"),
                              ("disabled", "#645A20")],
                  foreground=[("disabled", "#B9B285")])

        style.configure("Quiet.TButton", background=PANEL_HI, foreground=TEXT,
                        padding=(13, 10), borderwidth=1, relief="flat")
        style.map("Quiet.TButton",
                  background=[("pressed", "#101418"), ("active", "#29323B")],
                  bordercolor=[("focus", ACCENT)])

        style.configure("TEntry", fieldbackground=PANEL_HI, foreground=TEXT,
                        insertcolor=TEXT, bordercolor=LINE, padding=(9, 8))
        style.map("TEntry", bordercolor=[("focus", ACCENT), ("disabled", LINE)])
        style.configure("TCombobox", fieldbackground=PANEL_HI, background=PANEL_HI,
                        foreground=TEXT, arrowcolor=ACCENT, bordercolor=LINE,
                        padding=(8, 7))
        style.map("TCombobox",
                  fieldbackground=[("readonly", PANEL_HI), ("disabled", PANEL)],
                  foreground=[("readonly", TEXT), ("disabled", MUTED)],
                  bordercolor=[("focus", ACCENT)])

        style.configure("Treeview", background=PANEL, fieldbackground=PANEL,
                        foreground=TEXT, rowheight=32, borderwidth=0,
                        font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background=PANEL_HI, foreground=MUTED,
                        relief="flat", padding=(10, 8),
                        font=("Segoe UI Semibold", 9))
        style.map("Treeview",
                  background=[("selected", "#343C42")],
                  foreground=[("selected", TEXT)])
        style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 0, 0, 0))
        style.configure("TNotebook.Tab", background=PANEL_HI, foreground=MUTED,
                        padding=(14, 9), borderwidth=0)
        style.map("TNotebook.Tab",
                  background=[("selected", PANEL), ("active", "#29323B")],
                  foreground=[("selected", ACCENT), ("active", TEXT)])
        style.configure("TSeparator", background=LINE)
        style.configure("Horizontal.TProgressbar", troughcolor=PANEL_HI,
                        background=ACCENT, bordercolor=PANEL_HI, lightcolor=ACCENT,
                        darkcolor=ACCENT, thickness=7)
        style.configure("Vertical.TScrollbar", background=PANEL_HI,
                        troughcolor=BG, bordercolor=BG, arrowcolor=MUTED)

    def _card(self, parent: tk.Widget, title: str, *, padding: int = 15) -> ttk.Frame:
        frame = ttk.Frame(parent, style="Panel.TFrame", padding=padding)
        ttk.Label(frame, text=title, foreground=ACCENT,
                  font=("Segoe UI Semibold", 9)).pack(anchor="w", pady=(0, 11))
        return frame

    def _build_layout(self) -> None:
        shell = tk.Frame(self, bg=BG, padx=22, pady=18)
        shell.pack(fill="both", expand=True)

        header = tk.Frame(shell, bg=BG)
        header.pack(fill="x", pady=(0, 15))
        brand = tk.Frame(header, bg=BG)
        brand.pack(side="left")
        tk.Label(brand, text="B", bg=ACCENT, fg="#101214", font=("Segoe UI Black", 20),
                 width=2, height=1).pack(side="left", padx=(0, 12))
        titles = tk.Frame(brand, bg=BG)
        titles.pack(side="left")
        tk.Label(titles, text="BUILDER-UPT", bg=BG, fg=TEXT,
                 font=("Segoe UI Semibold", 20)).pack(anchor="w")
        tk.Label(titles, text="PROJECT FOUNDRY   /   INSPECT · PLAN · BUILD · VERIFY · PACKAGE",
                 bg=BG, fg=MUTED, font=("Consolas", 8)).pack(anchor="w", pady=(3, 0))
        self.open_button = ttk.Button(header, text="OPEN PROJECT  ↗", style="Accent.TButton", command=self.open_project)
        self.open_button.pack(side="right")

        self.status_var = tk.StringVar(value="STANDBY  /  NO PROJECT")
        status = tk.Label(shell, textvariable=self.status_var, bg="#11161A", fg=ACCENT,
                          anchor="w", padx=13, pady=9, font=("Consolas", 9))
        status.pack(fill="x", pady=(0, 13))
        self.progress = ttk.Progressbar(shell, mode="indeterminate", style="Horizontal.TProgressbar")
        # Keep the busy indicator out of the idle layout; show it only during work.

        columns = tk.Frame(shell, bg=BG)
        columns.pack(fill="both", expand=True)
        left = tk.Frame(columns, bg=BG, width=265)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        self._left_pane = left
        centre = tk.Frame(columns, bg=BG)
        centre.pack(side="left", fill="both", expand=True, padx=12)
        right = tk.Frame(columns, bg=BG, width=235)
        right.pack(side="left", fill="y")
        right.pack_propagate(False)
        self._right_pane = right

        source = self._card(left, "01  /  SOURCE PACKAGE")
        source.pack(fill="x", pady=(0, 12))
        self.project_title = tk.Label(source, text="No project selected", bg=PANEL, fg=TEXT,
                                      font=("Segoe UI Semibold", 15), anchor="w", justify="left", wraplength=220)
        self.project_title.pack(fill="x")
        self.project_path = tk.Label(source, text="Open a project folder to inspect its build system.",
                                     bg=PANEL, fg=MUTED, font=("Segoe UI", 9), anchor="w",
                                     justify="left", wraplength=220)
        self.project_path.pack(fill="x", pady=(7, 12))
        self.detected = tk.Label(source, text="BUILD SYSTEM  /  —", bg=PANEL_ALT, fg=ACCENT,
                                 font=("Consolas", 9), padx=9, pady=8, anchor="w")
        self.detected.pack(fill="x")
        self.output_text = tk.Label(source, text="OUTPUT  /  isolated per-project cache", bg=PANEL,
                                    fg=MUTED, font=("Consolas", 8), anchor="w",
                                    justify="left", wraplength=220)
        self.output_text.pack(fill="x", pady=(12, 3))
        self.init_button = ttk.Button(source, text="INITIALIZE MANIFEST", style="Quiet.TButton",
                                      command=self.initialize_manifest, state="disabled")
        self.init_button.pack(fill="x", pady=(10, 6))
        self.plan_button = ttk.Button(source, text="VALIDATE BUILD PLAN  ↗", style="Quiet.TButton",
                                      command=self.prepare_build, state="disabled")
        self.plan_button.pack(fill="x", pady=(0, 6))
        self.build_button = ttk.Button(source, text="CONFIRM + BUILD  →", style="Accent.TButton",
                                       command=self.start_build, state="disabled")
        self.build_button.pack(fill="x")
        self.package_button = ttk.Button(source, text="CREATE PORTABLE ZIP", style="Quiet.TButton",
                                         command=self.package_project, state="disabled")
        self.package_button.pack(fill="x", pady=(7, 0))
        tk.Label(source, text="Builds require explicit confirmation. Output and common tool caches are redirected outside the source tree where supported.",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 8), wraplength=215,
                 justify="left").pack(anchor="w", pady=(14, 0))

        matrix = self._card(centre, "02  /  TOOLCHAIN INVENTORY")
        matrix.pack(fill="x", pady=(0, 12))
        tree_wrap = tk.Frame(matrix, bg=PANEL)
        tree_wrap.pack(fill="x", expand=True)
        self.matrix = ttk.Treeview(tree_wrap, columns=("tool", "version", "path"),
                                   show="headings", height=7)
        self.matrix.heading("tool", text="TOOLCHAIN")
        self.matrix.heading("version", text="STATUS / VERSION")
        self.matrix.heading("path", text="EXECUTABLE")
        self.matrix.column("tool", width=100, minwidth=90, stretch=False, anchor="w")
        self.matrix.column("version", width=155, minwidth=120, stretch=False, anchor="w")
        self.matrix.column("path", width=310, minwidth=180, stretch=True, anchor="w")
        y_scroll = ttk.Scrollbar(tree_wrap, orient="vertical", command=self.matrix.yview)
        x_scroll = ttk.Scrollbar(matrix, orient="horizontal", command=self.matrix.xview)
        self.matrix.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.matrix.pack(side="left", fill="both", expand=True)
        y_scroll.pack(side="right", fill="y")
        x_scroll.pack(fill="x", pady=(5, 0))

        log_panel = self._card(centre, "03  /  EXECUTION CONSOLE")
        log_panel.pack(fill="both", expand=True)
        self.log = tk.Text(log_panel, bg="#080A0C", fg="#D9E0E5", insertbackground=ACCENT,
                           relief="flat", font=("Cascadia Mono", 9), padx=13, pady=12,
                           wrap="word", height=17, selectbackground="#38424A",
                           highlightthickness=1, highlightbackground=LINE)
        self.log.pack(fill="both", expand=True)
        self.log.insert("1.0", "Builder-UPT is ready.\n\nOpen a project to inspect markers and installed toolchains.\n")
        self.log.configure(state="disabled")

        release = self._card(right, "04  /  RELEASE CONTROL")
        release.pack(fill="x", pady=(0, 12))
        self.release_status = tk.Label(release, text="NOT PREPARED", bg=PANEL_ALT, fg=MUTED,
                                       font=("Consolas", 9), pady=10)
        self.release_status.pack(fill="x")
        tk.Label(release, text="TARGET PROFILE", bg=PANEL, fg=MUTED,
                 font=("Segoe UI Semibold", 8)).pack(anchor="w", pady=(13, 5))
        self.target_var = tk.StringVar(value="")
        self.target_combo = ttk.Combobox(release, textvariable=self.target_var,
                                         state="disabled", values=())
        self.target_combo.pack(fill="x")
        self.target_combo.bind("<<ComboboxSelected>>", self._target_changed)
        self.target_detail = tk.Label(release, text="Detected target profile appears here.", bg=PANEL,
                                      fg=TEXT, font=("Segoe UI", 9), wraplength=190,
                                      justify="left", anchor="w")
        self.target_detail.pack(fill="x", pady=(8, 4))
        tk.Label(release, text="PLAN ONLY until you confirm. Commands use direct argument arrays; shell execution is blocked by default.",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 8), wraplength=190,
                 justify="left").pack(anchor="w", pady=(7, 0))
        self.refresh_button = ttk.Button(release, text="REFRESH TOOLCHAINS", style="Quiet.TButton",
                                         command=self._refresh_toolchains)
        self.refresh_button.pack(fill="x", pady=(14, 0))

        about = self._card(right, "05  /  SUPPORTED INPUTS")
        about.pack(fill="x")
        tk.Label(about, text="CMake · Cargo · .NET · Go\nPython · Node · Java · Make\n\nNative desktop + CLI\nPortable ZIP + SHA-256\nBuild receipts + output checks",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 9), justify="left").pack(anchor="w")
        footer = tk.Label(shell, text="BUILDER-UPT  /  LOCAL FIRST  /  SOURCE TREE ISOLATED",
                          bg=BG, fg="#59636C", font=("Consolas", 8), anchor="w")
        footer.pack(fill="x", pady=(10, 0))

    def _append(self, value: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", value + ("" if value.endswith("\n") else "\n"))
        # Keep the console bounded during long compiler sessions.
        line_count = int(self.log.index("end-1c").split(".")[0])
        if line_count > 12000:
            self.log.delete("1.0", f"{line_count - 10000}.0")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _set_actions_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        self.open_button.configure(state=state)
        self.init_button.configure(state=state if self.project and not (self.project.root / "builder-upt.json").exists() else "disabled")
        self.plan_button.configure(state=state if self.project and self.manifest else "disabled")
        self.build_button.configure(state=state if self.plan else "disabled")
        self.package_button.configure(state=state if self.project else "disabled")
        self.refresh_button.configure(state=state if not self.toolchain_busy else "disabled")
        self.target_combo.configure(state="readonly" if enabled and self.manifest and len(self.manifest.get("targets", [])) > 0 else "disabled")

    def _refresh_toolchains(self) -> None:
        if self.toolchain_busy or self.busy:
            return
        self.toolchain_busy = True
        self.refresh_button.configure(state="disabled")
        self.status_var.set("SCANNING  /  INSTALLED TOOLCHAINS")
        self._append("\nTOOLCHAIN SCAN STARTED")
        threading.Thread(target=self._inventory_worker, daemon=True).start()

    def _inventory_worker(self) -> None:
        try:
            self.events.put(("inventory", inventory()))
        except Exception as error:  # keep the UI alive if a broken toolchain probe fails
            self.events.put(("inventory_error", str(error)))

    def _open_project_path(self, selected: str) -> None:
        if self.busy:
            return
        try:
            project = detect_project(Path(selected))
            output = safe_output_root(project_cache_path(project.root).parent, project.root,
                                      project_cache_path(project.root))
        except BuilderError as error:
            messagebox.showwarning("Project not recognized", f"{error.code}: {error.message}", parent=self)
            return
        self.project = project
        self.output_path = output
        manifest_path = project.root / "builder-upt.json"
        self.manifest = None
        self.plan = None
        self.project_title.configure(text=project.name)
        self.project_path.configure(text=str(project.root))
        self.detected.configure(text=f"BUILD SYSTEM  /  {project.kind.upper()}")
        self.output_text.configure(text=f"OUTPUT  /  {output}")
        self._append(f"\nPROJECT  {project.root}\nDETECTED {project.kind}\nCACHE    {output}")
        if manifest_path.is_file():
            try:
                self.manifest = load_manifest(manifest_path)
                ids = [target["target_id"] for target in self.manifest["targets"]]
                self.target_combo.configure(values=ids, state="readonly")
                self.target_var.set(ids[0])
                self.status_var.set("PROJECT INSPECTED  /  MANIFEST LOADED")
                self.release_status.configure(text="MANIFEST LOADED", fg=ACCENT)
                self._append(f"MANIFEST  {manifest_path}\nTARGETS   {', '.join(ids)}")
                self.plan_button.configure(state="normal")
                self.init_button.configure(state="disabled")
                self.target_detail.configure(text=f"{len(ids)} build target(s) declared. Select one and validate the plan.")
            except BuilderError as error:
                self.status_var.set("MANIFEST INVALID  /  REPAIR REQUIRED")
                self.release_status.configure(text="MANIFEST INVALID", fg=RED)
                self._append(f"MANIFEST ERROR  {error.code}: {error.message}")
                self.init_button.configure(state="disabled")
                messagebox.showerror("Invalid Builder-UPT manifest", f"{error.code}: {error.message}", parent=self)
        else:
            self.status_var.set("PROJECT INSPECTED  /  INITIALIZE MANIFEST")
            self.release_status.configure(text="NOT INITIALIZED", fg=MUTED)
            self.target_var.set("")
            self.target_combo.configure(values=(), state="disabled")
            self.target_detail.configure(text="No builder-upt.json found. Initialize a starter manifest, then review its commands.")
            self.init_button.configure(state="normal")
            self.plan_button.configure(state="disabled")
        self.package_button.configure(state="normal")
        self.build_button.configure(state="disabled")

    def open_project(self) -> None:
        if self.busy:
            return
        selected = filedialog.askdirectory(title="Select project folder", parent=self)
        if selected:
            self._open_project_path(selected)

    def initialize_manifest(self) -> None:
        if not self.project or self.busy:
            return
        try:
            destination = write_starter_manifest(self.project)
            self.manifest = load_manifest(destination)
            ids = [target["target_id"] for target in self.manifest["targets"]]
            self.target_combo.configure(values=ids, state="readonly")
            self.target_var.set(ids[0])
            self.target_detail.configure(text="Starter profile created with PARTIAL maturity. Review every command before building.")
            self.release_status.configure(text="MANIFEST CREATED", fg=ACCENT)
            self.status_var.set("MANIFEST CREATED  /  REVIEW BEFORE BUILD")
            self.plan_button.configure(state="normal")
            self.init_button.configure(state="disabled")
            self._append(f"\nMANIFEST CREATED  {destination}\nReview builder-upt.json before confirming a build.")
        except BuilderError as error:
            messagebox.showerror("Could not initialize manifest", f"{error.code}: {error.message}", parent=self)

    def _target_changed(self, _event: object = None) -> None:
        self.plan = None
        self.build_button.configure(state="disabled")
        self.release_status.configure(text="TARGET CHANGED", fg=ACCENT)
        self.target_detail.configure(text=f"Selected target: {self.target_var.get()}. Validate the plan to continue.")

    def prepare_build(self) -> None:
        if self.busy:
            return
        if not self.project:
            messagebox.showinfo("No project", "Open a project folder first.", parent=self)
            return
        if not self.manifest:
            messagebox.showwarning("Manifest required", "Initialize or repair builder-upt.json before planning.", parent=self)
            return
        try:
            target_id = self.target_var.get()
            target = next(item for item in self.manifest["targets"] if item["target_id"] == target_id)
            plan = build_plan(self.manifest["project_id"], target, target["steps"])
            if self.output_path is None:
                self.output_path = project_cache_path(self.project.root)
            display_steps = []
            for step in plan.ordered_steps:
                argv = tuple(part.replace("{project}", str(self.project.root)).replace("{output}", str(self.output_path))
                             for part in step.argv)
                display_steps.append(replace(step, argv=argv))
            self.plan = replace(plan, ordered_steps=tuple(display_steps))
        except (BuilderError, KeyError, StopIteration, ValueError) as error:
            self.plan = None
            self.build_button.configure(state="disabled")
            messagebox.showerror("Build plan rejected", str(error), parent=self)
            self.release_status.configure(text="PLAN REJECTED", fg=RED)
            return
        self.build_button.configure(state="normal")
        self.release_status.configure(text="PLAN VALIDATED", fg=GREEN)
        self.target_detail.configure(text=f"Target: {self.plan.target_id}\nSteps: {len(self.plan.ordered_steps)}\nMaturity: {self.plan.target_maturity}")
        self.status_var.set("PLAN VALIDATED  /  AWAITING EXPLICIT CONFIRMATION")
        self._append("\nPLAN VALIDATED — no commands have been executed.")
        for step in self.plan.ordered_steps:
            self._append(f"  {step.step_id}: {' '.join(step.argv)}")

    def start_build(self) -> None:
        if self.busy or not self.project:
            return
        output = self.output_path or project_cache_path(self.project.root)
        try:
            output = safe_output_root(default_cache_root(), self.project.root, output)
        except BuilderError as error:
            messagebox.showerror("Unsafe build location", str(error), parent=self)
            return
        answer = messagebox.askyesno(
            "Confirm build execution",
            f"Run {len(self.plan.ordered_steps)} declared step(s)?\n\nTarget: {self.plan.target_id}\nOutput: {output}\n\nOnly direct argv commands will run.",
            parent=self,
        )
        if not answer:
            return
        project_root = self.project.root
        plan_snapshot = self.plan
        self.busy = True
        self._set_actions_enabled(False)
        self.progress.pack(fill="x", pady=(0, 13))
        self.progress.start(10)
        self.status_var.set("BUILD RUNNING  /  OUTPUT CACHE ISOLATED")
        self.release_status.configure(text="BUILDING", fg=ACCENT)
        self._append("\nBUILD CONFIRMED")
        threading.Thread(target=self._build_worker, args=(plan_snapshot, project_root, output), daemon=True).start()

    def _build_worker(self, plan: object, project_root: Path, output: Path) -> None:
        try:
            receipt = run_plan(plan, project_root, output=output, confirm=True,
                               log=lambda line: self.events.put(("line", line)))
            self.events.put(("build_done", receipt))
        except Exception as error:
            self.events.put(("build_error", f"{error.__class__.__name__}: {error}"))

    def package_project(self) -> None:
        if not self.project or self.busy:
            return
        destination = filedialog.asksaveasfilename(
            parent=self, title="Create portable ZIP", initialfile=f"{self.project.name}-portable.zip",
            defaultextension=".zip", filetypes=[("ZIP archive", "*.zip")],
        )
        if not destination:
            return
        project_root = self.project.root
        self.busy = True
        self._set_actions_enabled(False)
        self.progress.pack(fill="x", pady=(0, 13))
        self.progress.start(10)
        self.status_var.set("PACKAGING  /  HASHING OUTPUT FILES")
        self.release_status.configure(text="PACKAGING", fg=ACCENT)
        threading.Thread(target=self._package_worker, args=(project_root, Path(destination)), daemon=True).start()

    def _package_worker(self, project_root: Path, destination: Path) -> None:
        try:
            result = create_portable_zip(project_root, destination,
                                         version=(self.manifest or {}).get("version", "0.0.0"),
                                         platform=__import__("platform").system().lower(),
                                         arch=__import__("platform").machine().lower())
            self.events.put(("package_done", result))
        except Exception as error:
            self.events.put(("package_error", f"{error.__class__.__name__}: {error}"))

    def _poll_events(self) -> None:
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "line":
                    self._append(str(value))
                elif kind == "inventory":
                    for item in self.matrix.get_children():
                        self.matrix.delete(item)
                    for tool in value:
                        status = tool.version or ("available" if tool.available else "not installed")
                        self.matrix.insert("", "end", values=(tool.name, status, tool.executable or "—"))
                    self.toolchain_busy = False
                    self.refresh_button.configure(state="normal" if not self.busy else "disabled")
                    if self.plan:
                        self.status_var.set("PLAN VALIDATED  /  AWAITING EXPLICIT CONFIRMATION")
                    else:
                        self.status_var.set("STANDBY  /  TOOLCHAINS REFRESHED" if not self.project else "PROJECT READY  /  TOOLCHAINS REFRESHED")
                    self._append(f"TOOLCHAIN SCAN COMPLETE  /  {len(value)} entries")
                elif kind == "inventory_error":
                    self.toolchain_busy = False
                    self.refresh_button.configure(state="normal" if not self.busy else "disabled")
                    self._append(f"TOOLCHAIN SCAN ERROR  /  {value}")
                elif kind == "build_done":
                    self.busy = False
                    self.progress.stop()
                    self.progress.pack_forget()
                    self.status_var.set("BUILD SUCCEEDED  /  VERIFIED RECEIPT WRITTEN")
                    self.release_status.configure(text="BUILD PASSED", fg=GREEN)
                    self._append(json.dumps(value, indent=2, ensure_ascii=False))
                    self._set_actions_enabled(True)
                elif kind == "build_error":
                    self.busy = False
                    self.progress.stop()
                    self.progress.pack_forget()
                    self.status_var.set("BUILD FAILED  /  RECEIPT MAY CONTAIN FAILURE DETAILS")
                    self.release_status.configure(text="BUILD FAILED", fg=RED)
                    self._append(f"BUILD ERROR  /  {value}")
                    self._set_actions_enabled(True)
                elif kind == "package_done":
                    self.busy = False
                    self.progress.stop()
                    self.progress.pack_forget()
                    self.status_var.set("PACKAGE CREATED  /  SHA-256 VERIFIED")
                    self.release_status.configure(text="PACKAGE READY", fg=GREEN)
                    self._append(f"\nPACKAGE CREATED  {value['path']}\nSIZE  {value['size']} bytes\nFILES  {value['files']}\nSHA-256  {value['sha256']}")
                    self._set_actions_enabled(True)
                    messagebox.showinfo("Portable package created", f"{value['path']}\n\nSHA-256: {value['sha256']}", parent=self)
                elif kind == "package_error":
                    self.busy = False
                    self.progress.stop()
                    self.progress.pack_forget()
                    self.status_var.set("PACKAGE FAILED  /  SEE CONSOLE")
                    self.release_status.configure(text="PACKAGE FAILED", fg=RED)
                    self._append(f"PACKAGE ERROR  /  {value}")
                    self._set_actions_enabled(True)
                    messagebox.showerror("Packaging failed", str(value), parent=self)
        except queue.Empty:
            pass
        self.after(100, self._poll_events)

    def _on_close(self) -> None:
        if self.busy:
            messagebox.showinfo("Operation in progress", "Wait for the current build or package operation to finish before closing.", parent=self)
            return
        self.destroy()


def main() -> None:
    """Launch the native Builder-UPT desktop workbench."""
    BuilderWorkbench().mainloop()


def main() -> int:
    """Launch the installed Builder-UPT desktop workbench."""
    BuilderWorkbench().mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
