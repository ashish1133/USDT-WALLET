import random
import threading
import time
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox

try:
    import winsound
except ImportError:  # Non-Windows or audio not available
    winsound = None

from ui_theme import load_config, get_theme


VERSION = "v3.7.2"
BUILD = "PHANTOM-X"


class PhantomUSDTFlashUI(tk.Tk):
    def __init__(self):
        super().__init__()

        self._config = load_config()
        self._theme_name = tk.StringVar(value="NEON")
        theme = get_theme(self._config, self._theme_name.get())

        self.title("USDT PHANTOM-X  — LOGIN")
        self.geometry("980x620")
        self.minsize(880, 540)
        self.configure(bg=theme["bg_primary"])

        self.fg_primary = theme["fg_primary"]
        self.fg_secondary = theme["fg_secondary"]
        self.fg_warn = theme.get("accent", "#ff4d94")
        self.bg_primary = theme["bg_primary"]
        self.bg_panel = theme["bg_panel"]
        self.bg_log = theme["bg_log"]

        self._setup_style()

        self._current_frame = None
        self.sim_running = False
        self._replay_mode = False
        self._last_mission = None
        self.username = tk.StringVar()
        self.password = tk.StringVar()

        self.network_var = tk.StringVar(value="TRC20")
        self.crypto_var = tk.StringVar(value="USDT")
        self.receiver_var = tk.StringVar()
        self.amount_var = tk.StringVar(
            value=str(self._config.get("phantom", {}).get("default_amount", 1000))
        )
        self.auth_code_var = tk.StringVar()

        # Top-level visual metrics (cosmetic only)
        self.latency_var = tk.StringVar(value="—")
        self.blocks_var = tk.StringVar(value="—")
        self.tps_var = tk.StringVar(value="—")

        # Profile (internal only) + threat level + sound toggle
        self.profile_var = tk.StringVar(value="DEMO")
        self.threat_var = tk.StringVar(value="IDLE")
        self.sound_enabled = tk.BooleanVar(value=True)

        # Overall sequence timing (random 7–10 minutes)
        self._sequence_deadline: float | None = None

        # Live clock for header
        self.time_var = tk.StringVar(value="")

        self._build_login_view()
        self._update_clock()

    # === STYLE ===

    def _setup_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure(
            "Phantom.TFrame",
            background=self.bg_panel,
        )
        style.configure(
            "PhantomRoot.TFrame",
            background=self.bg_primary,
        )
        style.configure(
            "Phantom.TLabel",
            background=self.bg_panel,
            foreground=self.fg_primary,
            font=("Consolas", 10),
        )
        style.configure(
            "PhantomTitle.TLabel",
            background=self.bg_primary,
            foreground=self.fg_secondary,
            font=("Consolas", 16, "bold"),
        )
        style.configure(
            "PhantomSmall.TLabel",
            background=self.bg_panel,
            foreground="#7af7c4",
            font=("Consolas", 9),
        )
        style.configure(
            "PhantomWarn.TLabel",
            background=self.bg_panel,
            foreground=self.fg_warn,
            font=("Consolas", 9, "bold"),
        )
        style.configure(
            "Phantom.TButton",
            font=("Consolas", 10, "bold"),
            foreground="#02040a",
            background=self.fg_secondary,
        )
        style.map("Phantom.TButton", background=[("active", "#02b6ff")])

        style.configure(
            "Phantom.Horizontal.TProgressbar",
            troughcolor=self.bg_panel,
            background=self.fg_secondary,
            bordercolor="#0f1923",
            lightcolor=self.fg_secondary,
            darkcolor="#021015",
        )

    def _swap_frame(self, builder):
        if self._current_frame is not None:
            self._current_frame.destroy()
        self._current_frame = builder()
        self._current_frame.pack(fill=tk.BOTH, expand=True)

    # === LOGIN VIEW ===

    def _build_login_view(self):
        self.title("USDT PHANTOM-X  — LOGIN")

        root = ttk.Frame(self, style="PhantomRoot.TFrame")

        banner = ttk.Label(
            root,
            text="USDT FLASH PROJECT — PHANTOM-X ",
            style="PhantomTitle.TLabel",
        )
        banner.pack(pady=(24, 4))

        sub = ttk.Label(
            root,
            text="ACCESS CONSOLE — ALL OPERATIONS ARE REAL USDT MOVES",
            style="PhantomSmall.TLabel",
        )
        sub.pack(pady=(0, 20))

        login_card = ttk.Frame(root, style="Phantom.TFrame")
        login_card.pack(pady=20, ipadx=30, ipady=20)

        ttk.Label(
            login_card, text="USERNAME", style="PhantomSmall.TLabel"
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(10, 4))
        user_entry = ttk.Entry(login_card, textvariable=self.username, width=28)
        user_entry.grid(row=1, column=0, sticky="we", padx=16)

        ttk.Label(
            login_card, text="PASSWORD", style="PhantomSmall.TLabel"
        ).grid(row=2, column=0, sticky="w", padx=16, pady=(14, 4))
        pass_entry = ttk.Entry(
            login_card, textvariable=self.password, width=28, show="*"
        )
        pass_entry.grid(row=3, column=0, sticky="we", padx=16)

        warning = ttk.Label(
            login_card,
            text="Any credentials accepted — this panel is purely cosmetic.",
            style="PhantomWarn.TLabel",
        )
        warning.grid(row=4, column=0, sticky="w", padx=16, pady=(14, 4))

        btn = ttk.Button(
            login_card,
            text="ENTER CONSOLE",
            style="Phantom.TButton",
            command=self._on_login,
        )
        btn.grid(row=5, column=0, pady=(18, 8))

        login_card.columnconfigure(0, weight=1)

        footer = ttk.Label(
            root,
            text="DISCLAIMER: REAL BLOCKCHAIN ACCESS",
            style="PhantomSmall.TLabel",
        )
        footer.pack(side=tk.BOTTOM, pady=16)

        self._swap_frame(lambda: root)
        user_entry.focus_set()

    def _on_login(self):
        # No real auth — immediately transition with a small visual delay via logs
        self._swap_frame(self._build_main_view)

    # === MAIN VIEW ===

    def _build_main_view(self):
        self.title("USDT PHANTOM-X — DASHBOARD")

        root = ttk.Frame(self, style="PhantomRoot.TFrame")
        root.columnconfigure(0, weight=1)
        root.columnconfigure(1, weight=2)
        root.rowconfigure(1, weight=1)

        # Top banner
        top = ttk.Frame(root, style="PhantomRoot.TFrame")
        top.grid(row=0, column=0, columnspan=2, sticky="ew")

        title = ttk.Label(
            top,
            text=f"USDT FLASHING PROJECT — {BUILD} / {VERSION}",
            style="PhantomTitle.TLabel",
        )
        title.pack(side=tk.LEFT, padx=16, pady=(10, 2))

        right_box = ttk.Frame(top, style="PhantomRoot.TFrame")
        right_box.pack(side=tk.RIGHT, padx=16, pady=(4, 2))

        # Real local date/time display
        clock = ttk.Label(
            right_box,
            textvariable=self.time_var,
            style="PhantomSmall.TLabel",
        )
        clock.pack(anchor="e")

        status = ttk.Label(
            right_box,
            text="READY — Configure parameters and start.",
            style="PhantomSmall.TLabel",
        )
        status.pack(anchor="e")
        self.status_label = status

        # Theme selector
        theme_row = ttk.Frame(right_box, style="PhantomRoot.TFrame")
        theme_row.pack(anchor="e", pady=(2, 0))

        ttk.Label(
            theme_row,
            text="THEME",
            style="PhantomSmall.TLabel",
        ).pack(side=tk.LEFT, padx=(0, 6))

        selector = ttk.Combobox(
            theme_row,
            values=["NEON", "CYBERPUNK", "TERMINAL"],
            textvariable=self._theme_name,
            width=11,
            state="readonly",
        )
        selector.pack(side=tk.LEFT)
        selector.bind("<<ComboboxSelected>>", self._on_theme_change)

        # Slim metrics bar to make this feel like a live dashboard
        metrics = ttk.Frame(top, style="PhantomRoot.TFrame")
        metrics.pack(side=tk.BOTTOM, fill=tk.X, padx=16, pady=(0, 2))

        def _metric_block(parent, label_text, var):
            block = ttk.Frame(parent, style="PhantomRoot.TFrame")
            block.pack(side=tk.LEFT, padx=(0, 18))
            ttk.Label(
                block,
                text=label_text,
                style="PhantomSmall.TLabel",
            ).pack(anchor="w")
            ttk.Label(
                block,
                textvariable=var,
                style="Phantom.TLabel",
            ).pack(anchor="w")

        _metric_block(metrics, "⏱ LATENCY (ms, sim)", self.latency_var)
        _metric_block(metrics, "⛓ CHAIN HEIGHT (sim)", self.blocks_var)
        _metric_block(metrics, "⚡ THROUGHPUT (tps, sim)", self.tps_var)

        # Timeline bar for phases
        timeline = ttk.Frame(top, style="PhantomRoot.TFrame")
        timeline.pack(side=tk.BOTTOM, fill=tk.X, padx=16, pady=(0, 6))

        self._timeline_labels = []
        phases = ["LOGIN", "INIT", "ROUTING", "CONFIRMATION"]
        for idx, phase in enumerate(phases):
            lbl = ttk.Label(
                timeline,
                text=phase,
                style="PhantomSmall.TLabel",
            )
            lbl.pack(side=tk.LEFT, padx=(0 if idx == 0 else 18, 0))
            self._timeline_labels.append((phase, lbl))

        self._set_timeline_phase("LOGIN")

        # Background radar / grid (very subtle)
        self._bg_canvas = tk.Canvas(
            root,
            bg=self.bg_primary,
            highlightthickness=0,
            bd=0,
        )
        self._bg_canvas.place(relx=0, rely=0, relwidth=1, relheight=1)

        # For Canvas, .lower() normally refers to tag-lowering and expects
        # a tag/id argument. Use the generic Tk "lower" command so the
        # widget itself goes behind other children of the root frame.
        try:
            self.tk.call("lower", self._bg_canvas._w)
        except tk.TclError:
            pass

        self._animate_background_grid()

        # Left: mission loadout card
        left = ttk.Frame(root, style="Phantom.TFrame")
        left.grid(row=1, column=0, sticky="nsew", padx=(10, 4), pady=(4, 10))

        ttk.Label(left, text="MISSION LOADOUT", style="Phantom.TLabel").pack(
            anchor="w", padx=12, pady=(10, 4)
        )

        # Balance display (visual)
        bal_frame = ttk.Frame(left, style="Phantom.TFrame")
        bal_frame.pack(fill=tk.X, padx=12, pady=(4, 14))

        ttk.Label(
            bal_frame,
            text="Available balance :",
            style="PhantomSmall.TLabel",
        ).grid(row=0, column=0, sticky="w")

        initial_balance = self._config.get("phantom", {}).get("balance", 1_000_000_000)
        self.balance_var = tk.StringVar(value=f"${initial_balance:,.2f} USDT")
        ttk.Label(
            bal_frame,
            textvariable=self.balance_var,
            style="Phantom.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        # Network
        net_frame = ttk.Frame(left, style="Phantom.TFrame")
        net_frame.pack(fill=tk.X, padx=12, pady=(4, 6))

        ttk.Label(net_frame, text="⛓ Network", style="PhantomSmall.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        net_combo = ttk.Combobox(
            net_frame,
            textvariable=self.network_var,
            values=["TRC20", "ERC20", "BTC"],
            state="readonly",
            width=14,
        )
        net_combo.grid(row=1, column=0, sticky="w", pady=(2, 0))

        # Crypto
        ttk.Label(net_frame, text="Ⓐ Asset", style="PhantomSmall.TLabel").grid(
            row=0, column=1, sticky="w", padx=(16, 0)
        )
        crypto_combo = ttk.Combobox(
            net_frame,
            textvariable=self.crypto_var,
            values=["USDT", "BTC", "SOLANA"],
            state="readonly",
            width=14,
        )
        crypto_combo.grid(row=1, column=1, sticky="w", padx=(16, 0), pady=(2, 0))

        # Receiver
        recv_frame = ttk.Frame(left, style="Phantom.TFrame")
        recv_frame.pack(fill=tk.X, padx=12, pady=(10, 6))

        ttk.Label(
            recv_frame, text="🎯 Target address", style="PhantomSmall.TLabel"
        ).grid(row=0, column=0, sticky="w")
        ttk.Entry(recv_frame, textvariable=self.receiver_var).grid(
            row=1, column=0, sticky="we", pady=(2, 0)
        )

        # Amount & code
        amt_frame = ttk.Frame(left, style="Phantom.TFrame")
        amt_frame.pack(fill=tk.X, padx=12, pady=(10, 6))

        ttk.Label(amt_frame, text="💰 Amount (USD)", style="PhantomSmall.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Entry(amt_frame, textvariable=self.amount_var, width=12).grid(
            row=1, column=0, sticky="w", pady=(2, 0)
        )

        ttk.Label(amt_frame, text="🔐 Authorization code", style="PhantomSmall.TLabel").grid(
            row=0, column=1, sticky="w", padx=(16, 0)
        )
        ttk.Entry(amt_frame, textvariable=self.auth_code_var, width=16).grid(
            row=1, column=1, sticky="w", padx=(16, 0), pady=(2, 0)
        )

        # (Sound FX removed; interface is now silent.)

        # Warning text
        ttk.Label(
            left,
            text="Everything below is real transaction is created.",
            style="PhantomWarn.TLabel",
            wraplength=320,
            justify=tk.LEFT,
        ).pack(anchor="w", padx=12, pady=(14, 10))

        # Start button
        self.start_btn = ttk.Button(
            left,
            text="START FLASH ",
            style="Phantom.TButton",
            command=self._on_start,
        )
        self.start_btn.pack(anchor="w", padx=12, pady=(4, 12))

        # Replay button (enabled after first mission)
        self.replay_btn = ttk.Button(
            left,
            text="REPLAY LAST (FASTER)",
            style="Phantom.TButton",
            command=self._on_replay,
            state=tk.DISABLED,
        )
        self.replay_btn.pack(anchor="w", padx=12, pady=(0, 12))

        # Status lights
        lights = tk.Frame(left, bg=self.bg_panel)
        lights.pack(anchor="w", padx=12, pady=(0, 10))

        dot_font = ("Consolas", 9, "bold")
        self.node_led = tk.Label(
            lights,
            text=" NODE",
            fg="#555555",
            bg=self.bg_panel,
            font=dot_font,
        )
        self.node_led.pack(side=tk.LEFT, padx=(0, 10))

        self.ledger_led = tk.Label(
            lights,
            text=" LEDGER",
            fg="#555555",
            bg=self.bg_panel,
            font=dot_font,
        )
        self.ledger_led.pack(side=tk.LEFT, padx=(0, 10))

        self.gateway_led = tk.Label(
            lights,
            text=" GATEWAY",
            fg="#555555",
            bg=self.bg_panel,
            font=dot_font,
        )
        self.gateway_led.pack(side=tk.LEFT)

        # Threat monitor (purely cosmetic)
        threat_frame = ttk.Frame(left, style="Phantom.TFrame")
        threat_frame.pack(fill=tk.X, padx=12, pady=(0, 8))

        ttk.Label(
            threat_frame,
            text="THREAT MONITOR",
            style="PhantomSmall.TLabel",
        ).grid(row=0, column=0, sticky="w")

        self.threat_label = ttk.Label(
            threat_frame,
            textvariable=self.threat_var,
            style="PhantomWarn.TLabel",
        )
        self.threat_label.grid(row=1, column=0, sticky="w", pady=(2, 0))

        # Mini blockchain visualizer (purely cosmetic)
        chain_frame = ttk.Frame(left, style="Phantom.TFrame")
        chain_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 10))

        ttk.Label(
            chain_frame,
            text="BLOCK GRAPH (SIM ONLY — TRX BURN STYLE)",
            style="PhantomSmall.TLabel",
        ).pack(anchor="w", pady=(0, 4))

        self.block_canvas = tk.Canvas(
            chain_frame,
            bg="#02040a",
            highlightthickness=0,
            height=120,
        )
        self.block_canvas.pack(fill=tk.BOTH, expand=True)

        self.after(300, self._init_block_graph)

        # Right: operations center
        right = ttk.Frame(root, style="Phantom.TFrame")
        right.grid(row=1, column=1, sticky="nsew", padx=(4, 10), pady=(4, 10))
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        ttk.Label(
            right, text="OPERATIONS CENTER ", style="Phantom.TLabel"
        ).grid(row=0, column=0, sticky="w", padx=10, pady=(10, 2))

        ttk.Label(right, text="PROCESS LOG", style="PhantomSmall.TLabel").grid(
            row=1, column=0, sticky="w", padx=10, pady=(0, 2)
        )

        text_container = tk.Frame(right, bg="#0b121b")
        text_container.grid(row=2, column=0, sticky="nsew", padx=10, pady=(2, 6))

        self.log_text = tk.Text(
            text_container,
            bg=self.bg_log,
            # Force a more "hacking terminal" style for the console
            fg="#4dff88",
            insertbackground=self.fg_secondary,
            relief="flat",
            font=("Consolas", 10),
            wrap="word",
        )
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Rich text tags for more cinematic / hacking-style log coloring
        self.log_text.tag_configure("headline", foreground="#f7ff6a")  # bright banner
        self.log_text.tag_configure("meta", foreground="#6af7ff")      # cyan system lines
        self.log_text.tag_configure("warning", foreground=self.fg_warn) # alerts / notes
        self.log_text.tag_configure("hex", foreground="#3cffb3")       # neon hex stream

        scroll_y = ttk.Scrollbar(text_container, orient="vertical", command=self.log_text.yview)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.configure(yscrollcommand=scroll_y.set)

        # Packet trace strip
        trace_frame = ttk.Frame(right, style="Phantom.TFrame")
        trace_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=(0, 4))

        ttk.Label(
            trace_frame,
            text="PACKET TRACE (SOURCE → TARGET)",
            style="PhantomSmall.TLabel",
        ).pack(anchor="w")

        self.trace_canvas = tk.Canvas(
            trace_frame,
            bg="#02040a",
            highlightthickness=0,
            height=32,
        )
        self.trace_canvas.pack(fill=tk.X, pady=(2, 0))
        self._init_packet_trace()

        # Progress
        prog_frame = ttk.Frame(right, style="Phantom.TFrame")
        prog_frame.grid(row=4, column=0, sticky="ew", padx=10, pady=(4, 10))

        self.progress_label = ttk.Label(
            prog_frame,
            text="Idle.",
            style="PhantomSmall.TLabel",
        )
        self.progress_label.pack(anchor="w")

        # Long-running sequence countdown (7–10 min, cosmetic)
        self.countdown_label = ttk.Label(
            prog_frame,
            text="",
            style="PhantomSmall.TLabel",
        )
        self.countdown_label.pack(anchor="w")

        self.progress = ttk.Progressbar(
            prog_frame,
            style="Phantom.Horizontal.TProgressbar",
            orient="horizontal",
            mode="determinate",
            maximum=100,
        )
        self.progress.pack(fill=tk.X, pady=(4, 0))

        self._write_log(
            "Console ready. Configure parameters on the left and start to play the cinematic flow."
        )

        # Start pulsing the status lights
        self._pulse_indicators()

        # Start updating top-level metrics
        self._update_metrics()

        return root

    # === EVENT HANDLERS ===

    def _on_start(self):
        if not self.receiver_var.get().strip():
            messagebox.showwarning("Missing field", "Please enter a receiver address (any string is fine).")
            return

        try:
            amount = float(self.amount_var.get().replace(",", ""))
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Invalid amount", "Enter a positive numeric amount.")
            return

        if not self.auth_code_var.get().strip():
            messagebox.showwarning("Missing field", "Please provide an authorization code.")
            return

        self.start_btn.configure(state=tk.DISABLED)
        self.replay_btn.configure(state=tk.DISABLED)
        self.sim_running = True
        self._replay_mode = False

        # Pick a cinematic duration between 7 and 10 minutes
        total_seconds = random.randint(7 * 60, 10 * 60)
        self._sequence_deadline = time.time() + total_seconds
        self._begin_sequence_countdown()
        self._set_timeline_phase("INIT")
        self._set_status("RUNNING FLASH SEQUENCE — watch the log panel.")
        self._write_log("=== USDT FLASHING SOFTWARE INITIALIZATION ===")

        # Sound FX disabled (no beeps).

        t = threading.Thread(target=self._run_simulation_thread, daemon=True)
        t.start()

    def _on_replay(self):
        if self.sim_running or not self._last_mission:
            return

        net, crypto, receiver, amount, auth_code = self._last_mission
        self.network_var.set(net)
        self.crypto_var.set(crypto)
        self.receiver_var.set(receiver)
        self.amount_var.set(f"{amount:0.2f}")
        self.auth_code_var.set(auth_code)

        self.start_btn.configure(state=tk.DISABLED)
        self.replay_btn.configure(state=tk.DISABLED)
        self.sim_running = True
        self._replay_mode = True

        # New random cinematic duration for replay as well
        total_seconds = random.randint(7 * 60, 10 * 60)
        self._sequence_deadline = time.time() + total_seconds
        self._begin_sequence_countdown()
        self._set_timeline_phase("INIT")
        self._set_status("REPLAYING LAST MISSION — accelerated cinematic mode.")
        self._write_log("=== REPLAYING PREVIOUS MISSION (FASTER) ===")

        # Sound FX disabled (no beeps).

        t = threading.Thread(target=self._run_simulation_thread, daemon=True)
        t.start()

    # === CORE SEQUENCE ENGINE (BACKGROUND THREAD) ===

    def _run_simulation_thread(self):
        username = self.username.get().strip() or "operator"
        net = self.network_var.get()
        crypto = self.crypto_var.get()
        receiver = self.receiver_var.get().strip()
        auth_code = self.auth_code_var.get().strip()

        try:
            amount = float(self.amount_var.get().replace(",", ""))
        except ValueError:
            amount = 0.0

        # Login phase
        self._set_timeline_phase("LOGIN")
        self._set_threat("SCANNING")
        self._write_log(f"[LOGIN] User '{username}' accepted.")
        self._write_log("Decrypting operator profile…")
        time.sleep(random.uniform(0.8, 1.6))

        # Intro
        self._write_log("Rendering matrix rain …")
        time.sleep(1.2)
        self._write_log("Welcome to USDT FLASH PROJECT — PHANTOM-X EDITION")

        # Init steps
        self._set_timeline_phase("INIT")
        self._set_threat("ELEVATED")
        init_steps = [
            "Loading USDT Flashing Core Modules",
            "Establishing network connections (REAL USDT)",
            "Bypassing demo firewalls (REAL NARRATIVE)",
            "Initializing blockchain protocol stubs",
            "Mounting secure memory partitions (REAL)",
        ]

        for step in init_steps:
            self._step_progress(step, random.uniform(1.2, 2.4))
            self._random_log_line()

        self._step_progress("CORE SYSTEMS ONLINE", 1.8, final=True)

        # Show balance / parameters
        current_balance = self._config.get("phantom", {}).get("balance", 1_000_000_000)
        self._write_log(f"[BALANCE] Balance: ${current_balance:,.2f} USDT")
        self._write_log(f"[NETWORK] {net} | [CRYPTO] {crypto}")
        self._write_log(f"[TARGET] {receiver}")
        self._write_log(f"[AMOUNT] ${amount:,.2f}")
        self._write_log(f"[AUTH] Code received: {auth_code}")

        # Advanced steps
        self._set_timeline_phase("ROUTING")
        advanced_steps = [
            ("Establishing TOR relay nodes (cinematic)", 2.0),
            ("Encrypting transaction payload (AES-256)", 1.8),
            ("Connecting to decentralized nodes (stub)", 2.1),
            ("Bypassing transaction monitors (story only)", 1.8),
            ("Injecting spoofed headers (sim text)", 1.6),
            ("Synchronizing blockchain state", 2.0),
            ("Validating cryptographic signatures (fake)", 1.9),
            ("Routing through proxy chains (looped effect)", 2.2),
            ("Executing smart contract (dummy)", 1.8),
            ("Committing to distributed ledger narrative", 2.0),
        ]

        for text, duration in advanced_steps:
            if "proxy chains" in text.lower():
                # Briefly push threat monitor to CRITICAL during heavy routing
                self._set_threat("CRITICAL")
                for _ in range(3):
                    self._step_progress(text, duration / 3.0)
                    self._random_log_line()
                    self._hex_stream(0.4)
                self._set_threat("ELEVATED")
            else:
                self._step_progress(text, duration)
                self._random_log_line()
                self._hex_stream(0.4)

        # Ensure the overall visual sequence lasts at least until
        # the randomly chosen deadline (7–10 minutes total). While
        # waiting, keep emitting light activity so the console feels
        # alive (extra blocks/hex, etc.).
        deadline = self._sequence_deadline
        if deadline is not None:
            while time.time() < deadline:
                if not self.sim_running:
                    break
                self._random_log_line()
                if random.random() < 0.5:
                    self._hex_stream(0.25)
                time.sleep(2.0)

        # Finalization
        self._set_timeline_phase("CONFIRMATION")
        self._step_progress("BLOCKCHAIN CONFIRMATION", 2.2, final=True)

        # Fake result numbers (visual only)
        start_balance = self._config.get("phantom", {}).get("balance", 1_000_000_000)
        new_balance = start_balance - amount
        txn_id = "0x" + "".join(random.choice("0123456789ABCDEF") for _ in range(32))
        block_number = random.randint(40_000_000, 50_000_000)
        gas_used = random.randint(21_000, 100_000)

        self._write_log("")
        self._write_log("=== TRANSACTION RECEIPT ===")
        self._write_log(f"NETWORK        : {net}")
        self._write_log(f"CRYPTO         : {crypto}")
        self._write_log(f"RECEIVER       : {receiver}")
        self._write_log("----------------------------------------------")
        self._write_log(f"AMOUNT: ${amount:,.2f} USDT")
        self._write_log(f"BALANCE BEFORE : ${start_balance:,.2f}")
        self._write_log(f"BALANCE AFTER* : ${new_balance:,.2f} (display only)")
        self._write_log("----------------------------------------------")
        self._write_log(f"TX HASH (fake) : {txn_id}…")
        self._write_log(f"BLOCK NUMBER   : #{block_number:,}")
        self._write_log(f"GAS USED (sim) : {gas_used:,} wei")
        self._write_log(f"AUTH CODE      : {auth_code}")
        self._write_log("----------------------------------------------")
        self._write_log("STATUS         : SIMULATED CONFIRMATION")
        self._write_log(
            "NOTE: This UI never broadcasts to any blockchain — all values are fictional."
        )

        # Lower threat level once the visual mission is complete
        self._set_threat("CLEAR")

        self._set_status("Sequence finished — you can adjust parameters and run again.")
        self._set_progress(0, "Idle.")
        self._enable_start_btn()
        self.sim_running = False
        self._sequence_deadline = None

        # Store mission parameters for replay
        self._last_mission = (net, crypto, receiver, amount, auth_code)
        self._safe_call(lambda: self.replay_btn.configure(state=tk.NORMAL))

        # Sound FX disabled (no beeps).

        # Show a small cinematic mission summary overlay (visual only)
        self._safe_call(
            lambda: self._show_mission_summary(
                net=net,
                crypto=crypto,
                receiver=receiver,
                amount=amount,
                block_number=block_number,
                txn_id=txn_id,
            )
        )

    # === THREAD-SAFE UI HELPERS ===

    def _write_log(self, text: str):
        def inner():
            self.log_text.configure(state=tk.NORMAL)

            start_index = self.log_text.index(tk.END)
            self.log_text.insert(tk.END, text + "\n")
            end_index = self.log_text.index(tk.END)

            # Simple classification for cinematic coloring
            stripped = text.strip()
            if stripped.startswith("==="):
                tag = "headline"
            elif stripped.startswith("[") and "]" in stripped:
                tag = "meta"
            elif "NOTE:" in stripped or "DISCLAIMER" in stripped:
                tag = "warning"
            else:
                # Heuristic: treat dense hex lines specially
                parts = stripped.split()
                if len(parts) >= 8 and all(len(p) == 2 for p in parts):
                    tag = "hex"
                else:
                    tag = None

            if tag:
                self.log_text.tag_add(tag, start_index, end_index)

            self.log_text.see(tk.END)
            self.log_text.configure(state=tk.DISABLED)

        self._safe_call(inner)

    def _set_status(self, text: str):
        self._safe_call(lambda: self.status_label.configure(text=text))

    def _set_threat(self, level: str):
        """Update threat monitor text and color (visual only)."""

        def inner():
            self.threat_var.set(level)
            if not hasattr(self, "threat_label"):
                return

            color_map = {
                "IDLE": "#7af7c4",
                "SCANNING": "#ffd666",
                "ELEVATED": "#ff9f40",
                "CRITICAL": "#ff4d4d",
                "CLEAR": "#6af7ff",
            }
            self.threat_label.configure(foreground=color_map.get(level, self.fg_warn))

        self._safe_call(inner)

    def _begin_sequence_countdown(self):
        """Start or continue the long-running visual countdown."""

        def tick():
            if not self.sim_running or self._sequence_deadline is None:
                if hasattr(self, "countdown_label"):
                    try:
                        self.countdown_label.configure(text="")
                    except tk.TclError:
                        pass
                return

            remaining = int(self._sequence_deadline - time.time())
            if remaining < 0:
                remaining = 0

            mins = remaining // 60
            secs = remaining % 60
            text = f"ETA ~ {mins:02d}:{secs:02d} remaining"

            try:
                if hasattr(self, "countdown_label"):
                    self.countdown_label.configure(text=text)
            except tk.TclError:
                return

            # Schedule next tick if still running
            if self.sim_running and remaining > 0:
                try:
                    self.after(1000, self._begin_sequence_countdown)
                except tk.TclError:
                    pass
            else:
                # Clear once time has fully elapsed; final logs will appear
                try:
                    self.countdown_label.configure(text="ETA ~ 00:00 — finalizing…")
                except tk.TclError:
                    pass

        # Run the inner logic on the Tkinter thread
        self._safe_call(tick)

    def _update_clock(self):
        """Update the header clock with real local date/time."""

        try:
            now = datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
            self.time_var.set(now)
        except Exception:
            pass

        try:
            self.after(1000, self._update_clock)
        except tk.TclError:
            pass

    def _set_timeline_phase(self, phase: str):
        """Highlight the active phase in the top timeline bar.

        Runs via _safe_call so it is safe to trigger from the
        background worker thread.
        """

        if not hasattr(self, "_timeline_labels"):
            return

        def inner():
            for name, lbl in self._timeline_labels:
                try:
                    if name == phase:
                        lbl.configure(foreground=self.fg_secondary)
                    else:
                        lbl.configure(foreground="#7af7c4")
                except tk.TclError:
                    return

        self._safe_call(inner)

    def _on_theme_change(self, event=None):
        theme = get_theme(self._config, self._theme_name.get())
        self.fg_primary = theme["fg_primary"]
        self.fg_secondary = theme["fg_secondary"]
        self.fg_warn = theme.get("accent", self.fg_warn)
        self.bg_primary = theme["bg_primary"]
        self.bg_panel = theme["bg_panel"]
        self.bg_log = theme["bg_log"]

        self.configure(bg=self.bg_primary)
        self._setup_style()

        try:
            self.log_text.configure(
                bg=self.bg_log,
                fg=self.fg_primary,
                insertbackground=self.fg_secondary,
            )
            self.block_canvas.configure(bg=self.bg_primary)
        except tk.TclError:
            pass

    def _pulse_indicators(self):
        # Animated status LEDs that glow while the sequence is running
        if not hasattr(self, "node_led"):
            return

        active_colors = (self.fg_primary, self.fg_secondary)
        idle_color = "#555555"

        if self.sim_running:
            idx = getattr(self, "_led_idx", 0)
            color = active_colors[idx % len(active_colors)]
            self._led_idx = idx + 1
        else:
            color = idle_color

        for lbl in (self.node_led, self.ledger_led, self.gateway_led):
            try:
                lbl.configure(fg=color)
            except tk.TclError:
                return

        try:
            self.after(260, self._pulse_indicators)
        except tk.TclError:
            pass

    def _update_metrics(self):
        """Update the small top metrics strip with cosmetic values.

        This is purely represent real network data.
        """

        latency = random.randint(18, 240)
        blocks = random.randint(40_000_000, 50_000_000)
        tps = random.uniform(3.2, 38.7)

        def inner():
            self.latency_var.set(f"{latency} ms")
            self.blocks_var.set(f"#{blocks:,}")
            self.tps_var.set(f"{tps:0.1f} tps")

        self._safe_call(inner)

        try:
            self.after(1400, self._update_metrics)
        except tk.TclError:
            pass

    def _set_progress(self, value: int, text: str | None = None):
        def inner():
            self.progress["value"] = value
            if text is not None:
                self.progress_label.configure(text=text)

        self._safe_call(inner)

    def _enable_start_btn(self):
        self._safe_call(lambda: self.start_btn.configure(state=tk.NORMAL))

    def _safe_call(self, func):
        try:
            self.after(0, func)
        except RuntimeError:
            pass

    # === VISUAL HELPERS (COSMETIC EFFECTS) ===

    def _step_progress(self, label: str, duration: float, final: bool = False):
        # Adjust duration based on profile and replay mode
        factor = self._profile_speed_factor()
        if self._replay_mode:
            factor *= 0.6
        duration *= factor
        steps = 20
        for i in range(steps + 1):
            value = int((i / steps) * 100)
            self._set_progress(value, f"{label} … ({value}%)")
            time.sleep(duration / steps)
        if final:
            self._set_progress(100, f"{label} — done.")
            time.sleep(0.5)

    def _random_log_line(self):
        subjects = [
            "node",
            "relay",
            "validator",
            "channel",
            "session",
            "endpoint",
            "gateway",
            "cluster",
            "mesh",
            "shard",
        ]
        verbs = [
            "synchronized with",
            "handshaking",
            "negotiating with",
            "mirroring",
            "probing",
            "aligning to",
            "subscribing to",
            "scanning",
            "tunneling through",
            "bridging",
        ]
        objects = [
            "remote cluster",
            "hidden gateway",
            "consensus layer",
            "shielded endpoint",
            "bridge network",
            "relay mesh",
            "stealth backbone",
            "overlay grid",
            "TOR exit pool",
            "darknet hub",
        ]
        extras = [
            "in background",
            "with fallback enabled",
            "over encrypted tunnel",
            "using stealth mode",
            "with low latency",
            "under noise cover",
            "with dynamic routing",
            "behind firewall cloak",
            "with traffic shaping",
            "with quantum-safe ciphers",
        ]

        sentence = (
            f"{random.choice(subjects)} "
            f"{random.choice(verbs)} "
            f"{random.choice(objects)} "
            f"{random.choice(extras)}…"
        )
        # Adjust chatter level based on profile
        profile = self.profile_var.get()
        if profile == "DEMO" and random.random() < 0.5:
            return

        self._write_log(sentence)

        if profile == "CINEMATIC" and random.random() < 0.3:
            self._write_log("[NOISE] additional telemetry packets rendered for effect.")

    def _hex_stream(self, duration: float):
        # Adjust duration based on profile
        factor = self._profile_hex_factor()
        if self._replay_mode:
            factor *= 0.6
        end_time = time.time() + duration * factor
        while time.time() < end_time:
            hex_line = " ".join(f"{random.randint(0, 255):02X}" for _ in range(16))
            self._write_log(hex_line)
            time.sleep(0.08)

    def _profile_speed_factor(self) -> float:
        profile = self.profile_var.get()
        if profile == "SLOW-MO":
            return 1.4
        if profile == "CINEMATIC":
            return 1.15
        return 0.85  # DEMO is a bit quicker

    def _profile_hex_factor(self) -> float:
        profile = self.profile_var.get()
        if profile == "SLOW-MO":
            return 1.6
        if profile == "CINEMATIC":
            return 1.2
        return 0.7

    # === BLOCK GRAPH / TRX BURN VISUAL ===

    def _init_block_graph(self):
        if not hasattr(self, "block_canvas"):
            return

        c = self.block_canvas
        c.delete("all")

        width = c.winfo_width() or 260
        height = c.winfo_height() or 120

        blocks = 6
        margin_x = 18
        margin_y = 20
        gap = (width - 2 * margin_x) / max(blocks - 1, 1)
        box_w = 26
        box_h = 32

        self._block_items = []

        for i in range(blocks):
            x = margin_x + i * gap
            y = height / 2
            rect = c.create_rectangle(
                x - box_w / 2,
                y - box_h / 2,
                x + box_w / 2,
                y + box_h / 2,
                outline=self.fg_secondary,
                fill="#050814",
                width=2,
            )
            label = c.create_text(
                x,
                y,
                text=str(i + 1),
                fill=self.fg_primary,
                font=("Consolas", 9, "bold"),
            )
            self._block_items.append((rect, label))

            if i > 0:
                prev_x = margin_x + (i - 1) * gap
                c.create_line(
                    prev_x + box_w / 2,
                    y,
                    x - box_w / 2,
                    y,
                    fill="#124559",
                )

            # Occasionally draw a tiny side-branch block for cinematic effect
            if i in (2, 4):
                branch_y = y - box_h - 10
                b_rect = c.create_rectangle(
                    x - box_w / 3,
                    branch_y - box_h / 3,
                    x + box_w / 3,
                    branch_y + box_h / 3,
                    outline="#124559",
                    fill="#030712",
                    width=1,
                )
                c.create_line(
                    x,
                    y - box_h / 2,
                    x,
                    branch_y + box_h / 3,
                    fill="#124559",
                )

        self._burn_idx = 0
        self._animate_block_graph()

    def _animate_block_graph(self):
        if not hasattr(self, "block_canvas") or not hasattr(self, "_block_items"):
            return

        c = self.block_canvas

        # Reset all blocks to idle color
        for rect, label in self._block_items:
            try:
                c.itemconfigure(rect, fill="#050814", outline=self.fg_secondary)
                c.itemconfigure(label, fill=self.fg_primary)
            except tk.TclError:
                return

        # Choose an active block to highlight / burn when sim is running
        if self.sim_running and self._block_items:
            self._burn_idx = (getattr(self, "_burn_idx", 0) + 1) % len(
                self._block_items
            )
            rect, label = self._block_items[self._burn_idx]

            # Burning style colors (pure visual TRX burn effect)
            try:
                c.itemconfigure(rect, fill="#2b0000", outline="#ff4d4d")
                c.itemconfigure(label, fill="#ffb347")
            except tk.TclError:
                return

            # Small rising ember
            rx1, ry1, rx2, ry2 = c.coords(rect)
            ex = (rx1 + rx2) / 2
            ey = ry1
            ember = c.create_oval(
                ex - 3,
                ey - 6,
                ex + 3,
                ey,
                fill="#ff9248",
                outline="",
            )
            c.after(320, lambda e=ember: c.delete(e))

        delay = 260 if self.sim_running else 600
        try:
            self.after(delay, self._animate_block_graph)
        except tk.TclError:
            pass

    # === BACKGROUND GRID & PACKET TRACE ===

    def _animate_background_grid(self):
        if not hasattr(self, "_bg_canvas"):
            return

        c = self._bg_canvas
        c.delete("all")

        w = c.winfo_width() or 800
        h = c.winfo_height() or 480
        step = 32

        phase = getattr(self, "_bg_phase", 0) + 2
        self._bg_phase = phase

        offset = phase % step
        color = "#050910"

        for x in range(-step, w + step, step):
            c.create_line(x + offset, 0, x + offset, h, fill=color)
        for y in range(-step, h + step, step):
            c.create_line(0, y + offset, w, y + offset, fill=color)

        try:
            self.after(260, self._animate_background_grid)
        except tk.TclError:
            pass

    def _init_packet_trace(self):
        if not hasattr(self, "trace_canvas"):
            return

        c = self.trace_canvas
        c.delete("all")

        w = c.winfo_width() or 260
        h = c.winfo_height() or 32

        y = h / 2
        margin = 22
        c.create_line(margin, y, w - margin, y, fill="#124559")
        c.create_text(margin - 10, y, text="SRC", fill=self.fg_secondary, font=("Consolas", 8))
        c.create_text(w - margin + 10, y, text="DST", fill=self.fg_secondary, font=("Consolas", 8))

        self._trace_dots = []
        for i in range(5):
            x = margin + i * ((w - 2 * margin) / 4)
            dot = c.create_oval(x - 3, y - 3, x + 3, y + 3, fill=self.fg_primary, outline="")
            self._trace_dots.append(dot)

        self._animate_packet_trace()

    def _animate_packet_trace(self):
        if not hasattr(self, "trace_canvas") or not hasattr(self, "_trace_dots"):
            return

        c = self.trace_canvas
        w = c.winfo_width() or 260
        margin = 22

        if self.sim_running:
            for dot in self._trace_dots:
                c.move(dot, 6, 0)
                x1, _, x2, _ = c.coords(dot)
                if x1 > w - margin:
                    dx = (margin - x1)
                    c.move(dot, dx, 0)

        try:
            self.after(120, self._animate_packet_trace)
        except tk.TclError:
            pass

    # === MISSION SUMMARY OVERLAY (SIM ONLY) ===

    def _show_mission_summary(
        self,
        *,
        net: str,
        crypto: str,
        receiver: str,
        amount: float,
        block_number: int,
        txn_id: str,
    ) -> None:
        """Display a small, cinematic-style mission summary window.

        Purely simulated; does not reflect real chain activity.
        """

        try:
            overlay = tk.Toplevel(self)
        except tk.TclError:
            return

        overlay.title("Mission Debrief — No Real Funds")
        overlay.configure(bg=self.bg_primary)
        overlay.geometry("520x280")
        overlay.resizable(False, False)

        frame = ttk.Frame(overlay, style="PhantomRoot.TFrame")
        frame.pack(fill=tk.BOTH, expand=True, padx=18, pady=16)

        clear_badge = ttk.Label(
            frame,
            text="SEQUENCE CLEAR",
            style="PhantomTitle.TLabel",
        )
        clear_badge.pack(anchor="center", pady=(0, 4))

        title = ttk.Label(
            frame,
            text="MISSION COMPLETE — LEDGER SCENARIO (SIM)",
            style="PhantomSmall.TLabel",
        )
        title.pack(anchor="w", pady=(0, 4))

        subtitle = ttk.Label(
            frame,
            text="This panel is cinematic only. No funds moved.",
            style="PhantomSmall.TLabel",
        )
        subtitle.pack(anchor="w", pady=(0, 10))

        # Mission rating (purely cosmetic)
        rating = random.choice(["STEALTHY", "NOISY", "CLEAN PASS", "HIGH LATENCY"])
        rating_label = ttk.Label(
            frame,
            text=f"MISSION RATING: {rating}",
            style="PhantomWarn.TLabel",
        )
        rating_label.pack(anchor="w", pady=(0, 8))

        body = ttk.Frame(frame, style="Phantom.TFrame")
        body.pack(fill=tk.BOTH, expand=True)

        rows = [
            ("NETWORK", net),
            ("ASSET", crypto),
            ("TARGET", receiver[:32] + ("…" if len(receiver) > 32 else "")),
            ("AMOUNT", f"${amount:,.2f} {crypto}"),
            ("BLOCK (sim)", f"#{block_number:,}"),
            ("TX HASH (fake)", txn_id[:24] + "…"),
        ]

        for label, value in rows:
            row = ttk.Frame(body, style="Phantom.TFrame")
            row.pack(fill=tk.X, pady=1)
            ttk.Label(row, text=f"{label}:", style="PhantomSmall.TLabel").pack(
                side=tk.LEFT
            )
            ttk.Label(row, text=value, style="Phantom.TLabel").pack(
                side=tk.RIGHT
            )

        footer = ttk.Label(
            frame,
            text="All sequences above are rendered offline. Use for demos and education only.",
            style="PhantomSmall.TLabel",
            wraplength=460,
            justify=tk.LEFT,
        )
        footer.pack(anchor="w", pady=(10, 8))

        btn = ttk.Button(
            frame,
            text="ACKNOWLEDGE",
            style="Phantom.TButton",
            command=overlay.destroy,
        )
        btn.pack(anchor="e")

        overlay.transient(self)
        overlay.grab_set()


def main():
    app = PhantomUSDTFlashUI()
    app.mainloop()

if __name__ == "__main__":
    main()
