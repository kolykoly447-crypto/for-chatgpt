from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import webbrowser
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import ttk, messagebox, filedialog


APP_VERSION = "1.0.0"
OPENAI_HOME_URL = "https://chatgpt.com/"
OPENAI_CODEX_URL = "https://chatgpt.com/codex"
CLAUDE_URL = "https://claude.ai/"
APP_PATTERN = re.compile(r"chatgpt|codex|claude", re.IGNORECASE)


@dataclass
class AppEntry:
    name: str
    category: str
    source: str
    target: str
    kind: str


@dataclass
class BrowserProfile:
    label: str
    browser: str
    executable: str
    user_data: str
    profile_dir: str


def powershell_json(script: str) -> list[dict]:
    """Run a read-only PowerShell discovery query and parse its JSON output."""
    try:
        completed = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                script,
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        output = completed.stdout.strip()
        if completed.returncode != 0 or not output:
            return []
        parsed = json.loads(output)
        if isinstance(parsed, dict):
            return [parsed]
        if isinstance(parsed, list):
            return [item for item in parsed if isinstance(item, dict)]
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        pass
    return []


def discover_start_apps() -> list[AppEntry]:
    script = r"""
    $ErrorActionPreference = 'SilentlyContinue'
    $items = @(
      Get-StartApps |
      Where-Object { $_.Name -match '(?i)ChatGPT|Codex|Claude' } |
      ForEach-Object {
        [PSCustomObject]@{ Name = $_.Name; AppID = $_.AppID }
      }
    )
    ConvertTo-Json -InputObject @($items) -Compress
    """
    entries: list[AppEntry] = []
    for item in powershell_json(script):
        name = str(item.get("Name") or "").strip()
        app_id = str(item.get("AppID") or "").strip()
        if name and app_id:
            entries.append(
                AppEntry(name, "Windows app", "Start Menu registration", app_id, "appid")
            )
    return entries


def discover_shortcuts() -> list[AppEntry]:
    script = r"""
    $ErrorActionPreference = 'SilentlyContinue'
    $roots = @(
      "$env:APPDATA\Microsoft\Windows\Start Menu\Programs",
      "$env:ProgramData\Microsoft\Windows\Start Menu\Programs"
    )
    $shell = New-Object -ComObject WScript.Shell
    $items = @()
    foreach ($root in $roots) {
      if (Test-Path -LiteralPath $root) {
        Get-ChildItem -LiteralPath $root -Filter '*.lnk' -Recurse |
          ForEach-Object {
            if ($_.BaseName -match '(?i)ChatGPT|Codex|Claude') {
              $shortcut = $shell.CreateShortcut($_.FullName)
              $items += [PSCustomObject]@{
                Name = $_.BaseName
                Shortcut = $_.FullName
                Target = $shortcut.TargetPath
              }
            }
          }
      }
    }
    ConvertTo-Json -InputObject @($items) -Compress
    """
    entries: list[AppEntry] = []
    for item in powershell_json(script):
        name = str(item.get("Name") or "").strip()
        shortcut = str(item.get("Shortcut") or "").strip()
        if name and shortcut and Path(shortcut).is_file():
            entries.append(
                AppEntry(name, "Desktop app", "Start Menu shortcut", shortcut, "shortcut")
            )
    return entries


def discover_cli_tools() -> list[AppEntry]:
    entries: list[AppEntry] = []
    for command, label in (
        ("codex", "Codex CLI"),
        ("claude", "Claude Code CLI"),
    ):
        executable = shutil.which(command)
        if executable:
            entries.append(
                AppEntry(label, "Command-line tool", "Windows PATH", executable, "cli")
            )
    return entries


def discover_apps() -> list[AppEntry]:
    """Find matching Windows apps, shortcuts, and CLI commands."""
    found: list[AppEntry] = []
    seen: set[tuple[str, str]] = set()

    for item in discover_start_apps() + discover_shortcuts() + discover_cli_tools():
        key = (item.kind, os.path.normcase(item.target))
        if key not in seen:
            seen.add(key)
            found.append(item)

    found.sort(key=lambda item: (item.category.casefold(), item.name.casefold()))
    return found


def find_browser_executable(browser: str) -> str | None:
    local = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
    program_files = [
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")),
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")),
    ]

    if browser == "Microsoft Edge":
        candidates = [
            program_files[0] / "Microsoft/Edge/Application/msedge.exe",
            program_files[1] / "Microsoft/Edge/Application/msedge.exe",
            local / "Microsoft/Edge/Application/msedge.exe",
        ]
        path_name = "msedge"
    else:
        candidates = [
            program_files[0] / "Google/Chrome/Application/chrome.exe",
            program_files[1] / "Google/Chrome/Application/chrome.exe",
            local / "Google/Chrome/Application/chrome.exe",
        ]
        path_name = "chrome"

    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)

    return shutil.which(path_name)


