import random
import time
import threading
import tkinter as tk
from tkinter import ttk

from ui_theme import load_config, get_theme

try:
    import winsound
except ImportError:
    winsound = None


class USDTFlashingUI(tk.Tk):
    def __init__(self):
        super().__init__()

        self._config = load_config()
        self._theme_name = tk.StringVar(value="NEON")
        theme = get_theme(self._config, self._theme_name.get())

        # Window config
        self.title("USDT LAB — HACK MODE")
        self.configure(bg=theme["bg_primary"])
        self.geometry("1100x650")
        self.minsize(900, 550)

        # Global style from theme
        self.fg_primary = theme["fg_primary"]
        self.fg_secondary = theme["fg_secondary"]
        self.bg_primary = theme["bg_primary"]
        self.bg_panel = theme["bg_panel"]
        self.accent = theme.get("accent", "#ff0077")

        self._setup_style()
        self.speed_factor = tk.DoubleVar(value=1.0)
        self._paused_tx = False
        self._paused_matrix = False
        self._paused_balance = False
        self._build_layout()
        self._start_simulation_threads()
        self._start_node_stats()
        self._pulse_status()

    def _setup_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure(
            "Hacker.TFrame",
            background=self.bg_panel,
            bordercolor="#0f1923",
            relief="flat",
        )
        style.configure(
            "Hacker.TLabel",
            background=self.bg_panel,
            foreground=self.fg_primary,
            font=("Consolas", 11),
        )
        style.configure(
            "HackerTitle.TLabel",
            background=self.bg_primary,
            foreground=self.fg_secondary,
            font=("Consolas", 18, "bold"),
        )
        style.configure(
            "HackerBig.TLabel",
            background=self.bg_panel,
            foreground=self.fg_primary,
            font=("Consolas", 20, "bold"),
        )
        style.configure(
            "HackerSmall.TLabel",
            background=self.bg_panel,
            foreground="#7af7c4",
            font=("Consolas", 9),
        )

        style.configure(
            "Hacker.Horizontal.TProgressbar",
            troughcolor=self.bg_panel,
            background=self.fg_secondary,
            bordercolor="#0f1923",
            lightcolor=self.fg_secondary,
            darkcolor="#021015",
        )

    def _build_layout(self):
        # Top banner
        top = ttk.Frame(self, style="Hacker.TFrame")
        top.pack(side=tk.TOP, fill=tk.X)

        title = ttk.Label(
            top,
            text="[ USDT FLASH LAB ]",
            style="HackerTitle.TLabel",
        )
        title.pack(side=tk.LEFT, padx=16, pady=(6, 2))

        # Theme selector + info
        right_box = ttk.Frame(top, style="Hacker.TFrame")
        right_box.pack(side=tk.RIGHT, padx=16, pady=(4, 2))

        ttk.Label(
            right_box,
            text="THEME",
            style="HackerSmall.TLabel",
        ).pack(anchor="e")

        theme_box = ttk.Combobox(
            right_box,
            values=["NEON", "CYBERPUNK", "TERMINAL"],
            textvariable=self._theme_name,
            state="readonly",
            width=11,
        )
        theme_box.pack(anchor="e")
        theme_box.bind("<<ComboboxSelected>>", self._on_theme_change)

        warning = ttk.Label(
            right_box,
            text="// NO REAL CHAIN USED",
            style="HackerSmall.TLabel",
        )
        warning.pack(anchor="e", pady=(2, 0))

        # Main body split
        body = ttk.Frame(self, style="Hacker.TFrame")
        body.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=10, pady=8)

        body.columnconfigure(0, weight=2)
        body.columnconfigure(1, weight=3)
        body.rowconfigure(0, weight=1)
        body.rowconfigure(1, weight=1)

        # Left: wallet info + gauges
        self._build_left_panel(body)

        # Right top: transaction stream
        self._build_tx_panel(body)

        # Right bottom: hex/matrix rain
        self._build_matrix_panel(body)

        # Status bar
        self._build_status_bar()

    def _build_left_panel(self, parent):
        left = ttk.Frame(parent, style="Hacker.TFrame")
        left.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(0, 6))

        # Wallet header
        header = ttk.Label(
            left,
            text="WALLET CHANNEL",
            style="Hacker.TLabel",
        )
        header.pack(anchor="w", padx=10, pady=(10, 4))

        address_label = ttk.Label(
            left,
            text="ADDR 0xF1A5H-FAKE-USDT-0000-0000-0000",
            style="HackerSmall.TLabel",
        )
        address_label.pack(anchor="w", padx=10)

        # Balance display
        balance_frame = ttk.Frame(left, style="Hacker.TFrame")
        balance_frame.pack(fill=tk.X, padx=10, pady=(20, 10))

        ttk.Label(
            balance_frame,
            text="BALANCE",
            style="HackerSmall.TLabel",
        ).pack(anchor="w")

        self.balance_var = tk.StringVar(value="0.000000 USDT")
        balance_label = ttk.Label(
            balance_frame,
            textvariable=self.balance_var,
            style="HackerBig.TLabel",
        )
        balance_label.pack(anchor="w", pady=(2, 0))

        ttk.Label(
            balance_frame,
            text="// RANDOMIZED DISPLAY — DO NOT TRUST FOR REAL FUNDS",
            style="HackerSmall.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        # Session stats
        stats = ttk.Frame(left, style="Hacker.TFrame")
        stats.pack(fill=tk.X, padx=10, pady=(20, 10))

        ttk.Label(stats, text="SESSION METRICS", style="HackerSmall.TLabel").pack(
            anchor="w", pady=(0, 4)
        )

        self.tx_count_var = tk.StringVar(value="TX: 0")
        self.usdt_in_var = tk.StringVar(value="IN: 0.0000 USDT")
        self.usdt_out_var = tk.StringVar(value="OUT: 0.0000 USDT")

        for var in (self.tx_count_var, self.usdt_in_var, self.usdt_out_var):
            ttk.Label(stats, textvariable=var, style="Hacker.TLabel").pack(
                anchor="w"
            )

        # Fake node telemetry
        node = ttk.Frame(left, style="Hacker.TFrame")
        node.pack(fill=tk.X, padx=10, pady=(10, 10))

        ttk.Label(
            node,
            text="NODE TELEMETRY (SIMULATED)",
            style="HackerSmall.TLabel",
        ).pack(anchor="w", pady=(0, 4))

        ttk.Label(node, text="CPU LOAD", style="HackerSmall.TLabel").pack(
            anchor="w"
        )
        self.node_cpu = ttk.Progressbar(
            node,
            style="Hacker.Horizontal.TProgressbar",
            orient="horizontal",
            mode="determinate",
            maximum=100,
        )
        self.node_cpu.pack(fill=tk.X, pady=(0, 4))

        ttk.Label(node, text="MEMORY", style="HackerSmall.TLabel").pack(
            anchor="w"
        )
        self.node_mem = ttk.Progressbar(
            node,
            style="Hacker.Horizontal.TProgressbar",
            orient="horizontal",
            mode="determinate",
            maximum=100,
        )
        self.node_mem.pack(fill=tk.X, pady=(0, 4))

        self.node_ping_label = ttk.Label(
            node,
            text="PING: 0 ms",
            style="HackerSmall.TLabel",
        )
        self.node_ping_label.pack(anchor="w", pady=(2, 0))

        self.node_ping = ttk.Progressbar(
            node,
            style="Hacker.Horizontal.TProgressbar",
            orient="horizontal",
            mode="determinate",
            maximum=250,
        )
        self.node_ping.pack(fill=tk.X, pady=(0, 4))

        # Session summary (visual only)
        summary = ttk.Frame(left, style="Hacker.TFrame")
        summary.pack(fill=tk.X, padx=10, pady=(4, 4))

        ttk.Label(
            summary,
            text="MISSION SUMMARY (SIM)",
            style="HackerSmall.TLabel",
        ).pack(anchor="w", pady=(0, 2))

        self.summary_tx_var = tk.StringVar(value="TX: 0")
        self.summary_volume_var = tk.StringVar(value="VOLUME: 0.0000 USDT")
        self.summary_fee_var = tk.StringVar(value="FEES: 0.0000")

        ttk.Label(summary, textvariable=self.summary_tx_var, style="Hacker.TLabel").pack(
            anchor="w"
        )
        ttk.Label(summary, textvariable=self.summary_volume_var, style="Hacker.TLabel").pack(
            anchor="w"
        )
        ttk.Label(summary, textvariable=self.summary_fee_var, style="Hacker.TLabel").pack(
            anchor="w"
        )

        # Fake controls
        controls = ttk.Frame(left, style="Hacker.TFrame")
        controls.pack(fill=tk.BOTH, expand=True, padx=10, pady=(20, 10))

        ttk.Label(
            controls,
            text="CONTROL CONSOLE",
            style="HackerSmall.TLabel",
        ).pack(anchor="w", pady=(0, 4))

        self.mode_var = tk.StringVar(value="STEALTH")

        modes_frame = ttk.Frame(controls, style="Hacker.TFrame")
        modes_frame.pack(anchor="w", pady=4)

        for text in ("STEALTH", "BURST", "RAIN", "ANON"):
            rb = ttk.Radiobutton(
                modes_frame,
                text=text,
                value=text,
                variable=self.mode_var,
                style="Toolbutton",
                command=self._on_mode_change,
            )
            rb.configure(cursor="hand2")
            rb.pack(side=tk.LEFT, padx=2)

        ttk.Label(
            controls,
            text="These switches only change animation patterns.\nNo chain, node or wallet is touched.",
            style="HackerSmall.TLabel",
            justify=tk.LEFT,
        ).pack(anchor="w", pady=(10, 4))

        # Speed + pause controls
        speed_frame = ttk.Frame(controls, style="Hacker.TFrame")
        speed_frame.pack(fill=tk.X, pady=(4, 4))

        ttk.Label(
            speed_frame,
            text="SPEED",
            style="HackerSmall.TLabel",
        ).grid(row=0, column=0, sticky="w")

        slider = ttk.Scale(
            speed_frame,
            from_=0.5,
            to=2.0,
            orient="horizontal",
            variable=self.speed_factor,
        )
        slider.grid(row=1, column=0, sticky="we", pady=(2, 0))

        speed_frame.columnconfigure(0, weight=1)

        self.pause_btn = ttk.Button(
            speed_frame,
            text="PAUSE STREAM",
            command=self._toggle_pause,
        )
        self.pause_btn.grid(row=1, column=1, sticky="e", padx=(8, 0))

    def _build_tx_panel(self, parent):
        frame = ttk.Frame(parent, style="Hacker.TFrame")
        frame.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        header = ttk.Label(
            frame,
            text="TX STREAM (FAKE LOG)",
            style="Hacker.TLabel",
        )
        header.pack(anchor="w", padx=10, pady=(10, 4))

        # Small sparkline-style price chart (visual only)
        self.price_canvas = tk.Canvas(
            frame,
            bg=self.bg_panel,
            highlightthickness=0,
            height=40,
        )
        self.price_canvas.pack(fill=tk.X, padx=10, pady=(0, 4))
        self._price_points = []
        self._price_value = 1.0000
        self.after(500, self._update_price_chart)

        # Text widget inside a border
        container = tk.Frame(frame, bg="#0b121b")
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=(4, 10))

        self.tx_text = tk.Text(
            container,
            bg="#050b12",
            fg=self.fg_primary,
            insertbackground=self.fg_secondary,
            relief="flat",
            font=("Consolas", 10),
            wrap="none",
        )
        self.tx_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Color themes for different kinds of visual transactions
        self.tx_text.tag_configure("in_tx", foreground="#5af7b0")
        self.tx_text.tag_configure("out_tx", foreground="#ff4d94")
        self.tx_text.tag_configure("pending_tx", foreground="#ffd166")
        self.tx_text.tag_configure("confirmed_tx", foreground="#00f5d4")
        self.tx_text.tag_configure("simulated_tx", foreground="#9b5de5")

        scroll_y = ttk.Scrollbar(
            container,
            orient="vertical",
            command=self.tx_text.yview,
        )
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        self.tx_text.configure(yscrollcommand=scroll_y.set)

        self.tx_text.insert(
            tk.END,
            "// STREAM INITIALIZED — ALL ENTRIES BELOW ARE SYNTHETIC AND FOR SHOW ONLY\n",
        )
        self.tx_text.configure(state=tk.DISABLED)

        # Compact table of last N visual transactions
        self.tx_table = ttk.Treeview(
            frame,
            columns=("dir", "amount", "status", "hash"),
            show="headings",
            height=4,
        )
        self.tx_table.heading("dir", text="DIR")
        self.tx_table.heading("amount", text="AMOUNT (USDT)")
        self.tx_table.heading("status", text="STATUS")
        self.tx_table.heading("hash", text="TX ID (short)")

        self.tx_table.column("dir", width=50, anchor="center")
        self.tx_table.column("amount", width=130, anchor="e")
        self.tx_table.column("status", width=90, anchor="center")
        self.tx_table.column("hash", width=180, anchor="w")

        self.tx_table.pack(fill=tk.X, padx=10, pady=(0, 8))

    def _build_matrix_panel(self, parent):
        frame = ttk.Frame(parent, style="Hacker.TFrame")
        frame.grid(row=1, column=1, sticky="nsew", padx=(6, 0), pady=(6, 0))

        header = ttk.Label(
            frame,
            text="HEX / MATRIX NOISE",
            style="Hacker.TLabel",
        )
        header.pack(anchor="w", padx=10, pady=(10, 4))

        self.matrix_canvas = tk.Canvas(
            frame,
            bg="#02060a",
            highlightthickness=0,
        )
        self.matrix_canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=(4, 4))

        # Mempool heatmap (visual only)
        self.heatmap_canvas = tk.Canvas(
            frame,
            bg="#02060a",
            highlightthickness=0,
            height=60,
        )
        self.heatmap_canvas.pack(fill=tk.X, padx=10, pady=(0, 8))

        self._heatmap_cells = []

        self.after(500, self._init_matrix)
        self.after(700, self._init_heatmap)

    def _build_status_bar(self):
        bar = tk.Frame(self, bg="#010308")
        bar.pack(side=tk.BOTTOM, fill=tk.X)

        self.status_var = tk.StringVar(
            value="READY — DEMO MODE • NO REAL USDT OPERATIONS"
        )
        label = tk.Label(
            bar,
            textvariable=self.status_var,
            bg="#010308",
            fg="#5af7b0",
            font=("Consolas", 9),
            anchor="w",
        )
        label.pack(side=tk.LEFT, padx=10, pady=3)
        self.status_label = label

        right_label = tk.Label(
            bar,
            text="USDT FLASH UI / DEMO ONLY",
            bg="#010308",
            fg="#3ddcff",
            font=("Consolas", 9),
            anchor="e",
        )
        right_label.pack(side=tk.RIGHT, padx=10)

    # === Simulation logic ===

    def _start_simulation_threads(self):
        threading.Thread(target=self._simulate_balance, daemon=True).start()
        threading.Thread(target=self._simulate_transactions, daemon=True).start()

    def _start_node_stats(self):
        self._update_node_stats()

    def _simulate_balance(self):
        visual_balance = 0.0
        while True:
            if self._paused_balance:
                time.sleep(0.15)
                continue

            delta = random.uniform(-2.5, 5.0)
            visual_balance = max(0.0, visual_balance + delta)
            self._safe_set(self.balance_var, f"{visual_balance:,.6f} USDT")

            base_sleep = random.uniform(0.4, 1.2)
            factor = max(self.speed_factor.get(), 0.1)
            time.sleep(base_sleep / factor)

    def _simulate_transactions(self):
        tx_count = 0
        usdt_in = 0.0
        usdt_out = 0.0

        fake_prefixes = [
            "0xFAKE",
            "0xUSDT",
            "0xSIMU",
            "0xVIZ0",
            "0x0000",
        ]

        while True:
            if self._paused_tx:
                time.sleep(0.12)
                continue
            direction = random.choice(["IN", "OUT"])
            amount = abs(random.gauss(120, 80))
            amount = max(0.0001, round(amount, 4))

            if direction == "IN":
                usdt_in += amount
            else:
                usdt_out += amount

            tx_count += 1

            ts = time.strftime("%H:%M:%S")
            prefix = random.choice(fake_prefixes)
            tail = "".join(random.choice("0123456789abcdef") for _ in range(8))

            tx_hash = f"{prefix}-{tail.upper()}"

            latency = random.uniform(0.03, 0.58)
            status = random.choice(["PENDING", "CONFIRMED", "SIMULATED"])

            line = (
                f"[{ts}] {direction:<3} | {amount:>10.4f} USDT | "
                f"{status:<10} | TX# {tx_hash}\n"
            )

            self._append_tx(line, direction, status)

            # Update compact table and summary metrics
            self._update_tx_table(direction, amount, status, tx_hash)

            total_volume = usdt_in + usdt_out
            visual_fees = total_volume * 0.0008  # purely cosmetic

            self._safe_set(self.summary_tx_var, f"TX: {tx_count}")
            self._safe_set(
                self.summary_volume_var,
                f"VOLUME: {total_volume:,.4f} USDT",
            )
            self._safe_set(
                self.summary_fee_var,
                f"FEES: {visual_fees:,.4f} USDT",
            )

            self._safe_set(self.tx_count_var, f"TX: {tx_count}")
            self._safe_set(self.usdt_in_var, f"IN: {usdt_in:,.4f} USDT")
            self._safe_set(self.usdt_out_var, f"OUT: {usdt_out:,.4f} USDT")

            self._safe_set(
                self.status_var,
                f"SIMULATING TRAFFIC — TX COUNT: {tx_count}",
            )

            # Sound FX disabled (no beeps).

            factor = max(self.speed_factor.get(), 0.1)
            time.sleep((0.15 + latency) / factor)

    def _append_tx(self, line: str, direction: str, status: str):
        def inner():
            self.tx_text.configure(state=tk.NORMAL)
            start = self.tx_text.index(tk.END)
            self.tx_text.insert(tk.END, line)
            end = self.tx_text.index(tk.END)

            tags = []
            if direction == "IN":
                tags.append("in_tx")
            else:
                tags.append("out_tx")

            if status == "PENDING":
                tags.append("pending_tx")
            elif status == "CONFIRMED":
                tags.append("confirmed_tx")
            else:
                tags.append("simulated_tx")

            for tag in tags:
                self.tx_text.tag_add(tag, start, end)

            self.tx_text.see(tk.END)
            self.tx_text.configure(state=tk.DISABLED)

        self._safe_call(inner)

    def _update_tx_table(self, direction: str, amount: float, status: str, tx_hash: str):
        def inner():
            if not hasattr(self, "tx_table"):
                return

            short_hash = tx_hash[:12]
            values = (
                direction,
                f"{amount:,.4f}",
                status,
                short_hash,
            )

            self.tx_table.insert("", 0, values=values)

            # Keep only the last N entries for a clean dashboard look
            max_rows = 8
            children = self.tx_table.get_children()
            for item in children[max_rows:]:
                self.tx_table.delete(item)

        self._safe_call(inner)

    def _safe_set(self, var: tk.StringVar, value: str):
        self._safe_call(lambda: var.set(value))

    def _safe_call(self, func):
        try:
            self.after(0, func)
        except RuntimeError:
            # Window likely closed
            pass

    def _update_node_stats(self):
        cpu = random.randint(5, 98)
        mem = random.randint(10, 96)
        ping = random.randint(5, 220)

        self.node_cpu["value"] = cpu
        self.node_mem["value"] = mem
        self.node_ping["value"] = min(ping, 250)

        self.node_ping_label.configure(text=f"PING: {ping} ms")

        factor = max(self.speed_factor.get(), 0.25)
        interval = int(450 / factor)
        self.after(interval, self._update_node_stats)

    # === Matrix noise ===

    def _init_matrix(self):
        self.matrix_canvas.delete("all")

        width = self.matrix_canvas.winfo_width() or 600
        height = self.matrix_canvas.winfo_height() or 200

        columns = max(20, width // 20)
        rows = max(8, height // 20)

        self.matrix_chars = []
        for c in range(columns):
            for r in range(rows):
                x = c * 20 + random.randint(-2, 2)
                y = r * 20 + random.randint(-2, 2)
                ch = random.choice("0123456789ABCDEFUSDT")
                color = random.choice([self.fg_primary, self.fg_secondary, "#065f46"])
                item = self.matrix_canvas.create_text(
                    x,
                    y,
                    text=ch,
                    fill=color,
                    font=("Consolas", 9),
                )
                self.matrix_chars.append(item)

        self._animate_matrix()

    def _update_price_chart(self):
        if not hasattr(self, "price_canvas"):
            return

        c = self.price_canvas
        width = c.winfo_width() or 300
        height = c.winfo_height() or 40

        # Random walk around 1.0000 for a USDT-like price
        delta = random.uniform(-0.0008, 0.0008)
        self._price_value = max(0.98, min(1.02, self._price_value + delta))
        self._price_points.append(self._price_value)

        max_points = 60
        if len(self._price_points) > max_points:
            self._price_points = self._price_points[-max_points:]

        c.delete("all")

        if self._price_points:
            min_p = min(self._price_points)
            max_p = max(self._price_points)
            spread = max(max_p - min_p, 0.0001)

            coords = []
            for i, p in enumerate(self._price_points):
                x = width * i / max(len(self._price_points) - 1, 1)
                y = height - ((p - min_p) / spread) * (height - 8) - 4
                coords.append((x, y))

            for i in range(1, len(coords)):
                x1, y1 = coords[i - 1]
                x2, y2 = coords[i]
                c.create_line(x1, y1, x2, y2, fill=self.fg_secondary, width=2)

        # Current price label
        c.create_text(
            width - 4,
            6,
            text=f"USDT: {self._price_value:0.4f}",
            anchor="ne",
            fill=self.fg_primary,
            font=("Consolas", 9),
        )

        factor = max(self.speed_factor.get(), 0.25)
        interval = int(550 / factor)
        try:
            self.after(interval, self._update_price_chart)
        except tk.TclError:
            pass

    def _animate_matrix(self):
        if not hasattr(self, "matrix_chars"):
            return
        if not self._paused_matrix:
            for item in self.matrix_chars:
                dx = random.randint(-1, 1)
                dy = random.randint(0, 2)
                self.matrix_canvas.move(item, dx, dy)

                if random.random() < 0.12:
                    new_ch = random.choice("0123456789ABCDEFUSDT")
                    self.matrix_canvas.itemconfigure(item, text=new_ch)

                x, y = self.matrix_canvas.coords(item)
                h = self.matrix_canvas.winfo_height() or 200
                if y > h + 10:
                    self.matrix_canvas.move(item, 0, -h - 20)

            # Occasional glitch flash overlay for a cinematic effect
            if random.random() < 0.04:
                self._glitch_flash()

        speed = {
            "STEALTH": 120,
            "BURST": 40,
            "RAIN": 65,
            "ANON": 90,
        }.get(self.mode_var.get(), 80)

        factor = max(self.speed_factor.get(), 0.25)
        delay = int(speed / factor)
        self.after(delay, self._animate_matrix)

    # === Heatmap + glitch visuals ===

    def _init_heatmap(self):
        if not hasattr(self, "heatmap_canvas"):
            return

        c = self.heatmap_canvas
        c.delete("all")

        width = c.winfo_width() or 300
        height = c.winfo_height() or 60

        cols = 10
        rows = 4
        cell_w = width / cols
        cell_h = height / rows

        self._heatmap_cells = []
        for r in range(rows):
            for col in range(cols):
                x1 = col * cell_w
                y1 = r * cell_h
                x2 = x1 + cell_w
                y2 = y1 + cell_h
                rect = c.create_rectangle(
                    x1 + 1,
                    y1 + 1,
                    x2 - 1,
                    y2 - 1,
                    outline="",
                    fill="#041016",
                )
                self._heatmap_cells.append(rect)

        self._update_heatmap()

    def _update_heatmap(self):
        if not hasattr(self, "heatmap_canvas") or not self._heatmap_cells:
            return

        c = self.heatmap_canvas

        for rect in self._heatmap_cells:
            level = random.random()
            if level < 0.2:
                color = "#042f2e"
            elif level < 0.5:
                color = "#0d9488"
            elif level < 0.8:
                color = "#f97316"
            else:
                color = "#ef4444"
            c.itemconfigure(rect, fill=color)

        factor = max(self.speed_factor.get(), 0.25)
        interval = int(520 / factor)
        try:
            self.after(interval, self._update_heatmap)
        except tk.TclError:
            pass

    def _glitch_flash(self):
        if not hasattr(self, "matrix_canvas"):
            return

        c = self.matrix_canvas
        w = c.winfo_width() or 400
        h = c.winfo_height() or 200

        # Draw a few bars to simulate a glitch
        for _ in range(3):
            x1 = random.randint(0, int(w * 0.6))
            x2 = x1 + random.randint(int(w * 0.2), int(w * 0.5))
            y = random.randint(0, h)
            bar = c.create_rectangle(
                x1,
                y,
                x2,
                y + 4,
                fill=self.fg_secondary,
                outline="",
            )
            c.after(120, lambda b=bar: c.delete(b))

    def _on_mode_change(self):
        mode = self.mode_var.get()
        self._safe_set(self.status_var, f"MODE SWITCHED  {mode}")

    def _toggle_pause(self):
        # Toggle pause for the main animated systems (tx stream, matrix, balance)
        paused = not self._paused_tx
        self._paused_tx = paused
        self._paused_matrix = paused
        self._paused_balance = paused

        label = "RESUME STREAM" if paused else "PAUSE STREAM"
        try:
            self.pause_btn.configure(text=label)
        except tk.TclError:
            pass

    def _pulse_status(self):
        colors = ("#5af7b0", "#3ddcff", "#00ff99")
        idx = getattr(self, "_pulse_idx", 0)
        next_color = colors[idx % len(colors)]
        try:
            self.status_label.configure(fg=next_color)
        except tk.TclError:
            return
        self._pulse_idx = idx + 1
        self.after(260, self._pulse_status)

    def _on_theme_change(self, event=None):
        # Apply a new theme to core colors and widgets
        theme = get_theme(self._config, self._theme_name.get())
        self.fg_primary = theme["fg_primary"]
        self.fg_secondary = theme["fg_secondary"]
        self.bg_primary = theme["bg_primary"]
        self.bg_panel = theme["bg_panel"]
        self.accent = theme.get("accent", self.accent)

        self.configure(bg=self.bg_primary)
        self._setup_style()

        # Update key widget backgrounds/foregrounds
        try:
            self.tx_text.configure(
                bg=self.bg_panel,
                fg=self.fg_primary,
                insertbackground=self.fg_secondary,
            )
            self.matrix_canvas.configure(bg=self.bg_primary)
        except tk.TclError:
            pass


def main():
    app = USDTFlashingUI()
    app.mainloop()


if __name__ == "__main__":
    main()
