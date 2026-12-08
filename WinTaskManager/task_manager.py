import os
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox
from dataclasses import dataclass
from typing import Optional

import psutil

APP_NAME = "Task Manager"
BG = "#17191d"
PANEL = "#202329"
PANEL_2 = "#252a31"
HEADER = "#1c2026"
TEXT = "#f1f3f5"
MUTED = "#aab2bd"
ACCENT = "#3b83c6"
SELECT = "#263c50"
BORDER = "#343a43"

PROTECTED_NAMES = {
    "system", "system idle process", "registry", "memory compression",
    "smss.exe", "csrss.exe", "wininit.exe", "services.exe", "lsass.exe",
    "winlogon.exe", "svchost.exe", "fontdrvhost.exe", "dwm.exe",
    "spoolsv.exe", "sihost.exe", "taskhostw.exe"
}

@dataclass
class ProcessRow:
    name: str
    pid: int
    status: str
    username: str
    cpu: float
    memory: int
    image_path: str
    command_line: str
    description: str

class TaskManager:
    def __init__(self, root):
        self.root = root
        self.root.title("Task Manager")
        self.root.geometry("1450x780")
        self.root.minsize(1000, 560)
        self.root.configure(bg=BG)
        self.rows = []
        self.sort_column = "pid"
        self.sort_reverse = False
        self.selected_pid: Optional[int] = None
        self.refresh_job = None

        self._style()
        self._build_ui()
        self.refresh_processes()
        self.refresh_job = self.root.after(2000, self._scheduled_refresh)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Dark.Treeview", background=BG, fieldbackground=BG,
            foreground=TEXT, rowheight=31, borderwidth=0,
            font=("Segoe UI", 9)
        )
        style.configure(
            "Dark.Treeview.Heading", background=PANEL_2,
            foreground=TEXT, relief="flat", borderwidth=0,
            font=("Segoe UI", 9, "bold"), padding=(8, 9)
        )
        style.map(
            "Dark.Treeview",
            background=[("selected", SELECT)],
            foreground=[("selected", "white")]
        )
        style.map(
            "Dark.Treeview.Heading",
            background=[("active", "#343b45")]
        )
        style.configure(
            "Vertical.TScrollbar", background=PANEL_2,
            troughcolor=BG, bordercolor=BG, arrowcolor=MUTED
        )
        style.configure(
            "Horizontal.TScrollbar", background=PANEL_2,
            troughcolor=BG, bordercolor=BG, arrowcolor=MUTED
        )

    def _build_ui(self):
        top = tk.Frame(self.root, bg=HEADER, height=48)
        top.pack(fill="x")
        top.pack_propagate(False)

        tk.Label(
            top, text="▦", bg=HEADER, fg="#66b9f4",
            font=("Segoe UI Symbol", 17)
        ).pack(side="left", padx=(18, 10))
        tk.Label(
            top, text="Task Manager", bg=HEADER, fg=TEXT,
            font=("Segoe UI", 11)
        ).pack(side="left")

        search_wrap = tk.Frame(top, bg="#2b3038", highlightthickness=1,
                               highlightbackground="#39414c")
        search_wrap.pack(side="left", padx=35, pady=7, fill="y")
        tk.Label(search_wrap, text="⌕", bg="#2b3038", fg=MUTED,
                 font=("Segoe UI", 15)).pack(side="left", padx=(10, 4))
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(
            search_wrap, textvariable=self.search_var, width=34,
            bg="#2b3038", fg=TEXT, insertbackground=TEXT,
            relief="flat", font=("Segoe UI", 10)
        )
        self.search_entry.pack(side="left", padx=(0, 10), pady=5)
        self.search_entry.insert(0, "")
        self.search_var.trace_add("write", lambda *_: self.render_rows())

        actions = tk.Frame(top, bg=HEADER)
        actions.pack(side="right", padx=12)
        self._action_button(actions, "Run new task", self.run_new_task)
        self._action_button(actions, "End task", self.end_selected)
        self._action_button(actions, "⋯", self.show_menu, width=4)

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True)

        rail = tk.Frame(body, bg=HEADER, width=58)
        rail.pack(side="left", fill="y")
        rail.pack_propagate(False)
        for symbol, label in [
            ("▦", "Processes"), ("◫", "Performance"),
            ("◷", "App history"), ("⌂", "Startup apps"),
            ("♙", "Users"), ("☷", "Details"), ("⚙", "Services")
        ]:
            active = label == "Details"
            b = tk.Button(
                rail, text=symbol, bg=SELECT if active else HEADER,
                fg="#7cc5fa" if active else MUTED,
                activebackground=SELECT, activeforeground=TEXT,
                relief="flat", bd=0, font=("Segoe UI Symbol", 15),
                command=(lambda: None), cursor="arrow"
            )
            b.pack(fill="x", padx=5, pady=(8, 0), ipady=5)
            b.bind("<Enter>", lambda e, name=label: self.status_var.set(name))
            b.bind("<Leave>", lambda e: self.status_var.set("Ready"))

        content = tk.Frame(body, bg=BG)
        content.pack(side="left", fill="both", expand=True)
        titlebar = tk.Frame(content, bg=BG)
        titlebar.pack(fill="x", padx=18, pady=(13, 8))
        tk.Label(
            titlebar, text="Details", bg=BG, fg=TEXT,
            font=("Segoe UI", 20, "bold")
        ).pack(side="left")
        self.count_var = tk.StringVar(value="Processes: 0")
        tk.Label(
            titlebar, textvariable=self.count_var, bg=BG, fg=MUTED,
            font=("Segoe UI", 9)
        ).pack(side="right", padx=10)

        table_frame = tk.Frame(content, bg=BG)
        table_frame.pack(fill="both", expand=True, padx=(12, 12), pady=(0, 7))

        columns = (
            "name", "pid", "status", "username", "cpu",
            "memory", "image_path", "command_line", "description"
        )
        self.tree = ttk.Treeview(
            table_frame, columns=columns, show="headings",
            style="Dark.Treeview", selectmode="browse"
        )
        headings = {
            "name": ("Name", 170, "w"),
            "pid": ("PID", 65, "center"),
            "status": ("Status", 86, "center"),
            "username": ("User name", 130, "w"),
            "cpu": ("CPU", 65, "center"),
            "memory": ("Memory (private working set)", 145, "e"),
            "image_path": ("Image path name", 260, "w"),
            "command_line": ("Command line", 360, "w"),
            "description": ("Description", 190, "w"),
        }
        for col, (heading, width, anchor) in headings.items():
            self.tree.heading(col, text=heading,
                              command=lambda c=col: self.sort_by(c))
            self.tree.column(col, width=width, minwidth=55, anchor=anchor,
                             stretch=(col in ("image_path", "command_line")))
        yscroll = ttk.Scrollbar(table_frame, orient="vertical",
                                command=self.tree.yview)
        xscroll = ttk.Scrollbar(table_frame, orient="horizontal",
                                command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set,
                            xscrollcommand=xscroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.bind("<Double-1>", lambda _e: self.show_properties())
        self.tree.bind("<Button-3>", self.show_context_menu)

        bottom = tk.Frame(content, bg=HEADER, height=31)
        bottom.pack(fill="x", side="bottom")
        bottom.pack_propagate(False)
        self.status_var = tk.StringVar(value="Ready")
        tk.Label(bottom, textvariable=self.status_var, bg=HEADER, fg=MUTED,
                 font=("Segoe UI", 8), anchor="w").pack(side="left", padx=14)
        tk.Label(bottom, text="Task Manager", bg=HEADER, fg="#707985",
                 font=("Segoe UI", 8)).pack(side="right", padx=14)

    def _action_button(self, parent, text, command, width=None):
        options = dict(
            text=text, command=command, bg=HEADER, fg=TEXT,
            activebackground="#343a44", activeforeground="white",
            relief="flat", bd=0, font=("Segoe UI", 9), padx=11, pady=7,
            cursor="hand2"
        )
        if width:
            options["width"] = width
        tk.Button(parent, **options).pack(side="left", padx=2, pady=3)

    def _scheduled_refresh(self):
        self.refresh_processes()
        self.refresh_job = self.root.after(2000, self._scheduled_refresh)

    def _describe(self, name):
        low = name.lower()
        if low == "svchost.exe":
            return "Host Process for Windows Services"
        if low in ("explorer.exe", "winlogon.exe", "csrss.exe"):
            return "Windows system process"
        if low.endswith(".exe"):
            return "Application"
        return "Process"

    def collect_processes(self):
        result = []
        attrs = ["pid", "name", "status", "username", "cpu_percent",
                 "memory_info", "exe", "cmdline"]
        for proc in psutil.process_iter(attrs=attrs):
            try:
                info = proc.info
                name = info.get("name") or "(unknown)"
                memory_info = info.get("memory_info")
                memory = int(memory_info.rss) if memory_info else 0
                cmdline = info.get("cmdline") or []
                result.append(ProcessRow(
                    name=name,
                    pid=int(info.get("pid") or 0),
                    status=str(info.get("status") or "Unknown").title(),
                    username=str(info.get("username") or ""),
                    cpu=float(info.get("cpu_percent") or 0.0),
                    memory=memory,
                    image_path=str(info.get("exe") or ""),
                    command_line=subprocess.list2cmdline(cmdline) if cmdline else "",
                    description=self._describe(name)
                ))
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
            except Exception:
                continue
        return result

    def refresh_processes(self):
        previous = self.selected_pid
        self.rows = self.collect_processes()
        self.count_var.set("Processes: {:,}".format(len(self.rows)))
        self.render_rows()
        if previous is not None:
            iid = str(previous)
            if self.tree.exists(iid):
                self.tree.selection_set(iid)

    def render_rows(self):
        query = self.search_var.get().strip().casefold()
        for item in self.tree.get_children():
            self.tree.delete(item)
        rows = self.rows
        if query:
            rows = [
                row for row in rows
                if query in row.name.casefold()
                or query in str(row.pid)
                or query in row.username.casefold()
                or query in row.image_path.casefold()
                or query in row.command_line.casefold()
                or query in row.description.casefold()
            ]
        rows = sorted(rows, key=self._sort_key, reverse=self.sort_reverse)
        for row in rows:
            values = (
                row.name, row.pid, row.status, row.username,
                "{:.0f}".format(row.cpu),
                self._format_memory(row.memory),
                row.image_path, row.command_line, row.description
            )
            self.tree.insert("", "end", iid=str(row.pid), values=values)
        self.status_var.set("{} processes shown".format(len(rows)))

    def _sort_key(self, row):
        value = getattr(row, self.sort_column, "")
        if self.sort_column == "memory":
            return int(value)
        if self.sort_column == "cpu":
            return float(value)
        if self.sort_column == "pid":
            return int(value)
        return str(value).casefold()

    def sort_by(self, column):
        if self.sort_column == column:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_column = column
            self.sort_reverse = False
        self.render_rows()

    @staticmethod
    def _format_memory(value):
        if value >= 1024 * 1024 * 1024:
            return "{:.2f} GB".format(value / (1024 ** 3))
        return "{:,.0f} KB".format(value / 1024)

    def on_select(self, _event=None):
        selected = self.tree.selection()
        self.selected_pid = int(selected[0]) if selected else None

    def _selected_row(self):
        if self.selected_pid is None:
            self.on_select()
        if self.selected_pid is None:
            return None
        return next((r for r in self.rows if r.pid == self.selected_pid), None)

    def _is_protected(self, row):
        return row.pid in (0, 4) or row.name.casefold() in PROTECTED_NAMES

    def end_selected(self):
        row = self._selected_row()
        if row is None:
            messagebox.showinfo(APP_NAME, "Select a process first.", parent=self.root)
            return
        if self._is_protected(row):
            messagebox.showwarning(
                APP_NAME,
                "This is a protected Windows or core system process. "
                "Ending it is blocked to help keep Windows stable.",
                parent=self.root
            )
            return
        if not messagebox.askyesno(
            APP_NAME,
            "End this process?\n\n{}  (PID {})\n\nUnsaved data may be lost.".format(row.name, row.pid),
            icon="warning", parent=self.root
        ):
            return
        try:
            psutil.Process(row.pid).terminate()
            self.status_var.set("End task requested for {} (PID {})".format(row.name, row.pid))
            self.root.after(600, self.refresh_processes)
        except psutil.NoSuchProcess:
            self.status_var.set("The process has already ended.")
        except psutil.AccessDenied:
            messagebox.showerror(
                APP_NAME,
                "Access denied. Some processes require administrator permissions.",
                parent=self.root
            )
        except Exception as exc:
            messagebox.showerror(APP_NAME, "Could not end the process:\n{}".format(exc),
                                 parent=self.root)

    def run_new_task(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Run new task")
        dialog.configure(bg=PANEL)
        dialog.transient(self.root)
        dialog.resizable(False, False)
        dialog.geometry("510x220")
        dialog.grab_set()
        tk.Label(
            dialog,
            text="Type the name of a program, folder, document, or Internet resource, and Windows will open it.",
            bg=PANEL, fg=TEXT, wraplength=455, justify="left",
            font=("Segoe UI", 9)
        ).pack(anchor="w", padx=22, pady=(20, 14))
        entry = tk.Entry(dialog, bg="#14171b", fg=TEXT, insertbackground=TEXT,
                         relief="flat", font=("Segoe UI", 10))
        entry.pack(fill="x", padx=22, ipady=7)
        entry.focus_set()
        error_var = tk.StringVar()
        tk.Label(dialog, textvariable=error_var, bg=PANEL, fg="#ff8e8e",
                 font=("Segoe UI", 8)).pack(anchor="w", padx=22, pady=(6, 0))
        buttons = tk.Frame(dialog, bg=PANEL)
        buttons.pack(side="bottom", fill="x", padx=22, pady=16)

        def launch():
            command = entry.get().strip()
            if not command:
                error_var.set("Enter a program or command.")
                return
            try:
                subprocess.Popen(command, shell=True, cwd=os.path.expanduser("~"))
                dialog.destroy()
            except Exception as exc:
                error_var.set(str(exc))

        tk.Button(buttons, text="Cancel", command=dialog.destroy, bg="#303640", fg=TEXT,
                  activebackground="#3b4653", relief="flat", padx=18, pady=7).pack(side="right", padx=(8, 0))
        tk.Button(buttons, text="OK", command=launch, bg="#24577a", fg="white",
                  activebackground="#2f6d96", relief="flat", padx=22, pady=7).pack(side="right")
        entry.bind("<Return>", lambda _e: launch())

    def show_properties(self):
        row = self._selected_row()
        if not row:
            return
        detail = (
            "Name: {}\nPID: {}\nStatus: {}\nUser: {}\nCPU: {:.1f}%\n"
            "Memory: {}\nImage path: {}\nCommand line: {}"
        ).format(row.name, row.pid, row.status, row.username, row.cpu,
                 self._format_memory(row.memory), row.image_path, row.command_line)
        messagebox.showinfo("Process details", detail, parent=self.root)

    def show_context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.on_select()
        menu = tk.Menu(self.root, tearoff=False, bg=PANEL, fg=TEXT,
                       activebackground=SELECT, activeforeground=TEXT)
        menu.add_command(label="End task", command=self.end_selected)
        menu.add_command(label="Properties", command=self.show_properties)
        menu.add_command(label="Refresh now", command=self.refresh_processes)
        menu.tk_popup(event.x_root, event.y_root)

    def show_menu(self):
        menu = tk.Menu(self.root, tearoff=False, bg=PANEL, fg=TEXT,
                       activebackground=SELECT, activeforeground=TEXT)
        menu.add_command(label="Refresh now", command=self.refresh_processes)
        menu.add_command(label="Properties", command=self.show_properties)
        menu.add_separator()
        menu.add_command(label="About", command=lambda: messagebox.showinfo(
            APP_NAME,
            "Windows-style Task Manager\nDetails view\n\nProcess information is provided by psutil.",
            parent=self.root
        ))
        menu.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())

    def close(self):
        if self.refresh_job:
            try:
                self.root.after_cancel(self.refresh_job)
            except tk.TclError:
                pass
        self.root.destroy()

def main():
    root = tk.Tk()
    TaskManager(root)
    root.mainloop()

if __name__ == "__main__":
    main()