def discover_browser_profiles() -> list[BrowserProfile]:
    profiles: list[BrowserProfile] = []
    local = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))

    roots = [
        ("Microsoft Edge", local / "Microsoft/Edge/User Data"),
        ("Google Chrome", local / "Google/Chrome/User Data"),
    ]

    for browser, user_data in roots:
        executable = find_browser_executable(browser)
        state_file = user_data / "Local State"
        if not executable or not state_file.is_file():
            continue

        try:
            state = json.loads(state_file.read_text(encoding="utf-8"))
            info_cache = state.get("profile", {}).get("info_cache", {})
            for profile_dir, metadata in info_cache.items():
                profile_path = user_data / profile_dir
                if not profile_path.is_dir():
                    continue
                profile_name = str(metadata.get("name") or profile_dir)
                label = f"{browser} — {profile_name} ({profile_dir})"
                profiles.append(
                    BrowserProfile(
                        label=label,
                        browser=browser,
                        executable=executable,
                        user_data=str(user_data),
                        profile_dir=profile_dir,
                    )
                )
        except (OSError, json.JSONDecodeError, AttributeError):
            continue

    profiles.sort(key=lambda profile: profile.label.casefold())
    return profiles


class AccountManager:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("AI Workspace Manager")
        self.root.geometry("1020x680")
        self.root.minsize(850, 570)

        self.apps: list[AppEntry] = []
        self.profiles: list[BrowserProfile] = []
        self.profile_by_label: dict[str, BrowserProfile] = {}

        self.project_folder = tk.StringVar(value=str(Path.home()))
        self.profile_choice = tk.StringVar(value="Default browser")
        self.status = tk.StringVar(value="Ready")

        self.configure_style()
        self.build_ui()
        self.refresh()

    def configure_style(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        self.root.configure(bg="#111827")
        style.configure("TFrame", background="#111827")
        style.configure("Panel.TFrame", background="#1f2937")
        style.configure("TLabel", background="#111827", foreground="#e5e7eb")
        style.configure("Panel.TLabel", background="#1f2937", foreground="#e5e7eb")
        style.configure("Title.TLabel", font=("Segoe UI", 22, "bold"), foreground="#ffffff")
        style.configure("Sub.TLabel", foreground="#9ca3af")
        style.configure("TButton", padding=(12, 8))
        style.configure("Treeview", rowheight=27, background="#1f2937",
                        fieldbackground="#1f2937", foreground="#f9fafb")
        style.configure("Treeview.Heading", background="#374151",
                        foreground="#ffffff", font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", "#2563eb")])

    def build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="AI Workspace Manager", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            outer,
            text="Find and launch ChatGPT, Codex, Claude Code, and your existing browser profiles.",
            style="Sub.TLabel",
        ).pack(anchor="w", pady=(3, 14))

        profile_panel = ttk.Frame(outer, style="Panel.TFrame", padding=12)
        profile_panel.pack(fill="x")

        ttk.Label(profile_panel, text="Browser profile with your ChatGPT session:", style="Panel.TLabel").grid(
            row=0, column=0, sticky="w", padx=(0, 10)
        )
        self.profile_box = ttk.Combobox(
            profile_panel,
            textvariable=self.profile_choice,
            state="readonly",
            width=68,
        )
        self.profile_box.grid(row=0, column=1, sticky="ew")
        profile_panel.columnconfigure(1, weight=1)

        ttk.Label(profile_panel, text="Project folder for CLI tools:", style="Panel.TLabel").grid(
            row=1, column=0, sticky="w", padx=(0, 10), pady=(10, 0)
        )
        ttk.Entry(profile_panel, textvariable=self.project_folder, width=70).grid(
            row=1, column=1, sticky="ew", pady=(10, 0)
        )
        ttk.Button(profile_panel, text="Browse", command=self.choose_folder).grid(
            row=1, column=2, padx=(8, 0), pady=(10, 0)
        )

        app_panel = ttk.Frame(outer, style="Panel.TFrame", padding=10)
        app_panel.pack(fill="both", expand=True, pady=14)
        ttk.Label(app_panel, text="Detected applications", style="Panel.TLabel").pack(anchor="w", pady=(0, 8))

        columns = ("name", "category", "source", "target")
        self.tree = ttk.Treeview(app_panel, columns=columns, show="headings", selectmode="browse")
        for column, heading, width in (
            ("name", "Application", 190),
            ("category", "Type", 145),
            ("source", "Found through", 175),
            ("target", "Launch target", 390),
        ):
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, minwidth=80, anchor="w")
        scroll = ttk.Scrollbar(app_panel, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        actions = ttk.Frame(outer)
        actions.pack(fill="x")
        ttk.Button(actions, text="Refresh scan", command=self.refresh).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Open ChatGPT in selected profile", command=self.open_chatgpt_login).pack(side="left", padx=6)
        ttk.Button(actions, text="Launch selected", command=self.launch_selected).pack(side="left", padx=6)
        ttk.Button(actions, text="Launch Codex", command=self.launch_codex).pack(side="left", padx=6)
        ttk.Button(actions, text="Launch Claude Code", command=self.launch_claude).pack(side="left", padx=6)

        note = (
            "Choose the Chrome/Edge profile where you are already signed in. The app opens "
            "ChatGPT in that profile so the browser uses its existing session. It does not "
            "read account emails, passwords, cookies, or tokens, and cannot verify which "
            "account is signed in until you view the ChatGPT page yourself."
        )
        ttk.Label(outer, text=note, style="Sub.TLabel", wraplength=950).pack(anchor="w", pady=(12, 8))
        ttk.Label(outer, textvariable=self.status, relief="sunken", anchor="w").pack(fill="x")

    def choose_folder(self) -> None:
        folder = filedialog.askdirectory(title="Choose a project folder")
        if folder:
            self.project_folder.set(folder)

    def refresh(self) -> None:
        self.status.set("Scanning Windows applications and browser profiles…")
        self.root.update_idletasks()

        self.apps = discover_apps()
        self.profiles = discover_browser_profiles()
        self.profile_by_label = {profile.label: profile for profile in self.profiles}

        self.tree.delete(*self.tree.get_children())
        for index, app in enumerate(self.apps):
            self.tree.insert(
                "", "end", iid=str(index),
                values=(app.name, app.category, app.source, app.target)
            )

        profile_labels = ["Default browser"] + [p.label for p in self.profiles]
        self.profile_box["values"] = profile_labels
        if self.profile_choice.get() not in profile_labels:
            self.profile_choice.set("Default browser")

        self.status.set(
            f"Scan complete — {len(self.apps)} app entries and {len(self.profiles)} browser profiles found."
        )

    def open_url_in_selected_profile(self, url: str) -> None:
        selection = self.profile_choice.get()
        profile = self.profile_by_label.get(selection)

        try:
            if profile:
                args = [
                    profile.executable,
                    f"--user-data-dir={profile.user_data}",
                    f"--profile-directory={profile.profile_dir}",
                    url,
                ]
                subprocess.Popen(args, close_fds=True)
            else:
                webbrowser.open(url, new=2)
            self.status.set("Opened the official website in the selected browser profile.")
        except OSError as exc:
            messagebox.showerror("Browser launch failed", str(exc))

    def open_chatgpt_login(self) -> None:
        self.open_url_in_selected_profile(OPENAI_HOME_URL)

    def selected_app(self) -> AppEntry | None:
        selected = self.tree.selection()
        if not selected:
            return None
        index = int(selected[0])
        if 0 <= index < len(self.apps):
            return self.apps[index]
        return None

    def launch_entry(self, app: AppEntry) -> None:
        folder = Path(self.project_folder.get()).expanduser()
        if not folder.is_dir():
            messagebox.showerror("Invalid project folder", "Choose an existing folder first.")
            return

        try:
            if app.kind == "appid":
                subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + app.target])
            elif app.kind == "shortcut":
                os.startfile(app.target)  # Windows .lnk shortcut
            elif app.kind == "cli":
                command = "claude" if "claude" in app.name.casefold() else "codex"
                subprocess.Popen(
                    ["cmd.exe", "/k", command],
                    cwd=str(folder),
                    env=os.environ.copy(),
                    creationflags=subprocess.CREATE_NEW_CONSOLE,
                )
            else:
                messagebox.showwarning("Unsupported entry", "This application entry cannot be launched automatically.")
                return

            self.status.set(f"Launch requested: {app.name}")
        except (OSError, ValueError) as exc:
            messagebox.showerror("Launch failed", str(exc))

    def launch_selected(self) -> None:
        app = self.selected_app()
        if app is None:
            messagebox.showinfo("Select an app", "Choose an application from the detected-apps list.")
            return
        self.launch_entry(app)

    def launch_by_name(self, pattern: str, fallback_url: str | None = None) -> None:
        matches = [app for app in self.apps if re.search(pattern, app.name, re.IGNORECASE)]
        if matches:
            # Prefer a registered desktop application or shortcut over a CLI entry.
            matches.sort(key=lambda item: {"appid": 0, "shortcut": 1, "cli": 2}.get(item.kind, 3))
            self.launch_entry(matches[0])
        elif fallback_url:
            self.open_url_in_selected_profile(fallback_url)
        else:
            messagebox.showinfo("Not detected", "The requested application was not found. Click Refresh scan after installing it.")

    def launch_codex(self) -> None:
        self.launch_by_name(r"codex", OPENAI_CODEX_URL)

    def launch_claude(self) -> None:
        self.launch_by_name(r"claude", CLAUDE_URL)


def main() -> None:
    if os.name != "nt":
        raise SystemExit("AI Workspace Manager is designed for Windows 10/11.")
    root = tk.Tk()
    AccountManager(root)
    root.mainloop()


if __name__ == "__main__":
    main()
