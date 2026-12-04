import json
import os
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

import numpy as np
import sounddevice as sd
from scipy.signal import butter, sosfilt

APP_TITLE = "SWEXY VOICE"
SAMPLE_RATE = 48000
BLOCK_SIZE = 512
PRESET_FILE = os.path.join(os.getenv("APPDATA", os.path.expanduser("~")), "SWEXY", "presets.json")
DEFAULTS = {"bass": 78, "warmth": 62, "clarity": 72, "gain": 48, "compress": 55, "output": 65}

class Swexy:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("820x700")
        self.root.minsize(760, 650)
        self.root.configure(bg="#101014")
        self.values = DEFAULTS.copy()
        self.values_lock = threading_lock = __import__("threading").Lock()
        self.stream = None
        self.effects_enabled = True
        self.presets = {}
        self.input_devices, self.output_devices = {}, {}
        self.latest_peak = 0.0
        self.low_sos = butter(2, 170, btype="lowpass", fs=SAMPLE_RATE, output="sos")
        self.high_sos = butter(2, 3200, btype="highpass", fs=SAMPLE_RATE, output="sos")
        self.filter_state = None
        self._style()
        self._build()
        self.refresh_devices()
        self.load_presets()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(100, self.poll_meter)

    def _style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground="#20202b", background="#292933",
                        foreground="#ffffff", arrowcolor="#ffffff")
        style.configure("TButton", background="#292933", foreground="#ffffff", padding=7, borderwidth=0)
        style.map("TButton", background=[("active", "#45455a")])
        style.configure("Horizontal.TScale", background="#17171d", troughcolor="#343440")

    def label(self, parent, text, size=10, color="#ddddE8", bold=False):
        return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=color,
                        font=("Segoe UI", size, "bold" if bold else "normal"))

    def _build(self):
        header = tk.Frame(self.root, bg="#101014")
        header.pack(fill="x", padx=24, pady=(20, 8))
        self.label(header, "SWEXY", 27, "#ffffff", True).pack(anchor="w")
        self.label(header, "DEEP VOICE STUDIO  /  REAL-TIME AUDIO", 9, "#9292a3").pack(anchor="w")
        self.status = tk.Label(self.root, text="●  STOPPED", bg="#101014", fg="#ff6b75",
                               font=("Segoe UI", 10, "bold"))
        self.status.pack(anchor="w", padx=26, pady=(8, 10))

        devices = tk.LabelFrame(self.root, text="  AUDIO ROUTING  ", bg="#17171d",
                                fg="#b8b8c8", bd=0, font=("Segoe UI", 9, "bold"))
        devices.pack(fill="x", padx=22, pady=7)
        self.input_var, self.output_var = tk.StringVar(), tk.StringVar()
        self.label(devices, "Real microphone", 9).grid(row=0, column=0, sticky="w", padx=14, pady=7)
        self.input_combo = ttk.Combobox(devices, textvariable=self.input_var, state="readonly", width=65)
        self.input_combo.grid(row=0, column=1, sticky="ew", padx=10, pady=7)
        self.label(devices, "Virtual cable output", 9).grid(row=1, column=0, sticky="w", padx=14, pady=7)
        self.output_combo = ttk.Combobox(devices, textvariable=self.output_var, state="readonly", width=65)
        self.output_combo.grid(row=1, column=1, sticky="ew", padx=10, pady=7)
        ttk.Button(devices, text="Refresh", command=self.refresh_devices).grid(row=2, column=1, sticky="e", padx=10, pady=(0, 9))
        devices.columnconfigure(1, weight=1)

        body = tk.Frame(self.root, bg="#17171d")
        body.pack(fill="both", expand=True, padx=22, pady=8)
        self.label(body, "VOICE SHAPING", 11, "#ffffff", True).pack(anchor="w", padx=18, pady=(15, 2))
        self.label(body, "Deep low end with clear, understandable speech.", 9, "#9292a3").pack(anchor="w", padx=18, pady=(0, 9))
        self.meter = tk.Canvas(body, height=48, bg="#191923", highlightthickness=0)
        self.meter.pack(fill="x", padx=18, pady=(0, 8))
        self.meter_text = self.meter.create_text(10, 10, anchor="nw", text="MIC MONITOR  •  waiting", fill="#aaa6bb", font=("Segoe UI", 8))
        self.meter_bars = []
        for i in range(48):
            x = 12 + i * 15
            self.meter_bars.append(self.meter.create_rectangle(x, 43, x + 8, 43, fill="#9574f5", outline=""))

        self.slider_labels = {}
        self.scales = {}
        specs = [
            ("bass", "BASS BOOST", "Deep low-frequency emphasis"),
            ("warmth", "WARMTH", "Adds body and fullness"),
            ("clarity", "CLARITY", "Keeps words intelligible"),
            ("gain", "MIC GAIN", "Input level before processing"),
            ("compress", "COMPRESSION", "Controls peaks and evens out speech"),
            ("output", "OUTPUT LEVEL", "Processed microphone level"),
        ]
        for key, title, hint in specs:
            row = tk.Frame(body, bg="#17171d")
            row.pack(fill="x", padx=18, pady=3)
            top = tk.Frame(row, bg="#17171d")
            top.pack(fill="x")
            self.label(top, title, 9, "#e8e8f0", True).pack(side="left")
            val = tk.Label(top, text=f"{self.values[key]}%", bg="#17171d", fg="#b9a3ff",
                           font=("Segoe UI", 9, "bold"))
            val.pack(side="right")
            self.slider_labels[key] = val
            self.label(row, hint, 8, "#858596").pack(anchor="w")
            scale = ttk.Scale(row, from_=0, to=100, orient="horizontal",
                              command=lambda v, k=key: self.set_value(k, v))
            scale.set(self.values[key])
            scale.pack(fill="x", pady=(1, 0))
            self.scales[key] = scale

        footer = tk.Frame(self.root, bg="#101014")
        footer.pack(fill="x", padx=22, pady=(9, 6))
        tk.Button(footer, text="▶  START SWEXY", command=self.start, bg="#8062e8",
                  fg="white", activebackground="#957cf0", activeforeground="white",
                  font=("Segoe UI", 10, "bold"), bd=0, padx=18, pady=11).pack(side="left")
        tk.Button(footer, text="■  STOP", command=self.stop, bg="#292933", fg="white",
                  activebackground="#45455a", bd=0, font=("Segoe UI", 10, "bold"),
                  padx=18, pady=11).pack(side="left", padx=7)
        self.fx_button = tk.Button(footer, text="FX: ON", command=self.toggle_effects, bg="#276b4b", fg="white",
                                   activebackground="#34865f", bd=0, font=("Segoe UI", 10, "bold"),
                                   padx=18, pady=11)
        self.fx_button.pack(side="left", padx=7)
        self.preset_var = tk.StringVar(value="Choose profile")
        self.preset_combo = ttk.Combobox(footer, textvariable=self.preset_var, state="readonly", width=17)
        self.preset_combo.pack(side="left", padx=(10, 4))
        ttk.Button(footer, text="Load", command=self.apply_preset).pack(side="left", padx=3)
        ttk.Button(footer, text="Save", command=self.save_preset).pack(side="left", padx=3)
        self.label(self.root, "Select the virtual cable as microphone in Discord and your games. Headphones recommended.",
                   8, "#9292a3").pack(anchor="w", padx=24, pady=(0, 12))

    def set_value(self, key, raw):
        value = int(float(raw))
        with self.values_lock:
            self.values[key] = value
        self.slider_labels[key].config(text=f"{value}%")

    def refresh_devices(self):
        try:
            devices = sd.query_devices()
            self.input_devices, self.output_devices = {}, {}
            for index, device in enumerate(devices):
                name = f"{index}: {device['name']}"
                if device["max_input_channels"] > 0:
                    self.input_devices[name] = index
                if device["max_output_channels"] > 0:
                    self.output_devices[name] = index
            self.input_combo["values"] = list(self.input_devices)
            self.output_combo["values"] = list(self.output_devices)
            if self.input_devices and self.input_var.get() not in self.input_devices:
                self.input_var.set(next(iter(self.input_devices)))
            if self.output_devices and self.output_var.get() not in self.output_devices:
                # Prefer VB-CABLE automatically so processed sound reaches voice apps.
                cable = next((n for n in self.output_devices if "cable input" in n.lower() or "vb-audio" in n.lower()), None)
                self.output_var.set(cable or next(iter(self.output_devices)))
        except Exception as exc:
            messagebox.showerror("Audio devices", str(exc))

    def audio_callback(self, indata, outdata, frames, time_info, status):
        x = indata[:, 0].astype(np.float32, copy=True)
        with self.values_lock:
            p = self.values.copy()
        if not self.effects_enabled:
            y = x * (p["output"] / 65.0)
            self.latest_peak = float(np.max(np.abs(y))) if y.size else 0.0
            outdata[:, 0] = np.clip(y, -0.98, 0.98)
            return
        if self.filter_state is None:
            self.filter_state = {
                "low": np.zeros((self.low_sos.shape[0], 2), dtype=np.float64),
                "high": np.zeros((self.high_sos.shape[0], 2), dtype=np.float64),
            }
        low, self.filter_state["low"] = sosfilt(self.low_sos, x, zi=self.filter_state["low"])
        high, self.filter_state["high"] = sosfilt(self.high_sos, x, zi=self.filter_state["high"])
        mid = x - low - high
        y = x + low * (p["bass"] / 100.0 * 2.1)
        y += mid * (p["warmth"] / 100.0 * 0.9)
        y += high * (p["clarity"] / 100.0 * 0.45)
        y *= 0.25 + (p["gain"] / 100.0) * 1.5
        drive = 1.0 + (p["compress"] / 100.0) * 3.0
        y = np.tanh(y * drive) / np.tanh(drive)
        y *= p["output"] / 65.0
        self.latest_peak = float(np.max(np.abs(y))) if y.size else 0.0
        outdata[:, 0] = np.clip(y, -0.98, 0.98)

    def poll_meter(self):
        if not self.root.winfo_exists():
            return
        level = min(self.latest_peak, 1.0)
        self.meter.itemconfigure(self.meter_text, text=f"MIC MONITOR  •  peak {level:.2f}")
        active = int(level * 48)
        for i, bar in enumerate(self.meter_bars):
            h = 3 if i >= active else 7 + int(28 * level)
            x1, y1, x2, y2 = self.meter.coords(bar)
            self.meter.coords(bar, x1, 43 - h, x2, 43)
        self.root.after(100, self.poll_meter)

    def toggle_effects(self):
        self.effects_enabled = not self.effects_enabled
        if self.effects_enabled:
            self.fx_button.config(text="FX: ON", bg="#276b4b")
        else:
            self.fx_button.config(text="FX: OFF", bg="#7a3942")

    def start(self):
        if self.stream is not None:
            return
        input_name, output_name = self.input_var.get(), self.output_var.get()
        if input_name not in self.input_devices or output_name not in self.output_devices:
            messagebox.showwarning("SWEXY", "Choose a microphone and a virtual-cable playback device.")
            return
        try:
            self.filter_state = None
            self.stream = sd.Stream(device=(self.input_devices[input_name], self.output_devices[output_name]),
                                    channels=(1, 1), samplerate=SAMPLE_RATE, blocksize=BLOCK_SIZE,
                                    dtype="float32", callback=self.audio_callback)
            self.stream.start()
            self.status.config(text="●  RUNNING  •  FX " + ("ON" if self.effects_enabled else "OFF"), fg="#65e6a1")
        except Exception as exc:
            self.stream = None
            messagebox.showerror("Could not start SWEXY",
                f"{exc}\n\nCheck device selection and ensure the virtual cable is installed. Both devices need a compatible 48 kHz stream.")

    def stop(self):
        stream, self.stream = self.stream, None
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:
                pass
        self.status.config(text="●  STOPPED", fg="#ff6b75")

    def load_presets(self):
        try:
            with open(PRESET_FILE, "r", encoding="utf-8") as handle:
                self.presets = json.load(handle)
        except (OSError, ValueError):
            self.presets = {}
        self.preset_combo["values"] = list(self.presets)

    def save_preset(self):
        name = simpledialog.askstring("Save profile", "Profile name:")
        if not name:
            return
        with self.values_lock:
            self.presets[name] = self.values.copy()
        os.makedirs(os.path.dirname(PRESET_FILE), exist_ok=True)
        with open(PRESET_FILE, "w", encoding="utf-8") as handle:
            json.dump(self.presets, handle, indent=2)
        self.preset_combo["values"] = list(self.presets)
        self.preset_var.set(name)

    def apply_preset(self):
        name = self.preset_var.get()
        if name not in self.presets:
            return
        values = self.presets[name]
        with self.values_lock:
            self.values.update(values)
        for key, value in values.items():
            if key in self.slider_labels:
                self.slider_labels[key].config(text=f"{value}%")
                self.scales[key].set(value)

    def close(self):
        self.stop()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = Swexy(root)
    root.mainloop()
