"""Sanju Companion: explicit-permission local Windows desktop assistant."""
from __future__ import annotations

import os
import queue
import subprocess
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from companion_core import (
    WORKFLOWS,
    approved_executable_path,
    build_workflow_command,
    ensure_within_approved_folder,
    launch_approved_application,
    list_approved_entries,
)
from secure_store import load_config, log_event, read_recent_events, save_config


class SanjuCompanion:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Sanju Companion")
        self.root.geometry("980x720")
        self.root.minsize(820, 620)
        self.root.configure(bg="#0b1020")

        self.config = load_config()
        self.paused = True
        self.active_process: subprocess.Popen[str] | None = None
        self.stop_requested = threading.Event()
        self.events: queue.Queue[tuple[str, str]] = queue.Queue()
        self.busy = False

        self._style()
        self._build()
        self._refresh_activity()
        self.root.after(200, self._poll_events)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        log_event("companion_started", "paused_by_default")

    def _style(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#0b1020")
        style.configure("Panel.TFrame", background="#131c31")
        style.configure("TLabel", background="#0b1020", foreground="#e7edf8", font=("Segoe UI", 10))
        style.configure("Panel.TLabel", background="#131c31", foreground="#e7edf8", font=("Segoe UI", 10))
        style.configure("Heading.TLabel", background="#0b1020", foreground="#ffffff", font=("Segoe UI Semibold", 22))
        style.configure("Sub.TLabel", background="#0b1020", foreground="#9aa9c4", font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI Semibold", 10), padding=(12, 8))
        style.configure("Accent.TButton", background="#6d78f7", foreground="#ffffff")
        style.map("Accent.TButton", background=[("active", "#7d87ff")])
        style.configure("Danger.TButton", background="#a9324b", foreground="#ffffff")
        style.map("Danger.TButton", background=[("active", "#c23d58")])
        style.configure("TNotebook", background="#0b1020", borderwidth=0)
        style.configure("TNotebook.Tab", background="#18243b", foreground="#cbd5e7", padding=(15, 9))
        style.map("TNotebook.Tab", background=[("selected", "#293757")], foreground=[("selected", "#ffffff")])
        style.configure("Treeview", background="#101a2d", fieldbackground="#101a2d", foreground="#e7edf8", rowheight=27)
        style.configure("Treeview.Heading", background="#202d48", foreground="#ffffff", font=("Segoe UI Semibold", 9))

    def _build(self) -> None:
        outer = ttk.Frame(self.root, padding=20)
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x")
        title = ttk.Frame(header)
        title.pack(side="left", fill="x", expand=True)
        ttk.Label(title, text="SANJU COMPANION", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(title, text="Your PC. Your permissions. Your control.", style="Sub.TLabel").pack(anchor="w", pady=(3, 0))

        controls = ttk.Frame(header)
        controls.pack(side="right", anchor="ne")
        self.status_label = ttk.Label(controls, text="● PAUSED", foreground="#ffbd69")
        self.status_label.pack(anchor="e", pady=(0, 8))
        self.resume_button = ttk.Button(controls, text="Resume local actions", style="Accent.TButton", command=self.resume)
        self.resume_button.pack(fill="x")
        self.pause_button = ttk.Button(controls, text="EMERGENCY PAUSE", style="Danger.TButton", command=self.emergency_pause)
        self.pause_button.pack(fill="x", pady=(7, 0))

        pair = ttk.Frame(outer, style="Panel.TFrame", padding=14)
        pair.pack(fill="x", pady=(18, 14))
        ttk.Label(pair, text="DEVICE CONNECTION", style="Panel.TLabel", font=("Segoe UI Semibold", 10)).pack(anchor="w")
        ttk.Label(
            pair,
            text="Cloud pairing: NOT CONNECTED",
            style="Panel.TLabel",
            foreground="#ffbd69",
            font=("Segoe UI Semibold", 11),
        ).pack(anchor="w", pady=(6, 2))
        ttk.Label(
            pair,
            text=(
                "The hosted Sanju API does not currently expose a verified device-pairing relay. "
                "This build performs approved actions locally only. Remote PC commands stay disabled."
            ),
            style="Panel.TLabel",
            wraplength=900,
        ).pack(anchor="w")

        self.notebook = ttk.Notebook(outer)
        self.notebook.pack(fill="both", expand=True)

        self.folders_tab = ttk.Frame(self.notebook, padding=14)
        self.apps_tab = ttk.Frame(self.notebook, padding=14)
        self.workflows_tab = ttk.Frame(self.notebook, padding=14)
        self.activity_tab = ttk.Frame(self.notebook, padding=14)
        self.notebook.add(self.folders_tab, text="Approved folders")
        self.notebook.add(self.apps_tab, text="Applications")
        self.notebook.add(self.workflows_tab, text="Developer workflows")
        self.notebook.add(self.activity_tab, text="Activity log")

        self._build_folders()
        self._build_apps()
        self._build_workflows()
        self._build_activity()

    def _build_folders(self) -> None:
        ttk.Label(self.folders_tab, text="Folders you explicitly approve", font=("Segoe UI Semibold", 13)).pack(anchor="w")
        ttk.Label(
            self.folders_tab,
            text="Sanju Companion can list items directly inside these folders. It cannot browse other drives or follow links outside the approved locations.",
            wraplength=850,
        ).pack(anchor="w", pady=(5, 12))
        row = ttk.Frame(self.folders_tab)
        row.pack(fill="x", pady=(0, 8))
        ttk.Button(row, text="Add approved folder", style="Accent.TButton", command=self.add_folder).pack(side="left")
        ttk.Button(row, text="Remove selected", command=self.remove_folder).pack(side="left", padx=8)
        ttk.Button(row, text="Refresh contents", command=self.refresh_folder_contents).pack(side="left")
        self.folder_tree = ttk.Treeview(self.folders_tab, columns=("path",), show="headings", height=7, selectmode="browse")
        self.folder_tree.heading("path", text="Approved folder")
        self.folder_tree.column("path", width=800)
        self.folder_tree.pack(fill="x", expand=False)
        self.folder_tree.bind("<<TreeviewSelect>>", lambda _event: self.refresh_folder_contents())

        ttk.Label(self.folders_tab, text="Direct children of selected folder (names only)", font=("Segoe UI Semibold", 10)).pack(anchor="w", pady=(16, 6))
        self.folder_contents = tk.Listbox(
            self.folders_tab, height=8, bg="#101a2d", fg="#e7edf8",
            selectbackground="#4657a6", relief="flat", font=("Consolas", 9),
        )
        self.folder_contents.pack(fill="both", expand=True)
        self._reload_folder_tree()

    def _build_apps(self) -> None:
        ttk.Label(self.apps_tab, text="Allowlisted Windows applications", font=("Segoe UI Semibold", 13)).pack(anchor="w")
        ttk.Label(
            self.apps_tab,
            text="Add an .exe by selecting it yourself. Launching uses the exact approved executable path, with no shell and no extra command-line arguments.",
            wraplength=850,
        ).pack(anchor="w", pady=(5, 12))
        row = ttk.Frame(self.apps_tab)
        row.pack(fill="x", pady=(0, 8))
        ttk.Button(row, text="Add application", style="Accent.TButton", command=self.add_app).pack(side="left")
        ttk.Button(row, text="Remove selected", command=self.remove_app).pack(side="left", padx=8)
        ttk.Button(row, text="Launch selected", command=self.launch_app).pack(side="left")
        self.app_tree = ttk.Treeview(self.apps_tab, columns=("path",), show="headings", height=14, selectmode="browse")
        self.app_tree.heading("path", text="Approved executable")
        self.app_tree.column("path", width=800)
        self.app_tree.pack(fill="both", expand=True)
        self._reload_app_tree()

    def _build_workflows(self) -> None:
        ttk.Label(self.workflows_tab, text="Fixed developer workflows", font=("Segoe UI Semibold", 13)).pack(anchor="w")
        ttk.Label(
            self.workflows_tab,
            text="Choose a project folder inside an approved folder, then run one fixed action. No free-form command box, shell, PowerShell, or arbitrary arguments are provided.",
            wraplength=850,
        ).pack(anchor="w", pady=(5, 12))
        self.workflow_choice = tk.StringVar(value="git_status")
        for key, spec in WORKFLOWS.items():
            ttk.Radiobutton(
                self.workflows_tab, text=spec["label"], value=key, variable=self.workflow_choice
            ).pack(anchor="w", pady=3)
        buttons = ttk.Frame(self.workflows_tab)
        buttons.pack(anchor="w", pady=(14, 10))
        ttk.Button(buttons, text="Choose project & run", style="Accent.TButton", command=self.run_workflow).pack(side="left")
        ttk.Button(buttons, text="Clear output", command=self.clear_output).pack(side="left", padx=8)
        self.output = tk.Text(
            self.workflows_tab, height=12, bg="#101a2d", fg="#dce7fb",
            insertbackground="#ffffff", relief="flat", wrap="word", font=("Consolas", 9),
        )
        self.output.pack(fill="both", expand=True)
        self.output.insert("end", "Workflow output stays on this PC. Long-running work is limited to 180 seconds.\n")
        self.output.configure(state="disabled")

    def _build_activity(self) -> None:
        ttk.Label(self.activity_tab, text="Local audit history", font=("Segoe UI Semibold", 13)).pack(anchor="w")
        ttk.Label(
            self.activity_tab,
            text="Records contain timestamps, action labels and outcomes only. File contents, chat prompts, and API keys are not written to this log.",
            wraplength=850,
        ).pack(anchor="w", pady=(5, 12))
        row = ttk.Frame(self.activity_tab)
        row.pack(fill="x", pady=(0, 8))
        ttk.Button(row, text="Refresh log", command=self._refresh_activity).pack(side="left")
        ttk.Button(row, text="Clear visible list", command=self._clear_activity_view).pack(side="left", padx=8)
        self.activity_tree = ttk.Treeview(self.activity_tab, columns=("time", "action", "status"), show="headings", height=18)
        self.activity_tree.heading("time", text="Time (UTC)")
        self.activity_tree.heading("action", text="Action")
        self.activity_tree.heading("status", text="Outcome")
        self.activity_tree.column("time", width=220)
        self.activity_tree.column("action", width=360)
        self.activity_tree.column("status", width=180)
        self.activity_tree.pack(fill="both", expand=True)

    def _save(self) -> None:
        save_config(self.config)

    def _reload_folder_tree(self) -> None:
        for item in self.folder_tree.get_children():
            self.folder_tree.delete(item)
        for path in self.config["approved_folders"]:
            self.folder_tree.insert("", "end", iid=path, values=(path,))

    def _reload_app_tree(self) -> None:
        for item in self.app_tree.get_children():
            self.app_tree.delete(item)
        for path in self.config["approved_apps"]:
            self.app_tree.insert("", "end", iid=path, values=(path,))

    def add_folder(self) -> None:
        selected = filedialog.askdirectory(title="Choose one folder to approve")
        if not selected:
            return
        try:
            path = ensure_within_approved_folder(selected, [selected], must_be_file=False)
        except ValueError as exc:
            messagebox.showerror("Folder not approved", str(exc))
            return
        value = str(path)
        if value not in self.config["approved_folders"]:
            self.config["approved_folders"].append(value)
            self._save()
            log_event("folder_permission_added", "approved")
            self._reload_folder_tree()
            self._refresh_activity()

    def remove_folder(self) -> None:
        selected = self.folder_tree.selection()
        if not selected:
            return
        path = selected[0]
        if not messagebox.askyesno("Remove permission", "Remove this folder from the approved list?"):
            return
        self.config["approved_folders"] = [p for p in self.config["approved_folders"] if p != path]
        self._save()
        log_event("folder_permission_removed", "revoked")
        self._reload_folder_tree()
        self.folder_contents.delete(0, "end")
        self._refresh_activity()

    def refresh_folder_contents(self) -> None:
        self.folder_contents.delete(0, "end")
        if self.paused:
            self.folder_contents.insert("end", "Paused. Resume local actions to list folder contents.")
            return
        selected = self.folder_tree.selection()
        if not selected:
            return
        try:
            rows = list_approved_entries(selected[0], self.config["approved_folders"], limit=200)
            for row in rows:
                suffix = "\\" if row["kind"] == "folder" else ""
                self.folder_contents.insert("end", f'{row["kind"]:6} {row["name"]}{suffix}')
            log_event("approved_folder_listed", "success")
        except (OSError, ValueError) as exc:
            self.folder_contents.insert("end", f"Access error: {exc}")
            log_event("approved_folder_listed", "denied")
        self._refresh_activity()

    def add_app(self) -> None:
        selected = filedialog.askopenfilename(
            title="Choose a Windows executable",
            filetypes=[("Windows applications", "*.exe")],
        )
        if not selected:
            return
        try:
            path = approved_executable_path(selected, [selected])
        except (OSError, ValueError) as exc:
            messagebox.showerror("Application not allowed", str(exc))
            return
        value = str(path)
        if value not in self.config["approved_apps"]:
            self.config["approved_apps"].append(value)
            self._save()
            log_event("application_permission_added", "approved")
            self._reload_app_tree()
            self._refresh_activity()

    def remove_app(self) -> None:
        selected = self.app_tree.selection()
        if not selected:
            return
        path = selected[0]
        if not messagebox.askyesno("Remove permission", "Remove this application from the approved list?"):
            return
        self.config["approved_apps"] = [p for p in self.config["approved_apps"] if p != path]
        self._save()
        log_event("application_permission_removed", "revoked")
        self._reload_app_tree()
        self._refresh_activity()

    def launch_app(self) -> None:
        if self.paused:
            messagebox.showwarning("Actions paused", "Resume local actions before launching an application.")
            return
        selected = self.app_tree.selection()
        if not selected:
            messagebox.showinfo("Select an app", "Select an approved application first.")
            return
        try:
            path, cwd = launch_approved_application(selected[0], self.config["approved_apps"])
            subprocess.Popen([path], cwd=cwd, shell=False, close_fds=True)
            log_event("approved_application_launched", "success")
            self._refresh_activity()
        except (OSError, ValueError) as exc:
            log_event("approved_application_launched", "failed")
            messagebox.showerror("Launch failed", str(exc))

    def run_workflow(self) -> None:
        if self.paused:
            messagebox.showwarning("Actions paused", "Resume local actions before running a workflow.")
            return
        if self.busy:
            messagebox.showwarning("Workflow running", "Wait for the current workflow to finish or use Emergency Pause.")
            return
        selected = filedialog.askdirectory(title="Choose a project folder inside an approved folder")
        if not selected:
            return
        workflow_id = self.workflow_choice.get()
        try:
            command, runs_code, cwd = build_workflow_command(
                workflow_id, selected, self.config["approved_folders"]
            )
        except (OSError, ValueError) as exc:
            messagebox.showerror("Workflow blocked", str(exc))
            log_event("developer_workflow", "blocked")
            self._refresh_activity()
            return

        label = WORKFLOWS[workflow_id]["label"]
        warning = (
            f"{label}\n\nThis workflow executes project-controlled code. "
            "Run it only in a project you trust."
            if runs_code else f"{label}\n\nRun this fixed workflow in the selected approved folder?"
        )
        if not messagebox.askyesno("Confirm developer workflow", warning):
            log_event("developer_workflow", "cancelled_by_user")
            self._refresh_activity()
            return

        self.busy = True
        self.stop_requested.clear()
        self._set_output(f"Running: {label}\nWorking directory: {cwd}\n\n")
        log_event("developer_workflow_started", "user_approved")
        threading.Thread(
            target=self._workflow_worker,
            args=(command, cwd, label),
            daemon=True,
        ).start()
        self._refresh_activity()

    def _workflow_worker(self, command: list[str], cwd: str, label: str) -> None:
        process: subprocess.Popen[str] | None = None
        try:
            if self.stop_requested.is_set():
                self.events.put((f"{label}\n\nCancelled before process start.", "cancelled_by_pause"))
                return
            flags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) if os.name == "nt" else 0
            process = subprocess.Popen(
                command,
                cwd=cwd,
                shell=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=flags,
            )
            self.active_process = process
            if self.stop_requested.is_set() and process.poll() is None:
                process.terminate()
            output, _ = process.communicate(timeout=180)
            status = "terminated_by_emergency_pause" if self.stop_requested.is_set() else f"exit_code={process.returncode}"
            self.events.put((f"{label}\n\n{output[-16000:]}", status))
        except subprocess.TimeoutExpired:
            if process and process.poll() is None:
                process.terminate()
                try:
                    process.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.communicate(timeout=5)
            self.events.put((f"{label}\n\nTimed out after 180 seconds; the top-level process was terminated.", "timeout"))
        except Exception as exc:
            self.events.put((f"{label}\n\nWorkflow failed: {type(exc).__name__}: {exc}", "failed"))
        finally:
            self.active_process = None

    def _poll_events(self) -> None:
        try:
            while True:
                output, status = self.events.get_nowait()
                self.busy = False
                self._append_output(output + f"\n\nResult: {status}\n")
                log_event("developer_workflow_finished", status)
                self._refresh_activity()
        except queue.Empty:
            pass
        self.root.after(200, self._poll_events)

    def _set_output(self, text: str) -> None:
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("end", text)
        self.output.configure(state="disabled")

    def _append_output(self, text: str) -> None:
        self.output.configure(state="normal")
        self.output.insert("end", text)
        self.output.see("end")
        self.output.configure(state="disabled")

    def clear_output(self) -> None:
        self._set_output("Workflow output stays on this PC.\n")

    def _refresh_activity(self) -> None:
        if not hasattr(self, "activity_tree"):
            return
        for item in self.activity_tree.get_children():
            self.activity_tree.delete(item)
        for row in read_recent_events(100):
            self.activity_tree.insert("", "end", values=(row["time"], row["action"], row["status"]))

    def _clear_activity_view(self) -> None:
        for item in self.activity_tree.get_children():
            self.activity_tree.delete(item)

    def resume(self) -> None:
        if self.busy:
            messagebox.showwarning("Workflow running", "Wait for the current workflow to finish before resuming.")
            return
        if not messagebox.askyesno(
            "Resume local actions",
            "Allow actions explicitly selected in this app? Cloud pairing remains disabled.",
        ):
            return
        self.paused = False
        self.status_label.configure(text="● ACTIVE — LOCAL ONLY", foreground="#85e2b1")
        log_event("local_actions_resumed", "enabled_by_user")
        self._refresh_activity()

    def emergency_pause(self) -> None:
        self.paused = True
        self.stop_requested.set()
        process = self.active_process
        if process is not None and process.poll() is None:
            try:
                process.terminate()
            except OSError:
                pass
        if hasattr(self, "status_label"):
            self.status_label.configure(text="● PAUSED", foreground="#ffbd69")
        log_event("emergency_pause", "paused_by_user")
        self._refresh_activity()

    def _on_close(self) -> None:
        self.emergency_pause()
        self.root.destroy()


def main() -> None:
    if os.name != "nt":
        raise SystemExit("Sanju Companion is a Windows-only app. Run it on Windows 10/11.")
    root = tk.Tk()
    try:
        SanjuCompanion(root)
    except Exception as exc:
        messagebox.showerror(
            "Sanju Companion could not start",
            f"Secure settings could not be loaded.\n{type(exc).__name__}: {exc}\n\n"
            "No fallback plaintext settings file was created.",
        )
        root.destroy()
        raise
    root.mainloop()


if __name__ == "__main__":
    main()
