"""Builder-UPT native desktop workbench. Built with Python's Tk toolkit."""
from __future__ import annotations
import json
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from builder_upt.detect import detect_project, inventory
from builder_upt.errors import BuilderError
from builder_upt.executor import run_plan
from builder_upt.manifest import load_manifest
from builder_upt.planner import build_plan
from builder_upt.safety import safe_output_root
from builder_upt.executor import default_cache_root, project_cache_path

_SOVEREIGN_UI_DIR = Path(__file__).resolve().parents[1] / "design-system" / "sovereign"
if _SOVEREIGN_UI_DIR.is_dir():
    sys.path.insert(0, str(_SOVEREIGN_UI_DIR))
try:
    from sovereign_tk import apply_sovereign_theme
except ImportError:  # Source distributions may omit optional design assets.
    apply_sovereign_theme = None

BG = "#08090B"
PANEL = "#111417"
PANEL_HI = "#171B1F"
LINE = "#343A40"
TEXT = "#F5F6F4"
MUTED = "#A4ACB0"
ACCENT = "#F4D34E"
GREEN = "#85C99A"
RED = "#E17D75"

class BuilderWorkbench(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Builder-UPT · Project Foundry")
        self.geometry("1360x860")
        self.minsize(960, 640)
        self.configure(bg=BG)
        self.project = None
        self.manifest = None
        self.plan = None
        self.busy = False
        self.cancel_event = threading.Event()
        self.receipt: dict[str, object] | None = None
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self._style()
        self._layout()
        self._set_pipeline("INSPECT")
        self._create_menu()
        self._refresh_toolchains()
        self.after(100, self._poll)
        self.bind("<Control-o>", lambda _event: self.open_project())
        self.bind("<Control-r>", lambda _event: self.prepare_build())
        self.bind("<Control-Shift-i>", lambda _event: self.inspect_project())
        self.bind("<Control-Shift-m>", lambda _event: self.initialize_manifest())
        self.bind("<Control-Shift-d>", lambda _event: self.run_doctor())
        self.bind("<Control-Shift-c>", lambda _event: self.copy_selected_argv())
        self.bind("<Configure>", self._handle_resize)

    def _style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        if apply_sovereign_theme is not None:
            style = apply_sovereign_theme(self)
        style.configure(".", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL, relief="solid", borderwidth=1)
        style.configure("Foundry.Glass.TFrame", background=PANEL_HI,
                        relief="solid", borderwidth=1, padding=(15, 12))
        style.configure("Foundry.Inset.TFrame", background="#080A0C",
                        relief="sunken", borderwidth=1, padding=(11, 9))
        style.configure("Foundry.Metric.TLabel", background=PANEL, foreground=ACCENT,
                        font=("Cascadia Mono", 18, "bold"))
        style.configure("Foundry.Status.TLabel", background=PANEL_HI, foreground=ACCENT,
                        font=("Cascadia Mono", 9, "bold"), padding=(10, 7))
        style.configure("TLabel", background=PANEL, foreground=TEXT)
        style.configure("Muted.TLabel", background=PANEL, foreground=MUTED)
        style.configure("Accent.TButton", background=ACCENT, foreground="#101214", padding=(15, 14), borderwidth=0,
                        font=("Segoe UI Semibold", 10))
        style.map("Accent.TButton", background=[("active", "#FFE27A"), ("disabled", "#645A20")])
        style.configure("Quiet.TButton", background=PANEL_HI, foreground=TEXT, padding=(12, 13), borderwidth=0)
        style.map("Quiet.TButton", background=[("active", "#29323B")])
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=40,
                        borderwidth=0, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background=PANEL_HI, foreground=MUTED, relief="flat",
                        padding=(10, 8), font=("Segoe UI Semibold", 9))
        style.map("Treeview", background=[("selected", "#3B3520")], foreground=[("selected", TEXT)])
        style.configure("TEntry", padding=(11, 11), fieldbackground="#0B0E11",
                        foreground=TEXT, insertcolor=ACCENT)
        style.configure("TCombobox", padding=(11, 11), fieldbackground="#0B0E11",
                        foreground=TEXT, arrowcolor=ACCENT)

    def _card(self, parent: tk.Widget, title: str) -> ttk.Frame:
        frame = ttk.Frame(parent, style="Foundry.Glass.TFrame", padding=14)
        ttk.Label(frame, text=title, foreground=ACCENT, font=("Segoe UI Semibold", 9)).pack(anchor="w", pady=(0, 10))
        return frame

    def _layout(self) -> None:
        shell = tk.Frame(self, bg=BG, padx=22, pady=18)
        shell.pack(fill="both", expand=True)
        header = tk.Frame(shell, bg=BG)
        header.pack(fill="x", pady=(0, 17))
        brand = tk.Frame(header, bg=BG)
        brand.pack(side="left")
        tk.Label(brand, text="B", bg=ACCENT, fg="#111315", font=("Segoe UI Black", 19), width=2, height=1).pack(side="left", padx=(0, 12))
        titles = tk.Frame(brand, bg=BG)
        titles.pack(side="left")
        tk.Label(titles, text="BUILDER-UPT", bg=BG, fg=TEXT, font=("Segoe UI Semibold", 19)).pack(anchor="w")
        tk.Label(titles, text="PROJECT FOUNDRY   /   BUILD · VERIFY · PACKAGE", bg=BG, fg=MUTED, font=("Consolas", 8)).pack(anchor="w", pady=(3, 0))
        ttk.Button(header, text="OPEN PROJECT  ↗", style="Accent.TButton", command=self.open_project).pack(side="right")

        self.status_var = tk.StringVar(value="STANDBY  /  NO PROJECT")
        status = tk.Label(shell, textvariable=self.status_var, bg="#11161A", fg=ACCENT, anchor="w", padx=12, pady=8,
                          font=("Consolas", 9))
        status.pack(fill="x", pady=(0, 9))

        pipeline = tk.Frame(shell, bg=BG)
        pipeline.pack(fill="x", pady=(0, 12))
        self.pipeline_labels: dict[str, tk.Label] = {}
        for stage in ("INSPECT", "PLAN", "REVIEW", "BUILD", "VERIFY", "PACKAGE"):
            label = tk.Label(
                pipeline,
                text=stage,
                bg=PANEL_HI,
                fg=MUTED,
                padx=8,
                pady=7,
                font=("Consolas", 8),
                anchor="center",
            )
            label.pack(side="left", fill="x", expand=True, padx=(0, 4))
            self.pipeline_labels[stage] = label

        # One visible function rail exposes every supported Builder-UPT operation.
        module_rail = tk.Frame(shell, bg=BG)
        module_rail.pack(fill="x", pady=(0, 12))
        module_actions = (
            ("OPEN", self.open_project),
            ("INSPECT", self.inspect_project),
            ("INIT MANIFEST", self.initialize_manifest),
            ("PLAN", self.prepare_build),
            ("BUILD", self.start_build),
            ("PACKAGE", self.package_project),
            ("DOCTOR", self.run_doctor),
            ("RUNTIME POLICY", self.show_runtime_policy),
            ("TOOLCHAINS", self._refresh_toolchains),
        )
        for label, callback in module_actions:
            ttk.Button(
                module_rail,
                text=label,
                style="Accent.TButton" if label == "OPEN" else "Quiet.TButton",
                command=callback,
            ).pack(side="left", padx=(0, 6))

        columns = tk.Frame(shell, bg=BG)
        columns.pack(fill="both", expand=True)
        left = tk.Frame(columns, bg=BG, width=290)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        centre = tk.Frame(columns, bg=BG)
        centre.pack(side="left", fill="both", expand=True, padx=12)
        right = tk.Frame(columns, bg=BG, width=250)
        right.pack(side="left", fill="y")
        right.pack_propagate(False)

        source = self._card(left, "01  /  SOURCE PACKAGE")
        source.pack(fill="x", pady=(0, 12))
        self.project_title = tk.Label(source, text="No project selected", bg=PANEL, fg=TEXT,
                                      font=("Segoe UI Semibold", 15), anchor="w", justify="left", wraplength=250)
        self.project_title.pack(fill="x")
        self.project_path = tk.Label(source, text="Open a project folder to inspect its build system.",
                                     bg=PANEL, fg=MUTED, font=("Segoe UI", 9), anchor="w", justify="left", wraplength=250)
        self.project_path.pack(fill="x", pady=(7, 12))
        self.detected = tk.Label(source, text="BUILD SYSTEM  /  —", bg=PANEL_HI, fg=ACCENT,
                                 font=("Consolas", 9), padx=9, pady=8, anchor="w")
        self.detected.pack(fill="x")
        self.output_text = tk.Label(source, text="OUTPUT  /  per-user cache", bg=PANEL, fg=MUTED,
                                    font=("Consolas", 8), anchor="w", justify="left", wraplength=250)
        self.output_text.pack(fill="x", pady=(12, 3))
        self.plan_button = ttk.Button(source, text="VALIDATE BUILD PLAN", style="Quiet.TButton", command=self.prepare_build)
        self.plan_button.pack(fill="x", pady=(10, 6))
        self.build_button = ttk.Button(source, text="CONFIRM + BUILD  →", style="Accent.TButton", command=self.start_build, state="disabled")
        self.build_button.pack(fill="x")
        self.cancel_button = ttk.Button(
            source, text="CANCEL BUILD", style="Quiet.TButton",
            command=self.cancel_build, state="disabled"
        )
        self.cancel_button.pack(fill="x", pady=(6, 0))
        self.package_button = ttk.Button(source, text="CREATE PORTABLE ZIP", style="Quiet.TButton", command=self.package_project, state="disabled")
        self.package_button.pack(fill="x", pady=(7, 0))
        tk.Label(source, text="Source tree stays untouched. Build output is isolated in the user's cache directory.",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 8), wraplength=245, justify="left").pack(anchor="w", pady=(14, 0))

        matrix = self._card(centre, "02  /  BUILD MATRIX")
        matrix.pack(fill="x", pady=(0, 12))
        self.matrix = ttk.Treeview(matrix, columns=("status", "version", "path"), show="headings", height=6)
        for key, title, width in (("status", "TOOLCHAIN", 110), ("version", "STATUS / VERSION", 180), ("path", "EXECUTABLE", 320)):
            self.matrix.heading(key, text=title)
            self.matrix.column(key, width=width, anchor="w")
        self.matrix.pack(fill="x")

        steps_panel = self._card(centre, "03  /  STEP GRAPH · DECLARED EXECUTION ORDER")
        steps_panel.pack(fill="x", pady=(0, 12))
        self.steps = ttk.Treeview(
            steps_panel,
            columns=("step", "dependencies", "toolchain", "timeout"),
            show="headings",
            height=4,
        )
        for key, title, width in (
            ("step", "STEP", 130),
            ("dependencies", "DEPENDS ON", 150),
            ("toolchain", "TOOLCHAIN", 105),
            ("timeout", "TIMEOUT", 85),
        ):
            self.steps.heading(key, text=title)
            self.steps.column(key, width=width, anchor="w", stretch=True)
        self.steps.pack(fill="x")
        self.steps.bind("<<TreeviewSelect>>", self._show_step_details)
        self.step_details = tk.Text(
            steps_panel,
            bg="#0B0E11",
            fg=TEXT,
            insertbackground=ACCENT,
            relief="flat",
            font=("Consolas", 8),
            height=5,
            wrap="word",
            padx=9,
            pady=8,
            state="disabled",
        )
        self.step_details.pack(fill="x", pady=(8, 0))
        step_actions = ttk.Frame(steps_panel)
        step_actions.pack(fill="x", pady=(6, 0))
        ttk.Button(step_actions, text="COPY EXACT ARGV", style="Quiet.TButton",
                   command=self.copy_selected_argv).pack(side="left")

        log_panel = self._card(centre, "04  /  EXECUTION CONSOLE")
        log_panel.pack(fill="both", expand=True)
        self.log = tk.Text(log_panel, bg="#080A0C", fg="#D9E0E5", insertbackground=ACCENT, relief="flat",
                           font=("Cascadia Mono", 9), padx=13, pady=12, wrap="word", height=18,
                           selectbackground="#38424A", highlightthickness=1, highlightbackground=LINE)
        self.log.pack(fill="both", expand=True)
        self.log.insert("1.0", "Builder-UPT is ready.\n\nOpen a project to inspect supported manifests and installed toolchains.\n")
        self.log.configure(state="disabled")

        detail = self._card(right, "04  /  RELEASE CONTROL")
        detail.pack(fill="x", pady=(0, 12))
        self.release_status = tk.Label(detail, text="NOT PREPARED", bg=PANEL_HI, fg=MUTED,
                                       font=("Consolas", 9), pady=10)
        self.release_status.pack(fill="x")
        self.target_var = tk.StringVar(value="Detected target")
        tk.Label(detail, textvariable=self.target_var, bg=PANEL, fg=TEXT, font=("Segoe UI Semibold", 11),
                 wraplength=200, justify="left").pack(anchor="w", pady=(13, 5))
        tk.Label(detail, text="TARGET PROFILE", bg=PANEL, fg=MUTED,
                 font=("Consolas", 8)).pack(anchor="w", pady=(7, 3))
        self.target_select_var = tk.StringVar(value="")
        self.target_selector = ttk.Combobox(
            detail, textvariable=self.target_select_var, state="readonly", width=22
        )
        self.target_selector.pack(fill="x")
        self.target_selector.bind("<<ComboboxSelected>>", self._target_changed)
        tk.Label(detail, text="PLAN ONLY until you explicitly confirm. No remote execution, no hidden shell, no source rewriting.",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 8), wraplength=205, justify="left").pack(anchor="w")
        ttk.Button(detail, text="REFRESH TOOLCHAINS", style="Quiet.TButton", command=self._refresh_toolchains).pack(fill="x", pady=(14, 0))

        safety = self._card(right, "06  /  SAFETY SUMMARY")
        safety.pack(fill="x", pady=(0, 12))
        self.safety_text = tk.Label(
            safety,
            text="Shell: blocked by default\nConfirmation: required\nOutput: external user cache\nTimeout: per-step manifest value",
            bg=PANEL,
            fg=MUTED,
            font=("Consolas", 8),
            justify="left",
            anchor="w",
            wraplength=205,
        )
        self.safety_text.pack(fill="x")

        artifacts = self._card(right, "07  /  ARTIFACT INSPECTOR")
        artifacts.pack(fill="x", pady=(0, 12))
        self.artifact_text = tk.Text(
            artifacts,
            bg="#0B0E11",
            fg=TEXT,
            relief="flat",
            font=("Consolas", 7),
            height=8,
            wrap="word",
            padx=8,
            pady=8,
            state="disabled",
        )
        self.artifact_text.pack(fill="x")

        about = self._card(right, "08  /  SUPPORTED INPUTS")
        about.pack(fill="x")
        tk.Label(about, text="CMake · Cargo · .NET · Go\nPython · Node · Java · Make\n\nNative desktop / CLI\nPortable ZIP + SHA-256", bg=PANEL,
                 fg=MUTED, font=("Segoe UI", 9), justify="left").pack(anchor="w")

    def _set_pipeline(self, active: str, completed: set[str] | None = None) -> None:
        """Render the real workbench stage without implying unverified progress."""
        completed = completed or set()
        for stage, label in self.pipeline_labels.items():
            if stage in completed:
                label.configure(text=f"✓ {stage}", bg="#1D3529", fg=GREEN)
            elif stage == active:
                label.configure(text=f"● {stage}", bg=ACCENT, fg="#101214")
            else:
                label.configure(text=stage, bg=PANEL_HI, fg=MUTED)

    def _handle_resize(self, event: tk.Event) -> None:
        if event.widget is not self:
            return
        width = max(180, min(290, int(event.width * 0.22)))
        if hasattr(self, "project_title"):
            self.project_title.configure(wraplength=width)
            self.project_path.configure(wraplength=width)

    def _refresh_target_choices(self) -> None:
        if not self.project:
            self.target_selector.configure(values=(), state="disabled")
            self.target_select_var.set("")
            return
        manifest_path = self.project.root / "builder-upt.json"
        if not manifest_path.is_file():
            self.manifest = None
            self.target_selector.configure(values=(), state="disabled")
            self.target_select_var.set("")
            return
        try:
            self.manifest = load_manifest(manifest_path)
        except BuilderError as error:
            self.manifest = None
            self.target_selector.configure(values=(), state="disabled")
            self.target_select_var.set("")
            self._append(f"Manifest needs attention: {error}")
            return
        target_ids = [target["target_id"] for target in self.manifest["targets"]]
        self.target_selector.configure(values=target_ids, state="readonly" if target_ids else "disabled")
        if self.target_select_var.get() not in target_ids:
            self.target_select_var.set(target_ids[0] if target_ids else "")

    def _target_changed(self, _event: tk.Event | None = None) -> None:
        self.plan = None
        self.build_button.configure(state="disabled")
        self._clear_steps()
        if self.project:
            self.prepare_build()

    def _clear_steps(self) -> None:
        for item in self.steps.get_children():
            self.steps.delete(item)
        self.step_details.configure(state="normal")
        self.step_details.delete("1.0", "end")
        self.step_details.insert("1.0", "Select a step to inspect its exact argv, dependencies, timeout and expected outputs.")
        self.step_details.configure(state="disabled")

    def copy_selected_argv(self) -> None:
        if not self.plan:
            return
        selection = self.steps.selection()
        if not selection:
            messagebox.showinfo("No step selected", "Select a step in the Step Graph first.", parent=self)
            return
        step = next((item for item in self.plan.ordered_steps if item.step_id == selection[0]), None)
        if step is None:
            return
        payload = json.dumps(list(step.argv), ensure_ascii=False, indent=2)
        self.clipboard_clear()
        self.clipboard_append(payload)
        self.status_var.set(f"ARGV COPIED  /  {step.step_id}")

    def _show_step_details(self, _event: tk.Event | None = None) -> None:
        if not self.plan:
            return
        selection = self.steps.selection()
        if not selection:
            return
        selected_id = selection[0]
        step = next((item for item in self.plan.ordered_steps if item.step_id == selected_id), None)
        if step is None:
            return
        output = safe_output_root(default_cache_root(), self.project.root) if self.project else None
        lines = [
            f"STEP: {step.step_id}",
            f"DEPENDENCIES: {', '.join(step.dependencies) or '(none)'}",
            f"TOOLCHAIN: {step.toolchain}",
            f"TIMEOUT: {step.timeout_seconds}s",
            f"WORKING DIRECTORY: {self.project.root if self.project else '—'}",
            f"OUTPUT DIRECTORY: {output or '—'}",
            "ARGV (each item is passed as a separate argument):",
        ]
        lines.extend(f"  [{index}] {json.dumps(argument, ensure_ascii=False)}"
                     for index, argument in enumerate(step.argv))
        lines.append(f"EXPECTED OUTPUTS: {', '.join(step.expected_artifacts) or '(none declared)'}")
        self.step_details.configure(state="normal")
        self.step_details.delete("1.0", "end")
        self.step_details.insert("1.0", "\n".join(lines))
        self.step_details.configure(state="disabled")

    def _populate_artifacts(self, receipt: dict[str, object]) -> None:
        self.artifact_text.configure(state="normal")
        self.artifact_text.delete("1.0", "end")
        artifacts = receipt.get("artifacts", [])
        if not artifacts:
            self.artifact_text.insert("1.0", "No expected artifacts were declared.\nA successful process exit is not artifact verification.")
        else:
            for item in artifacts:
                self.artifact_text.insert(
                    "end",
                    f"{item.get('status', 'unknown').upper()} · {item.get('artifact_id', '')}\n"
                    f"PATH  {item.get('path', '')}\n"
                    f"SIZE  {item.get('size', 0)} bytes\n"
                    f"SHA256 {item.get('digest', '')}\n\n",
                )
        self.artifact_text.configure(state="disabled")

    def cancel_build(self) -> None:
        if not self.busy:
            return
        self.cancel_event.set()
        self.cancel_button.configure(state="disabled")
        self.status_var.set("CANCELLATION REQUESTED  /  STOPPING PROCESS TREE")
        self.release_status.configure(text="CANCELLING", fg=ACCENT)

    def _create_menu(self) -> None:
        """Expose the application's complete command surface from one menu bar."""
        menu = tk.Menu(self, tearoff=False, bg=PANEL, fg=TEXT,
                       activebackground=PANEL_HI, activeforeground=ACCENT)
        project_menu = tk.Menu(menu, tearoff=False, bg=PANEL, fg=TEXT,
                                activebackground=PANEL_HI, activeforeground=ACCENT)
        project_menu.add_command(label="Open project…", accelerator="Ctrl+O", command=self.open_project)
        project_menu.add_command(label="Inspect selected project", command=self.inspect_project)
        project_menu.add_command(label="Create project manifest", command=self.initialize_manifest)
        menu.add_cascade(label="Project", menu=project_menu)

        build_menu = tk.Menu(menu, tearoff=False, bg=PANEL, fg=TEXT,
                             activebackground=PANEL_HI, activeforeground=ACCENT)
        build_menu.add_command(label="Validate build plan", accelerator="Ctrl+R", command=self.prepare_build)
        build_menu.add_command(label="Run approved build…", command=self.start_build)
        build_menu.add_command(label="Create portable package…", command=self.package_project)
        build_menu.add_separator()
        build_menu.add_command(label="Verify build receipt…", command=self.verify_receipt)
        build_menu.add_command(label="Verify portable ZIP…", command=self.verify_package)
        build_menu.add_command(label="Verify checksum tree…", command=self.verify_checksums)
        menu.add_cascade(label="Build", menu=build_menu)

        tools_menu = tk.Menu(menu, tearoff=False, bg=PANEL, fg=TEXT,
                             activebackground=PANEL_HI, activeforeground=ACCENT)
        tools_menu.add_command(label="Toolchain inventory", command=self._refresh_toolchains)
        tools_menu.add_command(label="Run host diagnostics", command=self.run_doctor)
        tools_menu.add_separator()
        tools_menu.add_command(label="Runtime policy calculator…", command=self.show_runtime_policy)
        menu.add_cascade(label="Tools", menu=tools_menu)
        self.configure(menu=menu)

    def show_runtime_policy(self) -> None:
        """Expose the CLI's bounded runtime policy calculator through the native UI."""
        dialog = tk.Toplevel(self)
        dialog.title("Builder-UPT · Runtime Policy")
        dialog.transient(self)
        dialog.resizable(False, False)
        dialog.configure(bg=BG)
        dialog.columnconfigure(1, weight=1)

        ttk.Label(
            dialog,
            text="RUNTIME POLICY / EXPLICIT HOST SNAPSHOT",
            foreground=ACCENT,
            font=("Segoe UI Semibold", 10),
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(16, 6))
        ttk.Label(
            dialog,
            text=("Введите измеренные или тестовые значения. Это вычисление политики, "
                  "оно не запускает сборку и не меняет scheduler/priority системы."),
            wraplength=520,
            style="Muted.TLabel",
        ).grid(row=1, column=0, columnspan=2, sticky="w", padx=16, pady=(0, 12))

        fields = (
            ("cpu_percent", "CPU load (%)", "0"),
            ("memory_percent", "Memory load (%)", "0"),
            ("io_wait_percent", "I/O wait (%)", "0"),
            ("queue_depth", "Queue depth", "0"),
            ("cpu_count", "Available CPU count (optional)", ""),
            ("limit", "Worker limit (optional)", ""),
            ("retry_attempt", "Retry attempt", "1"),
        )
        variables: dict[str, tk.StringVar] = {}
        for row, (key, label, initial) in enumerate(fields, start=2):
            ttk.Label(dialog, text=label).grid(
                row=row, column=0, sticky="w", padx=(16, 12), pady=5)
            variable = tk.StringVar(value=initial)
            variables[key] = variable
            ttk.Entry(dialog, textvariable=variable, width=24).grid(
                row=row, column=1, sticky="ew", padx=(0, 16), pady=5)

        result = {"submitted": False}

        def calculate() -> None:
            arguments = ["runtime"]
            try:
                for key in ("cpu_percent", "memory_percent", "io_wait_percent",
                            "queue_depth", "retry_attempt"):
                    value = variables[key].get().strip()
                    if not value:
                        raise ValueError(f"{key} is required")
                    number = float(value) if key.endswith("_percent") else int(value)
                    if number < 0:
                        raise ValueError(f"{key} cannot be negative")
                    arguments.extend([f"--{key.replace('_', '-')}", str(number)])
                for key in ("cpu_count", "limit"):
                    value = variables[key].get().strip()
                    if value:
                        number = int(value)
                        if number < 1:
                            raise ValueError(f"{key} must be at least 1")
                        arguments.extend([f"--{key.replace('_', '-')}", str(number)])
            except ValueError as exc:
                messagebox.showerror("Invalid runtime snapshot", str(exc), parent=dialog)
                return

            result["submitted"] = True
            dialog.destroy()
            self._run_cli_action(arguments, "Runtime policy")

        buttons = ttk.Frame(dialog)
        buttons.grid(row=len(fields) + 2, column=0, columnspan=2,
                     sticky="e", padx=16, pady=16)
        ttk.Button(buttons, text="Cancel", command=dialog.destroy).pack(side="right")
        ttk.Button(buttons, text="Calculate", style="Accent.TButton",
                   command=calculate).pack(side="right", padx=(0, 8))
        dialog.grab_set()
        dialog.wait_window()

    def _run_cli_action(self, arguments: list[str], heading: str) -> int:
        """Run a canonical read-only/init CLI action and capture its report in the GUI."""
        output = io.StringIO()
        error_output = io.StringIO()
        try:
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(error_output):
                result = cli_main(arguments)
            code = int(result or 0)
        except SystemExit as exc:
            code = int(exc.code) if isinstance(exc.code, int) else 1
        except Exception as exc:
            code = 1
            error_output.write(f"{type(exc).__name__}: {exc}\n")

        rendered = output.getvalue().strip()
        errors = error_output.getvalue().strip()
        self._append(f"\n{heading}  /  {'PASS' if code == 0 else 'FAILED'}")
        if rendered:
            self._append(rendered)
        if errors:
            self._append(errors)
        self.status_var.set(f"{heading.upper()}  /  {'COMPLETE' if code == 0 else 'NEEDS ATTENTION'}")
        return code

    def inspect_project(self) -> None:
        if not self.project:
            messagebox.showinfo("No project", "Open a project folder first.", parent=self)
            return
        self._run_cli_action(["inspect", str(self.project.root)], "PROJECT INSPECTION")

    def initialize_manifest(self) -> None:
        if not self.project:
            messagebox.showinfo("No project", "Open a project folder first.", parent=self)
            return
        destination = self.project.root / "builder-upt.json"
        if destination.exists():
            messagebox.showinfo(
                "Manifest already exists",
                "builder-upt.json is already present. Inspect or edit it explicitly; the application will not replace it.",
                parent=self,
            )
            return
        if not messagebox.askyesno(
            "Create project manifest",
            f"Create a starter builder-upt.json for:\n{self.project.root}\n\nNo build command will run.",
            parent=self,
        ):
            return
        if self._run_cli_action(["init", str(self.project.root)], "MANIFEST INITIALIZATION") == 0:
            self._refresh_target_choices()
            self._append("Review every declared command before approving a build.")
            self.inspect_project()

    def run_doctor(self) -> None:
        self._run_cli_action(["doctor"], "HOST DIAGNOSTICS")

    def _append(self, value: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", value + ("" if value.endswith("\n") else "\n"))
        current_chars = self.log.count("1.0", "end-1c", "chars")
        if current_chars and current_chars[0] > 200_000:
            self.log.delete("1.0", f"1.0 + {current_chars[0] - 150_000} chars")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _refresh_toolchains(self) -> None:
        for item in self.matrix.get_children():
            self.matrix.delete(item)
        for tool in inventory():
            status = tool.version or ("available" if tool.available else "not installed")
            self.matrix.insert("", "end", values=(tool.name, status, tool.executable or "—"))

    def open_project(self) -> None:
        if self.busy:
            messagebox.showwarning("Build running", "Wait for or cancel the active build before switching projects.", parent=self)
            return
        selected = filedialog.askdirectory(title="Select project folder")
        if not selected:
            return
        try:
            from builder_upt.detect import detect_project
            self.project = detect_project(Path(selected))
        except BuilderError as error:
            messagebox.showwarning("Project not recognized", f"{error.code}: {error.message}", parent=self)
            return
        self.project_title.configure(text=self.project.name)
        self.project_path.configure(text=str(self.project.root))
        self.detected.configure(text=f"BUILD SYSTEM  /  {self.project.kind.upper()}")
        output = safe_output_root(default_cache_root(), self.project.root)
        self.output_text.configure(text=f"OUTPUT  /  {output}")
        self.package_button.configure(state="normal")
        self.build_button.configure(state="disabled")
        self.cancel_button.configure(state="disabled")
        self.plan = None
        self.receipt = None
        self._refresh_target_choices()
        self._clear_steps()
        self._populate_artifacts({})
        self.safety_text.configure(
            text=f"Shell: blocked by default\nConfirmation: required\nOutput: {output}\nTimeout: per-step manifest value"
        )
        self._set_pipeline("PLAN", {"INSPECT"})
        self._append(f"\nPROJECT  {self.project.root}\nDETECTED {self.project.kind}\nCACHE    {output}")
        self.status_var.set("PROJECT INSPECTED  /  SELECT TARGET AND VALIDATE PLAN")
        self.release_status.configure(text="INSPECTED", fg=ACCENT)
        self.target_var.set(f"Detected: {self.project.kind}")

    def prepare_build(self) -> None:
        if self.busy:
            return
        if not self.project:
            messagebox.showinfo("No project", "Open a project folder first.", parent=self)
            return
        path = self.project.root / "builder-upt.json"
        if not path.is_file():
            messagebox.showwarning(
                "Manifest required",
                "Run builder-upt init in this project, then review builder-upt.json.",
                parent=self,
            )
            return
        try:
            self.manifest = load_manifest(path)
            targets = self.manifest["targets"]
            selected_id = self.target_select_var.get().strip()
            target = next((item for item in targets if item["target_id"] == selected_id), targets[0])
            self.target_select_var.set(target["target_id"])
            self.plan = build_plan(self.manifest["project_id"], target, target["steps"])
        except (BuilderError, KeyError, IndexError, StopIteration) as error:
            messagebox.showerror("Build plan rejected", str(error), parent=self)
            self.plan = None
            self.build_button.configure(state="disabled")
            self._clear_steps()
            return

        self._clear_steps()
        for step in self.plan.ordered_steps:
            self.steps.insert(
                "",
                "end",
                iid=step.step_id,
                values=(
                    step.step_id,
                    ", ".join(step.dependencies) or "—",
                    step.toolchain,
                    f"{step.timeout_seconds}s",
                ),
            )
        self.receipt = None
        self._populate_artifacts({})
        self.build_button.configure(state="normal")
        self.release_status.configure(text="PLAN VALIDATED", fg=GREEN)
        self.target_var.set(f"Target: {self.plan.target_id}\nSteps: {len(self.plan.ordered_steps)}")
        self.status_var.set("PLAN VALIDATED  /  REVIEW EXACT ARGUMENTS BEFORE BUILD")
        self._set_pipeline("REVIEW", {"INSPECT", "PLAN"})
        self.safety_text.configure(
            text=f"Shell: blocked by default\nConfirmation: required\nOutput: {safe_output_root(default_cache_root(), self.project.root)}\nTimeout: {max(step.timeout_seconds for step in self.plan.ordered_steps)}s max per step"
        )
        self._append("\nPLAN VALIDATED — no command has been run. Inspect each step's argv below.")
        if self.plan.ordered_steps:
            first = self.plan.ordered_steps[0]
            self.steps.selection_set(first.step_id)
            self.steps.focus(first.step_id)
            self._show_step_details()

    def start_build(self) -> None:
        if self.busy or not self.project or not self.plan:
            return
        output = safe_output_root(default_cache_root(), self.project.root)
        command_review = "\n".join(
            f"{step.step_id}: argv={json.dumps(list(step.argv), ensure_ascii=False)} · timeout={step.timeout_seconds}s"
            for step in self.plan.ordered_steps
        )
        if len(command_review) > 2800:
            command_review = command_review[:2800] + "\n… Full argument vectors remain available in the Step Details panel."
        confirmation = (
            f"Run {len(self.plan.ordered_steps)} declared step(s)?\n\n"
            f"Output: {output}\nShell expansion: disabled\n"
            f"Each step uses a direct argv array and its declared timeout.\n"
            f"Process-tree cancellation is available while the build runs.\n\n"
            f"{command_review}"
        )
        if not messagebox.askyesno("Review and confirm build execution", confirmation, parent=self):
            return
        self.cancel_event.clear()
        self.busy = True
        self.build_button.configure(state="disabled")
        self.target_selector.configure(state="disabled")
        self.cancel_button.configure(state="normal")
        self.status_var.set("BUILD RUNNING  /  SOURCE TREE UNCHANGED")
        self.release_status.configure(text="BUILDING", fg=ACCENT)
        self._set_pipeline("BUILD", {"INSPECT", "PLAN", "REVIEW"})
        threading.Thread(target=self._build_worker, daemon=True).start()

    def _build_worker(self, plan: Any, project_root: Path) -> None:
        try:
            receipt = run_plan(
                self.plan,
                self.project.root,
                confirm=True,
                log=lambda line: self.events.put(("line", line)),
                cancel_event=self.cancel_event,
            )
            self.events.put(("done", receipt))
        except Exception as error:
            self.events.put(("error", str(error)))

    def _poll(self) -> None:
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "line":
                    self._append(value)
                elif kind == "done":
                    self.busy = False
                    self.cancel_button.configure(state="disabled")
                    self.target_selector.configure(state="readonly" if self.target_select_var.get() else "disabled")
                    self.build_button.configure(state="normal")
                    self.receipt = value
                    self._populate_artifacts(value)
                    artifacts = value.get("artifacts", [])
                    all_verified = bool(artifacts) and all(item.get("status") == "verified" for item in artifacts)
                    if all_verified:
                        self._set_pipeline("PACKAGE", {"INSPECT", "PLAN", "REVIEW", "BUILD", "VERIFY"})
                        self.status_var.set("ARTIFACTS VERIFIED  /  RECEIPT WRITTEN")
                        self.release_status.configure(text="ARTIFACTS VERIFIED", fg=GREEN)
                    else:
                        self._set_pipeline("VERIFY", {"INSPECT", "PLAN", "REVIEW", "BUILD"})
                        self.status_var.set("BUILD SUCCEEDED  /  NO DECLARED ARTIFACTS TO VERIFY")
                        self.release_status.configure(text="BUILD SUCCEEDED · NO OUTPUT CONTRACT", fg=ACCENT)
                    self._append(json.dumps(value, indent=2, ensure_ascii=False))
                else:
                    self.busy = False
                    self.cancel_button.configure(state="disabled")
                    self.target_selector.configure(state="readonly" if self.target_select_var.get() else "disabled")
                    # A failed or cancelled attempt cannot be replayed from stale
                    # planning state. The user must validate a fresh plan first.
                    self.plan = None
                    self.build_button.configure(state="disabled")
                    cancelled = "cancelled" in str(value).casefold()
                    if cancelled:
                        self.status_var.set("BUILD CANCELLED  /  REVALIDATE PLAN BEFORE RETRY")
                        self.release_status.configure(text="CANCELLED", fg=ACCENT)
                    else:
                        self.status_var.set("BUILD FAILED  /  REVALIDATE PLAN BEFORE RETRY")
                        self.release_status.configure(text="BUILD FAILED", fg=RED)
                    self._set_pipeline("BUILD", {"INSPECT"})
                    if self.project:
                        try:
                            output = safe_output_root(default_cache_root(), self.project.root)
                            receipt_path = output / "builder-upt-receipt.json"
                            if receipt_path.is_file():
                                self.receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
                                self._populate_artifacts(self.receipt)
                        except (OSError, ValueError):
                            pass
                    self._append("ERROR  " + str(value))
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def package_project(self) -> None:
        if self.busy:
            messagebox.showwarning("Build running", "Wait for or cancel the active build before packaging.", parent=self)
            return
        if not self.project:
            return
        destination = filedialog.asksaveasfilename(
            parent=self,
            title="Create portable ZIP",
            initialfile=f"{self.project.name}-portable.zip",
            defaultextension=".zip",
            filetypes=[("ZIP archive", "*.zip")],
        )
        if not destination:
            return
        try:
            from builder_upt.packaging import collect_files, create_portable_zip, write_checksums
            source_root = self.project.root.resolve()
            files = collect_files(source_root)
        except BuilderError as error:
            messagebox.showerror("Packaging failed", str(error), parent=self)
            return
        preview = "\n".join(path.relative_to(source_root).as_posix() for path in files[:28])
        if len(files) > 28:
            preview += f"\n… and {len(files) - 28} more file(s)"
        review = (
            f"Create a portable archive from {source_root}?\n\n"
            f"Eligible files: {len(files)}\nDestination: {destination}\n"
            "Secrets, credentials, VCS directories, caches and symlinks are excluded.\n\n"
            f"Included-file preview:\n{preview}"
        )
        if not messagebox.askyesno("Review package contents", review, parent=self):
            return
        try:
            result = create_portable_zip(source_root, Path(destination))
            checksum_file = write_checksums(Path(destination).parent)
        except BuilderError as error:
            messagebox.showerror("Packaging failed", str(error), parent=self)
            return
        completed = {"INSPECT"}
        if self.plan:
            completed.update({"PLAN", "REVIEW"})
        if self.receipt and self.receipt.get("status") == "succeeded":
            completed.add("BUILD")
            artifacts = self.receipt.get("artifacts", [])
            if artifacts and all(item.get("status") == "verified" for item in artifacts):
                completed.add("VERIFY")
        completed.add("PACKAGE")
        self._set_pipeline("PACKAGE", completed)
        self._append(
            f"\nPACKAGE CREATED  {result['path']}\n"
            f"SHA-256  {result['sha256']}\n"
            f"CHECKSUMS  {checksum_file}"
        )
        messagebox.showinfo(
            "Portable package created",
            f"{result['path']}\n\nSHA-256: {result['sha256']}\nChecksums: {checksum_file}",
            parent=self,
        )

def main() -> int:
    """Launch the packaged Builder-UPT desktop workbench."""
    app = BuilderWorkbench()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
