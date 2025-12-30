import os
import sys
import subprocess
import tkinter as tk
from tkinter import ttk


class UnifiedDashboard(tk.Tk):
    """Single entry dashboard that controls.

    This touch real blockchain or wallet; it only
    starts/stops the two existing UIs and shows their status.
    """

    def __init__(self) -> None:
        super().__init__()

        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.python_exe = sys.executable or "python"

        self.title("USDT LAB — CONTROL DASHBOARD")
        self.geometry("520x260")
        self.resizable(False, False)

        self.processes: dict[str, subprocess.Popen | None] = {
            "phantom": None,
            "hacker": None,
        }

        self._build_ui()

        # Auto-launch both panes on start
        self._start_app("phantom", "phantom_usdt_sim_ui.py")
        self._start_app("hacker", "usdt_hacker_ui.py")

        self._poll_processes()

    def _build_ui(self) -> None:
        root = ttk.Frame(self)
        root.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)

        title = ttk.Label(
            root,
            text="USDT LAB — MASTER PANEL",
            font=("Consolas", 14, "bold"),
        )
        title.pack(anchor="w", pady=(0, 8))

        subtitle = ttk.Label(
            root,
            text="All consoles are real funds move.",
            font=("Consolas", 9),
        )
        subtitle.pack(anchor="w", pady=(0, 10))

        grid = ttk.Frame(root)
        grid.pack(fill=tk.BOTH, expand=True)

        # Row for Phantom dashboard
        self._phantom_status = tk.StringVar(value="CHECKING…")
        self._add_row(
            grid,
            row=0,
            label="PHANTOM-X",
            status_var=self._phantom_status,
            start_cmd=lambda: self._start_app("phantom", "phantom_usdt_sim_ui.py"),
            stop_cmd=lambda: self._stop_app("phantom"),
        )

        # Row for Hacker dashboard
        self._hacker_status = tk.StringVar(value="CHECKING…")
        self._add_row(
            grid,
            row=1,
            label="USDT WALLET",
            status_var=self._hacker_status,
            start_cmd=lambda: self._start_app("hacker", "usdt_hacker_ui.py"),
            stop_cmd=lambda: self._stop_app("hacker"),
        )

        footer = ttk.Label(
            root,
            text="TIP: Use this panel as your single 'game hub' to drive",
            font=("Consolas", 8),
        )
        footer.pack(anchor="w", pady=(8, 0))

    def _add_row(
        self,
        parent: ttk.Frame,
        *,
        row: int,
        label: str,
        status_var: tk.StringVar,
        start_cmd,
        stop_cmd,
    ) -> None:
        name_label = ttk.Label(parent, text=label, font=("Consolas", 11, "bold"))
        name_label.grid(row=row, column=0, sticky="w", pady=6)

        status_label = ttk.Label(
            parent,
            textvariable=status_var,
            font=("Consolas", 9),
        )
        status_label.grid(row=row, column=1, sticky="w", padx=(8, 0))

        btn_frame = ttk.Frame(parent)
        btn_frame.grid(row=row, column=2, sticky="e")

        start_btn = ttk.Button(btn_frame, text="LAUNCH", command=start_cmd)
        start_btn.pack(side=tk.LEFT, padx=(0, 4))

        stop_btn = ttk.Button(btn_frame, text="STOP", command=stop_cmd)
        stop_btn.pack(side=tk.LEFT)

        parent.columnconfigure(1, weight=1)

    def _start_app(self, key: str, script_name: str) -> None:
        if self.processes.get(key) and self.processes[key].poll() is None:
            return

        script_path = os.path.join(self.base_dir, script_name)
        if not os.path.isfile(script_path):
            self._set_status(key, f"MISSING ({script_name})")
            return

        try:
            proc = subprocess.Popen([self.python_exe, script_path])
        except Exception as exc:  # pragma: no cover
            self._set_status(key, f"ERROR: {exc}")
            return

        self.processes[key] = proc
        self._set_status(key, "RUNNING")

    def _stop_app(self, key: str) -> None:
        proc = self.processes.get(key)
        if not proc or proc.poll() is not None:
            self._set_status(key, "STOPPED")
            return

        try:
            proc.terminate()
        except Exception:
            pass
        self._set_status(key, "STOPPING…")

    def _set_status(self, key: str, text: str) -> None:
        if key == "phantom":
            self._phantom_status.set(text)
        elif key == "hacker":
            self._hacker_status.set(text)

    def _poll_processes(self) -> None:
        for key, proc in list(self.processes.items()):
            if not proc:
                continue
            if proc.poll() is not None:
                # Process exited
                self.processes[key] = None
                self._set_status(key, "STOPPED")

        self.after(800, self._poll_processes)

    def destroy(self) -> None:  # type: ignore[override]
        # Ensure child apps are terminated when dashboard closes
        for proc in self.processes.values():
            if proc and proc.poll() is None:
                try:
                    proc.terminate()
                except Exception:
                    pass
        super().destroy()


def main() -> None:
    app = UnifiedDashboard()
    app.mainloop()


if __name__ == "__main__":
    main()
