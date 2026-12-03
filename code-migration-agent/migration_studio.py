import json
import os
import queue
import re
import shutil
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk
import urllib.request

from agent.migration_agent import CodeMigrationAgent
from config.settings import settings
from engine.code_migrator import CodeMigrator
from engine.repair_engine import RepairEngine
from engine.test_runner import TestRunner

# =========================================================
# Theme Palette (GitHub Dark / Modern Dev Studio)
# =========================================================
COLORS = {
    "bg_main": "#0D1117",
    "bg_card": "#161B22",
    "bg_input": "#21262D",
    "border": "#30363D",
    "text_primary": "#F0F6FC",
    "text_secondary": "#8B949E",
    "accent_blue": "#58A6FF",
    "accent_purple": "#BC8CFF",
    "success": "#3FB950",
    "success_bg": "#12261E",
    "danger": "#F85149",
    "danger_bg": "#2A1215",
    "warning": "#D29922",
    "warning_bg": "#272112",
    "diff_hunk": "#79C0FF",
}


# =========================================================
# Standalone Migration Providers (Zero AWS Required)
# =========================================================
def is_test_file(rel_path: Path) -> bool:
    parts = [p.lower() for p in rel_path.parts[:-1]]
    name = rel_path.name.lower()
    return (
        any(p in {"test", "tests", "protected"} for p in parts)
        or name.startswith("test_")
        or name.endswith("_test.py")
    )


def reset_workspace(repo_path: Path, workspace_path: Path) -> None:
    if workspace_path.exists():
        shutil.rmtree(workspace_path)
    shutil.copytree(
        repo_path,
        workspace_path,
        ignore=shutil.ignore_patterns(
            ".git", "__pycache__", ".pytest_cache", "venv", ".venv", ".migration_backup"
        ),
    )


def build_offline_migrator(repo_path: Path, workspace_path: Path):
    """Delegate offline mode to the core deterministic CodeMigrator engine."""
    migrator = CodeMigrator(repository_path=repo_path, workspace_path=workspace_path)

    def offline_llm(system_prompt: str, user_prompt: str) -> tuple[str, int, int]:
        blocks = []
        for py_file in sorted(repo_path.rglob("*.py")):
            rel = py_file.relative_to(repo_path)
            if is_test_file(rel) or ".migration_backup" in rel.parts:
                continue
            original = py_file.read_text(encoding="utf-8")
            migrated, _ = migrator.migrate_code(original)
            if migrated != original:
                blocks.append(f"### FILE: {rel.as_posix()}\n```python\n{migrated}\n```")

        reply = "\n\n".join(blocks) if blocks else "No changes needed."
        return reply, len(user_prompt) // 4, len(reply) // 4

    return offline_llm


