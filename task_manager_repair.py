from pathlib import Path

source_path = Path("task-manager-source/WinTaskManager/task_manager.py")
source = source_path.read_text(encoding="utf-8")

start_marker = "    def _run_new_task(self):"
end_marker = "    def _show_more_menu(self):"
start = source.find(start_marker)
end = source.find(end_marker, start + len(start_marker))
if start < 0 or end < 0:
    raise SystemExit("Could not locate the Run new task method boundaries.")

replacement = '''    def _run_new_task(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Run new task")
        dialog.configure(bg=PANEL)
        dialog.transient(self.root)
        dialog.resizable(False, False)
        dialog.grab_set()
        dialog.geometry("500x205")
        tk.Label(dialog, text="Type the name of a program, folder, document, or Internet resource, and Windows will open it.",
                 bg=PANEL, fg=TEXT, wraplength=450, justify="left",
                 font=("Segoe UI", 9)).pack(anchor="w", padx=22, pady=(20, 14))
        entry = tk.Entry(dialog, bg="#14171b", fg=TEXT, insertbackground=TEXT,
                         relief="flat", font=("Segoe UI", 10))
        entry.pack(fill="x", padx=22, ipady=7)
        entry.focus_set()
        error_var = tk.StringVar()
        tk.Label(dialog, textvariable=error_var, bg=PANEL, fg="#ff8e8e",
                 font=("Segoe UI", 8)).pack(anchor="w", padx=22, pady=(5, 0))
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

'''
source_path.write_text(source[:start] + replacement + source[end:], encoding="utf-8")
print("Repaired the Run new task method.")
