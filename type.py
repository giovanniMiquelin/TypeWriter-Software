import random
import threading
import time
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk
from pynput import keyboard
from pynput.keyboard import Controller, Key

# Nearby QWERTY keys for realistic typos
QWERTY_NEIGHBORS = {
    "a": "qwsz",
    "b": "vghn",
    "c": "xdfv",
    "d": "serfcx",
    "e": "wsdr",
    "f": "drtgvc",
    "g": "ftyhbv",
    "h": "gyujnb",
    "i": "ujko",
    "j": "huikmn",
    "k": "jiolm",
    "l": "kop",
    "m": "njk",
    "n": "bhjm",
    "o": "iklp",
    "p": "ol",
    "q": "wa",
    "r": "edft",
    "s": "awedxz",
    "t": "rfgy",
    "u": "yhji",
    "v": "cfgb",
    "w": "qase",
    "x": "zsdc",
    "y": "tghu",
    "z": "asx",
}


class AutoTyperApp:

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Humanized Auto-Typer")
        self.root.geometry("640x580")
        self.root.resizable(True, True)

        self.kb = Controller()
        self.is_typing = False
        self.stop_event = threading.Event()

        self._build_ui()
        self._start_hotkey_listener()

    def _build_ui(self):
        pad = {"padx": 10, "pady": 5}

        # --- Text Input Section ---
        tk.Label(
            self.root,
            text="Text to Type (any length):",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w", **pad)

        self.text_area = scrolledtext.ScrolledText(
            self.root, wrap=tk.WORD, height=14, font=("Consolas", 10)
        )
        self.text_area.pack(fill="both", expand=True, padx=10, pady=(0, 8))

        # --- Settings Grid ---
        settings_frame = ttk.LabelFrame(
            self.root, text="Typing & Break Settings"
        )
        settings_frame.pack(fill="x", padx=10, pady=5)

        # Row 0: WPM & Jitter
        ttk.Label(settings_frame, text="Speed (WPM):").grid(
            row=0, column=0, sticky="w", **pad
        )
        self.wpm_var = tk.StringVar(value="65")
        ttk.Entry(settings_frame, textvariable=self.wpm_var, width=8).grid(
            row=0, column=1, sticky="w", **pad
        )

        ttk.Label(settings_frame, text="Speed Jitter (0.0–0.8):").grid(
            row=0, column=2, sticky="w", **pad
        )
        self.jitter_var = tk.StringVar(value="0.30")
        ttk.Entry(settings_frame, textvariable=self.jitter_var, width=8).grid(
            row=0, column=3, sticky="w", **pad
        )

        # Row 1: Typo Rate & Start Delay
        ttk.Label(settings_frame, text="Typo Chance (%):").grid(
            row=1, column=0, sticky="w", **pad
        )
        self.typo_var = tk.StringVar(value="2.5")
        ttk.Entry(settings_frame, textvariable=self.typo_var, width=8).grid(
            row=1, column=1, sticky="w", **pad
        )

        ttk.Label(settings_frame, text="Start Delay (sec):").grid(
            row=1, column=2, sticky="w", **pad
        )
        self.delay_var = tk.StringVar(value="5")
        ttk.Entry(settings_frame, textvariable=self.delay_var, width=8).grid(
            row=1, column=3, sticky="w", **pad
        )

        # Row 2: Break Interval & Random Break Duration
        ttk.Label(settings_frame, text="Pause Every (min):").grid(
            row=2, column=0, sticky="w", **pad
        )
        self.break_every_var = tk.StringVar(value="30")
        ttk.Entry(
            settings_frame, textvariable=self.break_every_var, width=8
        ).grid(row=2, column=1, sticky="w", **pad)

        ttk.Label(settings_frame, text="Pause Duration (min):").grid(
            row=2, column=2, sticky="w", **pad
        )
        break_range_frame = ttk.Frame(settings_frame)
        break_range_frame.grid(row=2, column=3, sticky="w", **pad)

        self.break_min_var = tk.StringVar(value="5")
        self.break_max_var = tk.StringVar(value="10")
        ttk.Entry(
            break_range_frame, textvariable=self.break_min_var, width=4
        ).pack(side="left")
        ttk.Label(break_range_frame, text=" to ").pack(side="left")
        ttk.Entry(
            break_range_frame, textvariable=self.break_max_var, width=4
        ).pack(side="left")

        # --- Controls & Status ---
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill="x", padx=10, pady=8)

        self.start_btn = ttk.Button(
            btn_frame, text="▶ Start (F8)", command=self.toggle_typing
        )
        self.start_btn.pack(side="left", padx=(0, 8))

        self.stop_btn = ttk.Button(
            btn_frame,
            text="■ Stop (F8)",
            command=self.stop_typing,
            state="disabled",
        )
        self.stop_btn.pack(side="left")

        ttk.Label(
            btn_frame,
            text="Global Hotkey: Press F8 anytime to Start/Stop",
            foreground="#555",
        ).pack(side="right")

        self.status_var = tk.StringVar(
            value="Ready. Paste text and click Start or press F8."
        )
        status_bar = ttk.Label(
            self.root,
            textvariable=self.status_var,
            relief="sunken",
            anchor="w",
            padding=(8, 4),
        )
        status_bar.pack(fill="x", side="bottom")

    def _start_hotkey_listener(self):
        """Listens globally for F8 to start or abort typing from any window."""

        def on_press(key):
            if key == keyboard.Key.f8:
                self.root.after(0, self.toggle_typing)

        listener = keyboard.Listener(on_press=on_press, daemon=True)
        listener.start()

    def set_status(self, text: str):
        self.root.after(0, lambda: self.status_var.set(text))

    def toggle_typing(self):
        if self.is_typing:
            self.stop_typing()
        else:
            self.start_typing()

    def start_typing(self):
        text = self.text_area.get("1.0", "end-1c")
        if not text.strip():
            messagebox.showwarning(
                "Empty Text", "Please enter or paste some text first."
            )
            return

        try:
            config = {
                "wpm": max(1.0, float(self.wpm_var.get())),
                "jitter": max(0.0, min(0.95, float(self.jitter_var.get()))),
                "typo_prob": max(0.0, min(50.0, float(self.typo_var.get())))
                / 100.0,
                "start_delay": max(0, int(self.delay_var.get())),
                "break_every_sec": max(0.0, float(self.break_every_var.get()))
                * 60.0,
                "break_min_sec": max(0.0, float(self.break_min_var.get()))
                * 60.0,
                "break_max_sec": max(0.0, float(self.break_max_var.get()))
                * 60.0,
            }
            if config["break_max_sec"] < config["break_min_sec"]:
                config["break_max_sec"] = config["break_min_sec"]
        except ValueError:
            messagebox.showerror(
                "Invalid Settings",
                "Please ensure all settings contain valid numbers.",
            )
            return

        self.is_typing = True
        self.stop_event.clear()
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")

        thread = threading.Thread(
            target=self._typing_worker, args=(text, config), daemon=True
        )
        thread.start()

    def stop_typing(self):
        if self.is_typing:
            self.stop_event.set()
            self.set_status("Stopping...")

    def _reset_ui_after_run(self, final_message: str):
        def reset():
            self.is_typing = False
            self.start_btn.config(state="normal")
            self.stop_btn.config(state="disabled")
            self.status_var.set(final_message)

        self.root.after(0, reset)

    def _interruptible_sleep(self, seconds: float) -> bool:
        """Sleeps in small increments so Stop/F8 responds immediately. Returns False if stopped."""
        end_time = time.monotonic() + seconds
        while time.monotonic() < end_time:
            if self.stop_event.is_set():
                return False
            time.sleep(min(0.05, end_time - time.monotonic()))
        return True

    def _simulate_typo(self, intended_char: str, base_delay: float) -> bool:
        """Types a nearby wrong key, pauses briefly, backspaces, and types the right key."""
        lower = intended_char.lower()
        if lower not in QWERTY_NEIGHBORS:
            return True

        wrong_char = random.choice(QWERTY_NEIGHBORS[lower])
        if intended_char.isupper():
            wrong_char = wrong_char.upper()

        # Type wrong character
        self.kb.type(wrong_char)

        # Human reaction delay before noticing the mistake
        if not self._interruptible_sleep(
            base_delay * random.uniform(1.8, 3.5)
        ):
            return False

        # Hit Backspace
        self.kb.press(Key.backspace)
        self.kb.release(Key.backspace)

        if not self._interruptible_sleep(
            base_delay * random.uniform(1.0, 2.0)
        ):
            return False

        return True

    def _typing_worker(self, text: str, cfg: dict):
        # 1. Countdown before starting
        for sec in range(cfg["start_delay"], 0, -1):
            if self.stop_event.is_set():
                self._reset_ui_after_run("Cancelled before starting.")
                return
            self.set_status(
                f"Click target window! Starting in {sec}s... (Press F8 to cancel)"
            )
            if not self._interruptible_sleep(1.0):
                self._reset_ui_after_run("Cancelled before starting.")
                return

        chars_per_sec = (cfg["wpm"] * 5.0) / 60.0
        base_delay = 1.0 / chars_per_sec
        total_chars = len(text)
        active_typing_sec = 0.0
        last_tick = time.monotonic()

        # 2. Main typing loop
        for idx, char in enumerate(text):
            if self.stop_event.is_set():
                self._reset_ui_after_run(
                    f"Stopped by user at {idx}/{total_chars} characters."
                )
                return

            # Track active typing duration for the scheduled break timer
            now = time.monotonic()
            active_typing_sec += now - last_tick
            last_tick = now

            if (
                cfg["break_every_sec"] > 0
                and active_typing_sec >= cfg["break_every_sec"]
            ):
                pause_duration = random.uniform(
                    cfg["break_min_sec"], cfg["break_max_sec"]
                )
                pause_end = time.monotonic() + pause_duration

                while time.monotonic() < pause_end:
                    if self.stop_event.is_set():
                        self._reset_ui_after_run(
                            f"Stopped during break at {idx}/{total_chars} characters."
                        )
                        return
                    rem = int(pause_end - time.monotonic())
                    mins, secs = divmod(rem, 60)
                    self.set_status(
                        f"Scheduled break: resuming in {mins:02d}:{secs:02d} (Press F8 to stop)"
                    )
                    time.sleep(0.25)

                # Reset work timer after break finishes
                active_typing_sec = 0.0
                last_tick = time.monotonic()

            # Update progress every 15 characters to keep UI responsive
            if idx % 15 == 0:
                pct = int((idx / total_chars) * 100)
                self.set_status(
                    f"Typing... {pct}% ({idx}/{total_chars} chars) — Press F8 to stop"
                )

            # Handle Newlines
            if char == "\n":
                self.kb.press(Key.enter)
                self.kb.release(Key.enter)
                if not self._interruptible_sleep(
                    base_delay * random.uniform(2.0, 4.0)
                ):
                    self._reset_ui_after_run(
                        f"Stopped by user at {idx}/{total_chars} characters."
                    )
                    return
                continue

            # Occasional Simulated Typo on letters
            if (
                char.isalpha()
                and cfg["typo_prob"] > 0
                and random.random() < cfg["typo_prob"]
            ):
                if not self._simulate_typo(char, base_delay):
                    self._reset_ui_after_run(
                        f"Stopped by user at {idx}/{total_chars} characters."
                    )
                    return

            # Type the intended character
            self.kb.type(char)

            # Calculate natural delay
            delay = base_delay * random.uniform(
                1.0 - cfg["jitter"], 1.0 + cfg["jitter"]
            )
            if char in ".!?":
                delay += random.uniform(0.25, 0.55)
            elif char in ",;:":
                delay += random.uniform(0.10, 0.25)
            elif char == " ":
                delay *= random.uniform(1.0, 1.35)

            if not self._interruptible_sleep(delay):
                self._reset_ui_after_run(
                    f"Stopped by user at {idx}/{total_chars} characters."
                )
                return

        self._reset_ui_after_run(f"Finished typing {total_chars} characters!")


if __name__ == "__main__":
    root = tk.Tk()
    app = AutoTyperApp(root)
    root.mainloop()