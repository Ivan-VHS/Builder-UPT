"""Builder-UPT native desktop workbench. Built with Python's Tk toolkit."""
from __future__ import annotations
import contextlib
import io
import json
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from builder_upt.detect import detect_project, inventory
from builder_upt.cli import main as cli_main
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
        self.minsize(1040, 680)
        self.configure(bg=BG)
        self.project = None
        self.manifest = None
        self.plan = None
        self.busy = False
        self.events: queue.Queue[tuple[str, str]] = queue.Queue()
        self._style()
        self._layout()
        self._create_menu()
        self._refresh_toolchains()
        self.after(100, self._poll)
        self.bind("<Control-o>", lambda _event: self.open_project())
        self.bind("<Control-r>", lambda _event: self.prepare_build())
        self.bind("<Control-Shift-i>", lambda _event: self.inspect_project())
        self.bind("<Control-Shift-m>", lambda _event: self.initialize_manifest())
        self.bind("<Control-Shift-d>", lambda _event: self.run_doctor())

    def _style(self) -> None:
        if apply_sovereign_theme is not None:
            apply_sovereign_theme(self)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=PANEL, foreground=TEXT)
        style.configure("Muted.TLabel", background=PANEL, foreground=MUTED)
        style.configure("Accent.TButton", background=ACCENT, foreground="#101214", padding=(15, 10), borderwidth=0,
                        font=("Segoe UI Semibold", 10))
        style.map("Accent.TButton", background=[("active", "#FFE27A"), ("disabled", "#645A20")])
        style.configure("Quiet.TButton", background=PANEL_HI, foreground=TEXT, padding=(12, 9), borderwidth=0)
        style.map("Quiet.TButton", background=[("active", "#29323B")])
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=29,
                        borderwidth=0, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background=PANEL_HI, foreground=MUTED, relief="flat", font=("Segoe UI Semibold", 9))
        style.map("Treeview", background=[("selected", "#3B3520")], foreground=[("selected", TEXT)])

    def _card(self, parent: tk.Widget, title: str) -> ttk.Frame:
        frame = ttk.Frame(parent, style="Panel.TFrame", padding=14)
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

        log_panel = self._card(centre, "03  /  EXECUTION CONSOLE")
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
        self.target_choice_var = tk.StringVar()
        ttk.Label(detail, text="BUILD TARGET", style="Muted.TLabel").pack(anchor="w", pady=(12, 4))
        self.target_selector = ttk.Combobox(
            detail,
            textvariable=self.target_choice_var,
            state="disabled",
            width=24,
        )
        self.target_selector.pack(fill="x")
        self.target_selector.bind("<<ComboboxSelected>>", lambda _event: self.prepare_build())
        tk.Label(detail, textvariable=self.target_var, bg=PANEL, fg=TEXT, font=("Segoe UI Semibold", 10),
                 wraplength=200, justify="left").pack(anchor="w", pady=(8, 5))
        tk.Label(detail, text="PLAN ONLY until you explicitly confirm. No remote execution, no hidden shell, no source rewriting.",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 8), wraplength=205, justify="left").pack(anchor="w")
        ttk.Button(detail, text="REFRESH TOOLCHAINS", style="Quiet.TButton", command=self._refresh_toolchains).pack(fill="x", pady=(14, 0))

        about = self._card(right, "05  /  SUPPORTED INPUTS")
        about.pack(fill="x")
        tk.Label(about, text="CMake · Cargo · .NET · Go\nPython · Node · Java · Make\n\nNative desktop / CLI\nPortable ZIP + SHA-256", bg=PANEL,
                 fg=MUTED, font=("Segoe UI", 9), justify="left").pack(anchor="w")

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
        menu.add_cascade(label="Tools", menu=tools_menu)
        self.configure(menu=menu)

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
            self._append("Review every declared command before approving a build.")
            self.inspect_project()

    def run_doctor(self) -> None:
        self._run_cli_action(["doctor"], "HOST DIAGNOSTICS")

    def _append(self, value: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", value + ("" if value.endswith("\n") else "\n"))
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
            messagebox.showinfo("Operation running", "Wait for the current operation to finish.", parent=self)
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
        self.plan = None
        self.manifest = None
        self.target_choice_var.set("")
        self.target_selector.configure(values=(), state="disabled")
        self._append(f"\nPROJECT  {self.project.root}\nDETECTED {self.project.kind}\nCACHE    {output}")
        self.status_var.set("PROJECT INSPECTED  /  VALIDATE PLAN TO CONTINUE")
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
            target_ids = [target["target_id"] for target in targets]
            self.target_selector.configure(values=target_ids, state="readonly")
            selected_id = self.target_choice_var.get()
            chosen = next(
                (target for target in targets if target["target_id"] == selected_id),
                targets[0],
            )
            self.target_choice_var.set(chosen["target_id"])
            self.plan = build_plan(
                self.manifest["project_id"],
                chosen,
                chosen["steps"],
            )
        except (BuilderError, KeyError, IndexError, StopIteration) as error:
            messagebox.showerror("Build plan rejected", str(error), parent=self)
            self.plan = None
            self.build_button.configure(state="disabled")
            return
        self.build_button.configure(state="normal")
        self.release_status.configure(text="PLAN VALIDATED", fg=GREEN)
        target_output = safe_output_root(
            default_cache_root(),
            self.project.root,
            project_cache_path(self.project.root, self.plan.target_id),
        )
        self.output_text.configure(text=f"OUTPUT  /  {target_output}")
        self.target_var.set(
            f"Maturity: {self.plan.target_maturity.upper()}\n"
            f"Steps: {len(self.plan.ordered_steps)}\n"
            f"Plan SHA-256: {self.plan.plan_sha256[:20]}…"
        )
        self.status_var.set("PLAN VALIDATED  /  AWAITING EXPLICIT BUILD CONFIRMATION")
        self._append(
            f"\nPLAN VALIDATED — commands have not been run.\n"
            f"TARGET  {self.plan.target_id}\n"
            f"MATURITY  {self.plan.target_maturity}\n"
            f"PLAN SHA-256  {self.plan.plan_sha256}"
        )
        for step in self.plan.ordered_steps:
            self._append(f"  {step.step_id}: {' '.join(step.argv)}")

    def start_build(self) -> None:
        if self.busy or not self.project or not self.plan:
            return
        plan = self.plan
        project_root = self.project.root
        output = safe_output_root(
            default_cache_root(),
            project_root,
            project_cache_path(project_root, plan.target_id),
        )
        prompt = (
            f"Target: {plan.target_id}\n"
            f"Maturity: {plan.target_maturity}\n"
            f"Steps: {len(plan.ordered_steps)}\n"
            f"Plan SHA-256: {plan.plan_sha256}\n\n"
            f"Output: {output}\n\n"
            "Only direct argv commands will run. Build scripts still execute with your current OS permissions. Continue?"
        )
        if not messagebox.askyesno("Confirm build execution", prompt, parent=self):
            return
        self.busy = True
        self.build_button.configure(state="disabled")
        self.package_button.configure(state="disabled")
        self.status_var.set("BUILD RUNNING  /  OUTPUT DIRECTORY LOCKED")
        self.release_status.configure(text="BUILDING", fg=ACCENT)
        threading.Thread(
            target=self._build_worker,
            args=(plan, project_root),
            name="builder-upt-build",
            daemon=True,
        ).start()

    def _build_worker(self, plan: Any, project_root: Path) -> None:
        try:
            receipt = run_plan(plan, project_root, confirm=True, log=lambda line: self.events.put(("line", line)))
            self.events.put(("done", json.dumps(receipt, indent=2, ensure_ascii=False)))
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
                    self.status_var.set("BUILD SUCCEEDED  /  RECEIPT WRITTEN")
                    self.release_status.configure(text="BUILD PASSED", fg=GREEN)
                    self.build_button.configure(state="normal")
                    self.package_button.configure(state="normal" if self.project else "disabled")
                    self._append(value)
                elif kind == "verified":
                    self.busy = False
                    self.status_var.set("VERIFICATION PASSED  /  EVIDENCE MATCHES")
                    self.release_status.configure(text="VERIFIED", fg=GREEN)
                    self.build_button.configure(state="normal" if self.plan else "disabled")
                    self.package_button.configure(state="normal" if self.project else "disabled")
                    self._append(value)
                elif kind == "verify_error":
                    self.busy = False
                    self.status_var.set("VERIFICATION FAILED  /  EVIDENCE REJECTED")
                    self.release_status.configure(text="VERIFY FAILED", fg=RED)
                    self.build_button.configure(state="normal" if self.plan else "disabled")
                    self.package_button.configure(state="normal" if self.project else "disabled")
                    self._append("VERIFICATION ERROR  " + value)
                elif kind == "package_done":
                    self.busy = False
                    self.status_var.set("PACKAGE VERIFIED  /  CHECKSUMS WRITTEN")
                    self.release_status.configure(text="PACKAGE READY", fg=GREEN)
                    self.build_button.configure(state="normal" if self.plan else "disabled")
                    self.package_button.configure(state="normal" if self.project else "disabled")
                    self._append(value)
                    try:
                        report = json.loads(value)
                        messagebox.showinfo(
                            "Portable package created",
                            f"{report['path']}\n\nSHA-256: {report['sha256']}\n\nChecksums: {report['checksums_path']}",
                            parent=self,
                        )
                    except (KeyError, json.JSONDecodeError):
                        pass
                elif kind == "package_error":
                    self.busy = False
                    self.status_var.set("PACKAGING FAILED  /  SEE EXECUTION CONSOLE")
                    self.release_status.configure(text="PACKAGE FAILED", fg=RED)
                    self.build_button.configure(state="normal" if self.plan else "disabled")
                    self.package_button.configure(state="normal" if self.project else "disabled")
                    self._append("PACKAGING ERROR  " + value)
                else:
                    self.busy = False
                    self.status_var.set("BUILD FAILED  /  SEE EXECUTION CONSOLE")
                    self.release_status.configure(text="BUILD FAILED", fg=RED)
                    self.build_button.configure(state="normal")
                    self.package_button.configure(state="normal" if self.project else "disabled")
                    self._append("ERROR  " + value)
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def package_project(self) -> None:
        if self.busy or not self.project:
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
        reproducible = messagebox.askyesno(
            "Reproducible package",
            "Normalize ZIP timestamps so identical file bytes and metadata produce the same archive hash?",
            parent=self,
        )
        source = self.project.root
        target = Path(destination)
        self.busy = True
        self.build_button.configure(state="disabled")
        self.package_button.configure(state="disabled")
        self.status_var.set("PACKAGING  /  VERIFYING ARCHIVE")
        self.release_status.configure(text="PACKAGING", fg=ACCENT)

        def worker() -> None:
            try:
                from builder_upt.packaging import create_portable_zip, write_checksums

                result = create_portable_zip(
                    source,
                    target,
                    product_name=source.name,
                    reproducible=reproducible,
                )
                checksum_path = write_checksums(target.parent)
                result["checksums_path"] = str(checksum_path)
                self.events.put(("package_done", json.dumps(result, indent=2, ensure_ascii=False)))
            except Exception as error:
                self.events.put(("package_error", f"{type(error).__name__}: {error}"))

        threading.Thread(target=worker, name="builder-upt-package", daemon=True).start()

    def _start_verification(self, kind: str, path: Path, heading: str) -> None:
        if self.busy:
            return
        self.busy = True
        self.build_button.configure(state="disabled")
        self.package_button.configure(state="disabled")
        self.status_var.set(f"{heading.upper()}  /  VERIFYING")
        self.release_status.configure(text="VERIFYING", fg=ACCENT)

        def worker() -> None:
            try:
                if kind == "receipt":
                    from builder_upt.receipts import verify_build_receipt
                    report = verify_build_receipt(path)
                elif kind == "package":
                    from builder_upt.packaging import verify_portable_zip
                    report = verify_portable_zip(path)
                else:
                    from builder_upt.packaging import verify_checksums
                    report = verify_checksums(path)
                self.events.put(("verified", f"{heading}  /  PASS\n" + json.dumps(report, indent=2, ensure_ascii=False)))
            except Exception as error:
                self.events.put(("verify_error", f"{heading}  /  FAILED\n{type(error).__name__}: {error}"))

        threading.Thread(target=worker, name="builder-upt-verify", daemon=True).start()

    def verify_receipt(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title="Select Builder-UPT build receipt",
            filetypes=[("Build receipt", "builder-upt-receipt.json"), ("JSON file", "*.json")],
        )
        if path:
            self._start_verification("receipt", Path(path), "BUILD RECEIPT")

    def verify_package(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title="Select portable ZIP package",
            filetypes=[("ZIP archive", "*.zip")],
        )
        if path:
            self._start_verification("package", Path(path), "PORTABLE ZIP")

    def verify_checksums(self) -> None:
        path = filedialog.askdirectory(
            parent=self,
            title="Select directory containing SHA256SUMS.txt",
        )
        if path:
            self._start_verification("checksums", Path(path), "CHECKSUM TREE")


def main() -> int:
    """Launch the packaged Builder-UPT desktop workbench."""
    app = BuilderWorkbench()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