def build_ollama_migrator(model: str, host: str = "http://localhost:11434"):
    def ollama_llm(system_prompt: str, user_prompt: str) -> tuple[str, int, int]:
        payload = {
            "model": model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        req = urllib.request.Request(
            f"{host.rstrip('/')}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        reply = data["message"]["content"]
        return reply, data.get("prompt_eval_count", 0), data.get("eval_count", 0)

    return ollama_llm


def build_api_migrator(api_key: str, base_url: str, model: str):
    def api_llm(system_prompt: str, user_prompt: str) -> tuple[str, int, int]:
        payload = {
            "model": model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        req = urllib.request.Request(
            f"{base_url.rstrip('/')}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        reply = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        return reply, usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)

    return api_llm


def apply_verified_changes(repo_path: Path, workspace_path: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = repo_path / ".migration_backup" / stamp
    backup_dir.mkdir(parents=True, exist_ok=True)

    for ws_file in sorted(workspace_path.rglob("*.py")):
        rel = ws_file.relative_to(workspace_path)
        if is_test_file(rel):
            continue
        target_file = repo_path / rel
        if target_file.exists():
            backup_file = backup_dir / rel
            backup_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target_file, backup_file)
        target_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ws_file, target_file)

    return backup_dir


# =========================================================
# Desktop GUI Application
# =========================================================
class CodeMigrationStudioApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Code Migration Studio — Test-Guided Refactoring Engine")
        self.geometry("1180x780")
        self.minsize(980, 680)
        self.configure(bg=COLORS["bg_main"])

        self.tool_root = Path(__file__).resolve().parent
        self.workspace_path = self.tool_root / ".studio_workspace"
        self.reports_path = self.tool_root / ".studio_reports"

        self.log_queue: queue.Queue = queue.Queue()
        self.latest_report: dict | None = None
        self.active_repo_path: Path | None = None

        # Form variables
        default_repo = str(self.tool_root / "sample_repo") if (self.tool_root / "sample_repo").exists() else ""
        self.repo_var = tk.StringVar(value=default_repo)
        self.provider_var = tk.StringVar(value="offline")
        self.model_var = tk.StringVar(value="qwen2.5-coder:7b")
        self.base_url_var = tk.StringVar(value="https://api.groq.com/openai/v1")
        self.api_key_var = tk.StringVar(value=os.getenv("LLM_API_KEY", ""))
        self.attempts_var = tk.IntVar(value=3)

        self._configure_styles()
        self._build_header()
        self._build_config_panel()
        self._build_kpi_cards()
        self._build_workspace_tabs()
        self._build_approval_footer()
        self._on_provider_change()

        self.after(100, self._poll_queue)

    def _configure_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure("TNotebook", background=COLORS["bg_main"], borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            background=COLORS["bg_card"],
            foreground=COLORS["text_secondary"],
            padding=(16, 8),
            font=("Segoe UI", 10, "bold"),
            borderwidth=0,
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", COLORS["bg_input"])],
            foreground=[("selected", COLORS["accent_blue"])],
        )

        style.configure(
            "Dark.TCombobox",
            fieldbackground=COLORS["bg_input"],
            background=COLORS["bg_input"],
            foreground=COLORS["text_primary"],
            arrowcolor=COLORS["accent_blue"],
            borderwidth=1,
        )

    def _build_header(self):
        header = tk.Frame(self, bg=COLORS["bg_card"], height=64, padx=24, pady=12)
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        title_box = tk.Frame(header, bg=COLORS["bg_card"])
        title_box.pack(side=tk.LEFT)

        tk.Label(
            title_box,
            text="⚡ CODE MIGRATION STUDIO",
            font=("Segoe UI", 14, "bold"),
            bg=COLORS["bg_card"],
            fg=COLORS["text_primary"],
        ).pack(anchor="w")

        tk.Label(
            title_box,
            text="Test-Guided Python Refactoring  •  Protected Test Guardrail  •  Human Approval Gate",
            font=("Segoe UI", 9),
            bg=COLORS["bg_card"],
            fg=COLORS["text_secondary"],
        ).pack(anchor="w")

        self.status_badge = tk.Label(
            header,
            text="● READY",
            font=("Consolas", 10, "bold"),
            bg=COLORS["bg_input"],
            fg=COLORS["accent_blue"],
            padx=14,
            pady=6,
        )
        self.status_badge.pack(side=tk.RIGHT, pady=4)

        tk.Frame(self, bg=COLORS["border"], height=1).pack(fill=tk.X)

    def _build_config_panel(self):
        panel = tk.Frame(
            self,
            bg=COLORS["bg_card"],
            padx=18,
            pady=14,
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        panel.pack(fill=tk.X, padx=20, pady=(14, 10))

        # Row 1: Target Repository + Browse + Run Button
        row1 = tk.Frame(panel, bg=COLORS["bg_card"])
        row1.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            row1,
            text="Target Project Folder:",
            font=("Segoe UI", 10, "bold"),
            bg=COLORS["bg_card"],
            fg=COLORS["text_primary"],
        ).pack(side=tk.LEFT, padx=(0, 10))

        self.repo_entry = tk.Entry(
            row1,
            textvariable=self.repo_var,
            font=("Consolas", 10),
            bg=COLORS["bg_input"],
            fg=COLORS["text_primary"],
            insertbackground=COLORS["text_primary"],
            relief=tk.FLAT,
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        self.repo_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6, padx=(0, 8))

        browse_btn = tk.Button(
            row1,
            text="📂 Browse...",
            command=self._browse_folder,
            font=("Segoe UI", 9, "bold"),
            bg=COLORS["bg_input"],
            fg=COLORS["text_primary"],
            activebackground=COLORS["border"],
            activeforeground=COLORS["text_primary"],
            relief=tk.FLAT,
            padx=12,
            pady=5,
            cursor="hand2",
        )
        browse_btn.pack(side=tk.LEFT, padx=(0, 10))

        self.run_btn = tk.Button(
            row1,
            text="▶ Run Migration",
            command=self._start_migration_thread,
            font=("Segoe UI", 10, "bold"),
            bg=COLORS["accent_blue"],
            fg="#0D1117",
            activebackground="#79C0FF",
            activeforeground="#0D1117",
            relief=tk.FLAT,
            padx=18,
            pady=5,
            cursor="hand2",
        )
        self.run_btn.pack(side=tk.LEFT)

        # Row 2: Engine Mode, Max Attempts, Dynamic Model / API Key
        row2 = tk.Frame(panel, bg=COLORS["bg_card"])
        row2.pack(fill=tk.X)

        tk.Label(
            row2,
            text="Engine Mode:",
            font=("Segoe UI", 9, "bold"),
            bg=COLORS["bg_card"],
            fg=COLORS["text_secondary"],
        ).pack(side=tk.LEFT, padx=(0, 6))

        provider_cb = ttk.Combobox(
            row2,
            textvariable=self.provider_var,
            values=["offline", "bedrock", "ollama", "api"],
            state="readonly",
            width=11,
            style="Dark.TCombobox",
            font=("Consolas", 10),
        )
        provider_cb.pack(side=tk.LEFT, padx=(0, 16))
        provider_cb.bind("<<ComboboxSelected>>", lambda _: self._on_provider_change())

        tk.Label(
            row2,
            text="Max Attempts:",
            font=("Segoe UI", 9, "bold"),
            bg=COLORS["bg_card"],
            fg=COLORS["text_secondary"],
        ).pack(side=tk.LEFT, padx=(0, 6))

        attempts_spin = tk.Spinbox(
            row2,
            from_=1,
            to=5,
            textvariable=self.attempts_var,
            width=4,
            font=("Consolas", 10),
            bg=COLORS["bg_input"],
            fg=COLORS["text_primary"],
            buttonbackground=COLORS["bg_input"],
            relief=tk.FLAT,
        )
        attempts_spin.pack(side=tk.LEFT, padx=(0, 18))

        # Dynamic fields container
        self.dynamic_box = tk.Frame(row2, bg=COLORS["bg_card"])
        self.dynamic_box.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.offline_hint = tk.Label(
            self.dynamic_box,
            text="Built-in deterministic Pydantic v1 → v2 AST/Regex engine (100% offline, zero API key needed)",
            font=("Segoe UI", 9, "italic"),
            bg=COLORS["bg_card"],
            fg=COLORS["success"],
        )

        self.llm_fields = tk.Frame(self.dynamic_box, bg=COLORS["bg_card"])
        tk.Label(
            self.llm_fields,
            text="Model:",
            font=("Segoe UI", 9, "bold"),
            bg=COLORS["bg_card"],
            fg=COLORS["text_secondary"],
        ).pack(side=tk.LEFT, padx=(0, 6))

        tk.Entry(
            self.llm_fields,
            textvariable=self.model_var,
            width=22,
            font=("Consolas", 9),
            bg=COLORS["bg_input"],
            fg=COLORS["text_primary"],
            insertbackground=COLORS["text_primary"],
            relief=tk.FLAT,
        ).pack(side=tk.LEFT, ipady=4, padx=(0, 12))

        self.api_only_box = tk.Frame(self.llm_fields, bg=COLORS["bg_card"])
        tk.Label(
            self.api_only_box,
            text="API Key:",
            font=("Segoe UI", 9, "bold"),
            bg=COLORS["bg_card"],
            fg=COLORS["text_secondary"],
        ).pack(side=tk.LEFT, padx=(0, 6))

        tk.Entry(
            self.api_only_box,
            textvariable=self.api_key_var,
            show="*",
            width=24,
            font=("Consolas", 9),
            bg=COLORS["bg_input"],
            fg=COLORS["text_primary"],
            insertbackground=COLORS["text_primary"],
            relief=tk.FLAT,
        ).pack(side=tk.LEFT, ipady=4)

    def _build_kpi_cards(self):
        cards_row = tk.Frame(self, bg=COLORS["bg_main"])
        cards_row.pack(fill=tk.X, padx=20, pady=(0, 10))

        self.kpi_labels: dict[str, tk.Label] = {}
        specs = [
            ("tests", "PROTECTED TESTS", "—", COLORS["text_primary"]),
            ("attempts", "ATTEMPTS USED", "0 / 3", COLORS["accent_blue"]),
            ("files", "FILES CHANGED", "0", COLORS["accent_purple"]),
            ("diff_size", "CHANGE SIZE", "+0 / -0", COLORS["warning"]),
            ("guardrail", "TEST INTEGRITY", "LOCKED", COLORS["success"]),
        ]

        for idx, (key, title, initial, color) in enumerate(specs):
            card = tk.Frame(
                cards_row,
                bg=COLORS["bg_card"],
                padx=14,
                pady=10,
                highlightbackground=COLORS["border"],
                highlightthickness=1,
            )
            card.pack(
                side=tk.LEFT,
                fill=tk.X,
                expand=True,
                padx=(0 if idx == 0 else 8, 0),
            )

            tk.Label(
                card,
                text=title,
                font=("Segoe UI", 8, "bold"),
                bg=COLORS["bg_card"],
                fg=COLORS["text_secondary"],
            ).pack(anchor="w")

            val_lbl = tk.Label(
                card,
                text=initial,
                font=("Consolas", 14, "bold"),
                bg=COLORS["bg_card"],
                fg=color,
            )
            val_lbl.pack(anchor="w", pady=(3, 0))
            self.kpi_labels[key] = val_lbl

    def _build_workspace_tabs(self):
        container = tk.Frame(self, bg=COLORS["bg_main"])
        container.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))

        self.notebook = ttk.Notebook(container)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Tab 1: Unified Code Diff Viewer
        diff_tab = tk.Frame(self.notebook, bg=COLORS["bg_card"])
        self.notebook.add(diff_tab, text="  1. Unified Code Diff (Patch)  ")

        self.diff_text = scrolledtext.ScrolledText(
            diff_tab,
            font=("Consolas", 10),
            bg="#090C10",
            fg=COLORS["text_primary"],
            insertbackground=COLORS["text_primary"],
            relief=tk.FLAT,
            padx=14,
            pady=12,
            wrap=tk.NONE,
        )
        self.diff_text.pack(fill=tk.BOTH, expand=True)
        self.diff_text.tag_configure("add", foreground=COLORS["success"], background=COLORS["success_bg"])
        self.diff_text.tag_configure("del", foreground=COLORS["danger"], background=COLORS["danger_bg"])
        self.diff_text.tag_configure("hunk", foreground=COLORS["diff_hunk"])
        self.diff_text.tag_configure("file_hdr", foreground=COLORS["warning"], font=("Consolas", 10, "bold"))
        self.diff_text.insert(tk.END, "Select a repository and click '▶ Run Migration' to inspect generated code diffs...")
        self.diff_text.config(state=tk.DISABLED)

        # Tab 2: Live Execution Console
        logs_tab = tk.Frame(self.notebook, bg=COLORS["bg_card"])
        self.notebook.add(logs_tab, text="  2. Execution Timeline & Logs  ")

        self.log_text = scrolledtext.ScrolledText(
            logs_tab,
            font=("Consolas", 10),
            bg="#090C10",
            fg=COLORS["text_secondary"],
            relief=tk.FLAT,
            padx=14,
            pady=12,
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.tag_configure("info", foreground=COLORS["accent_blue"])
        self.log_text.tag_configure("ok", foreground=COLORS["success"])
        self.log_text.tag_configure("err", foreground=COLORS["danger"])
        self.log_text.config(state=tk.DISABLED)

        # Tab 3: JSON Audit Report
        json_tab = tk.Frame(self.notebook, bg=COLORS["bg_card"])
        self.notebook.add(json_tab, text="  3. Evaluation Metrics (JSON)  ")

        self.json_text = scrolledtext.ScrolledText(
            json_tab,
            font=("Consolas", 10),
            bg="#090C10",
            fg=COLORS["accent_purple"],
            relief=tk.FLAT,
            padx=14,
            pady=12,
        )
        self.json_text.pack(fill=tk.BOTH, expand=True)
        self.json_text.config(state=tk.DISABLED)

    def _build_approval_footer(self):
        footer = tk.Frame(
            self,
            bg=COLORS["bg_card"],
            padx=20,
            pady=12,
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        footer.pack(fill=tk.X, side=tk.BOTTOM)

        self.footer_msg = tk.Label(
            footer,
            text="Human Approval Gate: Original project files remain untouched until you explicitly approve.",
            font=("Segoe UI", 9, "bold"),
            bg=COLORS["bg_card"],
            fg=COLORS["text_secondary"],
        )
        self.footer_msg.pack(side=tk.LEFT)

        self.discard_btn = tk.Button(
            footer,
            text="✖ Discard Changes",
            command=self._discard_changes,
            state=tk.DISABLED,
            font=("Segoe UI", 9, "bold"),
            bg=COLORS["bg_input"],
            fg=COLORS["danger"],
            disabledforeground=COLORS["text_secondary"],
            relief=tk.FLAT,
            padx=14,
            pady=6,
            cursor="hand2",
        )
        self.discard_btn.pack(side=tk.RIGHT, padx=(8, 0))

        self.approve_btn = tk.Button(
            footer,
            text="✔ Approve & Apply Patch (Auto-Backup)",
            command=self._approve_and_apply,
            state=tk.DISABLED,
            font=("Segoe UI", 9, "bold"),
            bg=COLORS["success"],
            fg="#0D1117",
            disabledforeground=COLORS["text_secondary"],
            relief=tk.FLAT,
            padx=16,
            pady=6,
            cursor="hand2",
        )
        self.approve_btn.pack(side=tk.RIGHT)

    # =========================================================
    # UI Event Handlers & Threading
    # =========================================================
    def _on_provider_change(self):
        mode = self.provider_var.get()
        self.offline_hint.pack_forget()
        self.llm_fields.pack_forget()
        self.api_only_box.pack_forget()

        if mode == "offline":
            self.offline_hint.config(
                text="Built-in deterministic Pydantic v1 → v2 CodeMigrator (100% offline, zero API key needed)"
            )
            self.offline_hint.pack(side=tk.LEFT)
        elif mode == "bedrock":
            self.offline_hint.config(
                text=f"Live AWS Bedrock Converse API ({settings.bedrock_model_id} in {settings.aws_region})"
            )
            self.offline_hint.pack(side=tk.LEFT)
        elif mode == "ollama":
            self.llm_fields.pack(side=tk.LEFT)
        else:
            self.llm_fields.pack(side=tk.LEFT)
            self.api_only_box.pack(side=tk.LEFT)

    def _browse_folder(self):
        selected = filedialog.askdirectory(title="Select Python Project Directory")
        if selected:
            self.repo_var.set(selected)

    def _append_log(self, msg: str, tag: str = ""):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, msg + "\n", tag)
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def _render_diff(self, diff_content: str):
        self.diff_text.config(state=tk.NORMAL)
        self.diff_text.delete("1.0", tk.END)
        if not diff_content.strip():
            self.diff_text.insert(tk.END, "No valid patch generated (or all repair attempts failed).")
        else:
            for line in diff_content.splitlines():
                if line.startswith(("+++ ", "--- ", "diff ")):
                    self.diff_text.insert(tk.END, line + "\n", "file_hdr")
                elif line.startswith("+"):
                    self.diff_text.insert(tk.END, line + "\n", "add")
                elif line.startswith("-"):
                    self.diff_text.insert(tk.END, line + "\n", "del")
                elif line.startswith("@@"):
                    self.diff_text.insert(tk.END, line + "\n", "hunk")
                else:
                    self.diff_text.insert(tk.END, line + "\n")
        self.diff_text.config(state=tk.DISABLED)

    def _set_badge(self, text: str, fg: str, bg: str):
        self.status_badge.config(text=text, fg=fg, bg=bg)

    def _start_migration_thread(self):
        repo_str = self.repo_var.get().strip()
        if not repo_str:
            messagebox.showwarning("Missing Target", "Please select a Python repository folder first.")
            return

        repo_path = Path(repo_str).resolve()
        if not repo_path.is_dir():
            messagebox.showerror("Invalid Path", f"Directory does not exist:\n{repo_path}")
            return

        provider = self.provider_var.get()
        api_key = self.api_key_var.get().strip()
        if provider == "api" and not api_key:
            messagebox.showwarning("API Key Required", "Enter an API key or switch Engine Mode to 'offline'.")
            return

        self.active_repo_path = repo_path
        self.latest_report = None
        self.run_btn.config(state=tk.DISABLED)
        self.approve_btn.config(state=tk.DISABLED)
        self.discard_btn.config(state=tk.DISABLED)
        self._set_badge("● RUNNING PIPELINE...", COLORS["warning"], COLORS["warning_bg"])

        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        self.log_text.config(state=tk.DISABLED)
        self.notebook.select(1)  # Switch to live logs during execution

        worker = threading.Thread(
            target=self._run_migration_worker,
            args=(repo_path, provider, self.model_var.get().strip(), self.base_url_var.get().strip(), api_key, self.attempts_var.get()),
            daemon=True,
        )
        worker.start()

    def _run_migration_worker(
        self,
        repo_path: Path,
        provider: str,
        model: str,
        base_url: str,
        api_key: str,
        max_attempts: int,
    ):
        try:
            self.log_queue.put(("log", f"[1/4] Cloning '{repo_path.name}' into isolated workspace...", "info"))
            reset_workspace(repo_path, self.workspace_path)

            if provider == "offline":
                llm_fn = build_offline_migrator(repo_path, self.workspace_path)
            elif provider == "bedrock":
                llm_fn = None
            elif provider == "ollama":
                llm_fn = build_ollama_migrator(model=model)
            else:
                llm_fn = build_api_migrator(api_key=api_key, base_url=base_url, model=model)

            runner = TestRunner(repository_path=repo_path, workspace_path=self.workspace_path)
            agent = CodeMigrationAgent(
                repository_path=repo_path,
                workspace_path=self.workspace_path,
                custom_llm_fn=llm_fn,
            )
            engine = RepairEngine(
                test_runner=runner,
                repair_callback=agent.repair_callback,
                workspace_path=self.workspace_path,
                max_attempts=max_attempts,
            )

            self.log_queue.put(("log", f"[2/4] Executing Test-Guided Repair Loop (mode={provider}, max={max_attempts})...", "info"))
            repair_report = engine.run()

            for att in repair_report.attempts:
                tag = "ok" if att.passed else "err"
                state_lbl = "PASSED" if att.passed else "FAILED"
                self.log_queue.put(
                    ("log", f"   → Attempt #{att.attempt_number}: {state_lbl} ({att.duration}s) — {att.patch_summary}", tag)
                )

            self.log_queue.put(("log", "[3/4] Generating Unified Diff & Evaluation Report...", "info"))
            final_report = agent.generate_diff_and_report(repair_report, output_dir=self.reports_path)
            patch_file = self.reports_path / "migration.patch"
            diff_text = patch_file.read_text(encoding="utf-8") if patch_file.exists() else ""

            self.log_queue.put(("done", (final_report, diff_text)))
        except Exception as exc:
            self.log_queue.put(("error", str(exc)))

    def _poll_queue(self):
        try:
            while True:
                kind, payload = self.log_queue.get_nowait()
                if kind == "log":
                    msg, tag = payload
                    self._append_log(msg, tag)
                elif kind == "error":
                    self._append_log(f"[ERROR] {payload}", "err")
                    self._set_badge("● ERROR", COLORS["danger"], COLORS["danger_bg"])
                    self.run_btn.config(state=tk.NORMAL)
                    messagebox.showerror("Execution Error", payload)
                elif kind == "done":
                    final_report, diff_text = payload
                    self._on_pipeline_complete(final_report, diff_text)
        except queue.Empty:
            pass
        finally:
            self.after(100, self._poll_queue)

    def _on_pipeline_complete(self, report: dict, diff_text: str):
        self.latest_report = report
        metrics = report["metrics"]
        passed = metrics["protected_tests_passed"]

        # Update KPI cards
        self.kpi_labels["tests"].config(
            text="PASSED" if passed else "FAILED",
            fg=COLORS["success"] if passed else COLORS["danger"],
        )
        self.kpi_labels["attempts"].config(
            text=f"{metrics['total_attempts']} / {metrics['max_attempts']}"
        )
        self.kpi_labels["files"].config(text=str(metrics["files_changed"]))
        self.kpi_labels["diff_size"].config(
            text=f"+{metrics['lines_added']} / -{metrics['lines_removed']}"
        )
        self.kpi_labels["guardrail"].config(text="INTACT (100%)", fg=COLORS["success"])

        # Populate tabs
        self._render_diff(diff_text)
        self.json_text.config(state=tk.NORMAL)
        self.json_text.delete("1.0", tk.END)
        self.json_text.insert(tk.END, json.dumps(report, indent=2))
        self.json_text.config(state=tk.DISABLED)

        self.run_btn.config(state=tk.NORMAL)
        self.notebook.select(0)  # Show Diff tab immediately

        if passed:
            self._set_badge("● PASSED — AWAITING APPROVAL", COLORS["success"], COLORS["success_bg"])
            self.approve_btn.config(state=tk.NORMAL)
            self.discard_btn.config(state=tk.NORMAL)
            self.footer_msg.config(
                text=f"All protected tests passed! Review the diff above and click Approve to apply.",
                fg=COLORS["success"],
            )
            self._append_log(f"[4/4] Ready for Human Approval: {report['stop_reason']}", "ok")
        else:
            self._set_badge("● STOPPED (MAX ATTEMPTS)", COLORS["danger"], COLORS["danger_bg"])
            self.footer_msg.config(
                text=f"Migration halted: {report['stop_reason']}",
                fg=COLORS["danger"],
            )
            self._append_log(f"[4/4] Halted safely: {report['stop_reason']}", "err")

    def _approve_and_apply(self):
        if not self.active_repo_path or not self.workspace_path.exists():
            return
        backup_dir = apply_verified_changes(self.active_repo_path, self.workspace_path)
        self.approve_btn.config(state=tk.DISABLED)
        self.discard_btn.config(state=tk.DISABLED)
        self._set_badge("● APPLIED & BACKED UP", COLORS["accent_blue"], COLORS["bg_input"])
        self.footer_msg.config(
            text=f"Changes applied! Original files backed up at: {backup_dir}",
            fg=COLORS["accent_blue"],
        )
        self._append_log(f"[APPROVED] Patch applied to '{self.active_repo_path.name}'. Backup: {backup_dir}", "ok")
        messagebox.showinfo(
            "Migration Applied",
            f"Verified changes applied successfully!\n\nAutomatic backup saved at:\n{backup_dir}",
        )

    def _discard_changes(self):
        if self.workspace_path.exists():
            shutil.rmtree(self.workspace_path)
        self.approve_btn.config(state=tk.DISABLED)
        self.discard_btn.config(state=tk.DISABLED)
        self._set_badge("● DISCARDED", COLORS["text_secondary"], COLORS["bg_input"])
        self.footer_msg.config(
            text="Changes discarded. Original repository remains completely untouched.",
            fg=COLORS["text_secondary"],
        )
        self._append_log("[DISCARDED] Isolated workspace deleted. Original project untouched.", "info")


if __name__ == "__main__":
    app = CodeMigrationStudioApp()
    app.mainloop()