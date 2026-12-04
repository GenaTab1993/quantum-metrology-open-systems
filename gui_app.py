# Copyright (c) 2026 Genady Tabachnik
# SPDX-License-Identifier: Apache-2.0
# Repository: https://github.com/GenaTab1993/quantum-metrology-open-systems

import os
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np


MODULES = [
    ("127-Qubit Thermal Drift (FakeBrisbane)", "thermal_bell_metrology.py"),
    ("Local vs. Collective Dephasing (DFS)", "correlated_vs_local_qfi.py"),
    ("Neural Phase Compensator (PyTorch)", "neural_phase_compensator.py"),
    ("Live Optical Bench Digital Twin", "virtual_optical_bench_twin.py"),
    ("Schrödinger vs. Heisenberg Profiler", "picture_performance_profiler.py"),
    ("Symbolic Consistency Check (SymPy)", "logical_consistency_check.py"),
]


class QuantumMetrologyStudioApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Quantum Metrology & Optical Control Studio v1.0")
        self.geometry("1220x760")
        self.configure(bg="#12161f")
        self.minsize(1050, 680)

        self._setup_styles()
        self._build_layout()
        self.run_advisor_analysis()

    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#12161f")
        style.configure("Card.TFrame", background="#1b2230", relief="flat")
        style.configure("TLabel", background="#1b2230", foreground="#e6edf3", font=("Segoe UI", 10))
        style.configure("Header.TLabel", background="#12161f", foreground="#58a6ff", font=("Segoe UI", 15, "bold"))
        style.configure("Sub.TLabel", background="#12161f", foreground="#8b949e", font=("Segoe UI", 9))
        style.configure("CardTitle.TLabel", background="#1b2230", foreground="#79c0ff", font=("Segoe UI", 11, "bold"))

    def _build_layout(self):
        header = ttk.Frame(self)
        header.pack(fill="x", padx=16, pady=(12, 8))
        ttk.Label(header, text="QUANTUM METROLOGY & OPTICAL CONTROL STUDIO", style="Header.TLabel").pack(side="left")
        self.status_var = tk.StringVar(value="Status: Ready")
        ttk.Label(header, textvariable=self.status_var, style="Sub.TLabel").pack(side="right", pady=6)

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        sidebar = ttk.Frame(body, style="Card.TFrame", width=275)
        sidebar.pack(side="left", fill="y", padx=(0, 12))
        sidebar.pack_propagate(False)

        ttk.Label(sidebar, text="SIMULATION MODULES", style="CardTitle.TLabel").pack(anchor="w", padx=14, pady=(14, 4))
        ttk.Label(sidebar, text="Launch standalone benchmarks & digital twin:", foreground="#8b949e").pack(anchor="w", padx=14, pady=(0, 10))

        for title, script in MODULES:
            btn = tk.Button(
                sidebar,
                text=f"▶  {title}",
                anchor="w",
                bg="#212938",
                fg="#e6edf3",
                activebackground="#2f81f7",
                activeforeground="white",
                relief="flat",
                font=("Segoe UI", 9, "bold"),
                padx=10,
                pady=8,
                cursor="hand2",
                command=lambda s=script, t=title: self.launch_external_module(s, t),
            )
            btn.pack(fill="x", padx=12, pady=4)

        tk.Frame(sidebar, height=1, bg="#30363d").pack(fill="x", padx=12, pady=14)
        ttk.Label(sidebar, text="DEVELOPER", style="CardTitle.TLabel").pack(anchor="w", padx=14, pady=(0, 2))
        ttk.Label(sidebar, text="Genady Tabachnik\nOpen Quantum Systems & Optics", foreground="#8b949e", font=("Segoe UI", 9)).pack(anchor="w", padx=14)

        workspace = ttk.Frame(body)
        workspace.pack(side="left", fill="both", expand=True)

        input_card = ttk.Frame(workspace, style="Card.TFrame")
        input_card.pack(fill="x", pady=(0, 12))

        ttk.Label(input_card, text="INTERACTIVE ENGINEERING ARCHITECTURE ADVISOR", style="CardTitle.TLabel").grid(
            row=0, column=0, columnspan=6, sticky="w", padx=14, pady=(10, 8)
        )

        self.entries = {}
        fields = [
            ("sys_name", "System Name:", "Custom Optical QKD Link", 0, 0),
            ("fiber_km", "Fiber Length L (km):", "2.0", 0, 2),
            ("drift_c_min", "Drift |dT/dt| (°C/min):", "0.0605", 0, 4),
            ("noise_corr", "Noise Correlation η (0..1):", "0.92", 1, 0),
            ("hw_vis", "Hardware Visibility V (0..1):", "0.94", 1, 2),
            ("sample_hz", "Sample Rate f_s (Hz):", "4.0", 1, 4),
            ("t_int_min", "Integration Window t (min):", "5.0", 2, 0),
        ]

        for key, label_text, default_val, r_idx, c_idx in fields:
            ttk.Label(input_card, text=label_text).grid(row=r_idx + 1, column=c_idx, sticky="w", padx=(14, 4), pady=5)
            ent = tk.Entry(
                input_card,
                bg="#0d1117",
                fg="#f0f6fc",
                insertbackground="white",
                relief="flat",
                font=("Consolas", 10),
                width=18 if key == "sys_name" else 11,
            )
            ent.insert(0, default_val)
            ent.grid(row=r_idx + 1, column=c_idx + 1, sticky="w", padx=(0, 10), pady=5)
            self.entries[key] = ent

        run_btn = tk.Button(
            input_card,
            text="⚡ EVALUATE ARCHITECTURE & UPDATE PLOT",
            bg="#238636",
            fg="white",
            activebackground="#2ea043",
            activeforeground="white",
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            padx=16,
            pady=6,
            cursor="hand2",
            command=self.run_advisor_analysis,
        )
        run_btn.grid(row=3, column=2, columnspan=4, sticky="e", padx=14, pady=(6, 12))

        bottom_split = ttk.Frame(workspace)
        bottom_split.pack(fill="both", expand=True)

        report_card = ttk.Frame(bottom_split, style="Card.TFrame", width=360)
        report_card.pack(side="left", fill="y", padx=(0, 12))
        report_card.pack_propagate(False)

        ttk.Label(report_card, text="RECOMMENDATION & METRICS", style="CardTitle.TLabel").pack(anchor="w", padx=12, pady=(10, 6))
        self.report_box = tk.Text(
            report_card,
            bg="#0d1117",
            fg="#c9d1d9",
            relief="flat",
            font=("Consolas", 10),
            wrap="word",
            padx=10,
            pady=10,
        )
        self.report_box.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        plot_card = ttk.Frame(bottom_split, style="Card.TFrame")
        plot_card.pack(side="left", fill="both", expand=True)

        self.fig, self.ax = plt.subplots(figsize=(6.4, 4.5), dpi=105)
        self.fig.patch.set_facecolor("#1b2230")
        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_card)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=8)

    def launch_external_module(self, script_name: str, title: str):
        import runpy, contextlib, time, warnings
        import matplotlib.animation as mpl_anim

        base_dirs = [os.path.dirname(os.path.abspath(__file__))]
        if getattr(sys, "frozen", False):
            base_dirs.insert(0, sys._MEIPASS)
            base_dirs.insert(0, os.path.dirname(sys.executable))

        target = None
        for d in base_dirs:
            for sub in ("", "src", "verification"):
                cand = os.path.join(d, sub, script_name) if sub else os.path.join(d, script_name)
                if os.path.exists(cand):
                    target = cand
                    break
            if target:
                break

        if not target:
            messagebox.showerror("Module Not Found", f"Could not find '{script_name}'.")
            return

        self.status_var.set(f"Status: Running {title}... (Please wait)")
        self.report_box.delete("1.0", "end")
        self.report_box.insert("1.0", f"RUNNING MODULE:\n>> {title}\nFile: {script_name}\n" + "-" * 36 + "\nExecuting simulation...\n")

        class LiveStream:
            def __init__(self, app_ref):
                self.app = app_ref
            def write(self, msg):
                if msg and "UserWarning" not in msg and "Matplotlib GUI" not in msg and "Animation was deleted" not in msg:
                    self.app.after(0, lambda m=msg: (self.app.report_box.insert("end", m), self.app.report_box.see("end")))
            def flush(self):
                pass

        def worker():
            start_ts = time.time()
            orig_show = plt.show
            orig_anim_cls = mpl_anim.FuncAnimation
            captured_anims = []

            def hooked_anim(*args, **kwargs):
                obj = orig_anim_cls(*args, **kwargs)
                captured_anims.append(obj)
                return obj

            plt.show = lambda *args, **kwargs: None
            mpl_anim.FuncAnimation = hooked_anim
            err_msg = ""

            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    stream = LiveStream(self)
                    with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
                        runpy.run_path(target, run_name="__main__")
            except Exception as exc:
                err_msg = f"\n[ERROR] {exc}\n"
            finally:
                plt.show = orig_show
                mpl_anim.FuncAnimation = orig_anim_cls

            newest_png = None
            for fname in os.listdir("."):
                if fname.lower().endswith(".png") and os.path.getmtime(fname) >= start_ts - 1.0:
                    newest_png = os.path.abspath(fname)

            def finish_ui():
                if err_msg:
                    self.report_box.insert("end", err_msg)
                self.report_box.insert("end", "\n[DONE] Simulation completed.\n")
                self.report_box.see("end")
                self.status_var.set(f"Status: Finished {title}")

                if captured_anims:
                    anim_obj = captured_anims[-1]
                    win = tk.Toplevel(self)
                    win.title(f"Live Simulation: {title}")
                    win.geometry("1080x700")
                    win.configure(bg="#12161f")
                    fig_anim = anim_obj._fig
                    canvas_anim = FigureCanvasTkAgg(fig_anim, master=win)
                    canvas_anim.get_tk_widget().pack(fill="both", expand=True)

                    def on_save_key(event):
                        if getattr(event, "char", "").lower() == "s":
                            fig_anim.savefig("hybrid_optical_bench_lock.png", dpi=140)
                            self.report_box.insert("end", "\nSaved live snapshot to: hybrid_optical_bench_lock.png\n")
                            self.report_box.see("end")

                    win.bind("<Key>", on_save_key)
                    win.focus_force()

                    frame_counter = {"i": 0}
                    def step_animation():
                        if not win.winfo_exists():
                            return
                        try:
                            anim_obj._func(frame_counter["i"])
                            frame_counter["i"] += 1
                            canvas_anim.draw_idle()
                        except Exception:
                            return
                        win.update_idletasks()
                        win.after(140, step_animation)

                    step_animation()

                elif newest_png and os.path.exists(newest_png):
                    os.startfile(newest_png)

            self.after(0, finish_ui)

        threading.Thread(target=worker, daemon=True).start()

    def run_advisor_analysis(self):
        try:
            sys_name = self.entries.get("sys_name").get().strip() or "Custom Optical Link"
            fiber_km = float(self.entries.get("fiber_km").get())
            drift_c_min = float(self.entries.get("drift_c_min").get())
            noise_corr = float(np.clip(float(self.entries.get("noise_corr").get()), 0.0, 1.0))
            hw_vis = float(np.clip(float(self.entries.get("hw_vis").get()), 0.01, 1.0))
            sample_hz = max(0.1, float(self.entries.get("sample_hz").get()))
            t_int_min = max(0.1, float(self.entries.get("t_int_min").get()))
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter valid numeric values for all physical parameters.")
            return

        num_qubits = 2
        phase_sens = 5.2
        dphi_dt_sec = (abs(drift_c_min) / 60.0) * phase_sens * fiber_km
        step_rad = dphi_dt_sec / sample_hz
        gamma_t = 3.8 * abs(drift_c_min) * fiber_km * t_int_min

        qfi_sql = float(num_qubits)
        qfi_ideal = float(num_qubits ** 2) * (hw_vis ** 2)
        qfi_unprotected = qfi_ideal * np.exp(-4.0 * gamma_t)
        qfi_dfs = qfi_ideal * np.exp(-4.0 * gamma_t * (1.0 - noise_corr))

        res_rms = 0.15 * step_rad + 0.04
        qfi_active = qfi_ideal * np.exp(-2.0 * (res_rms ** 2))

        reasons = []
        if max(qfi_dfs, qfi_active) <= qfi_sql:
            winner = "Classical Multi-Shot SQL"
            winner_qfi = qfi_sql
            reasons.append(f"Hardware visibility (V={hw_vis:.2f}) or noise caps entangled QFI below SQL ({qfi_sql:.2f}).")
            reasons.append("Use simpler unentangled probes.")
        elif qfi_dfs >= 0.92 * qfi_active:
            winner = "Passive DFS Encoding |Psi->"
            winner_qfi = qfi_dfs
            reasons.append(f"High correlation (eta={noise_corr:.2f}) turns drift into a harmless global phase.")
            reasons.append(f"Preserves {qfi_dfs:.2f} QFI without active piezo/AI control.")
        else:
            winner = "Active Hybrid (PyTorch + Lock-In 2-pi)"
            winner_qfi = qfi_active
            reasons.append(f"Uncorrelated noise (1-eta={1.0-noise_corr:.2f}) drops passive DFS QFI to {qfi_dfs:.2f}.")
            reasons.append(f"Active lock holds residual error at {res_rms:.3f} rad RMS (QFI={qfi_active:.2f}).")
            if step_rad > 0.12:
                reasons.append(f"Fast step drift ({step_rad:.3f} rad/sample) requires PyTorch Feed-Forward.")
            else:
                reasons.append(f"Step drift ({step_rad:.3f} rad/sample) allows Lock-In + PyTorch trim.")

        total_phase = abs(drift_c_min) * phase_sens * fiber_km * t_int_min
        wraps = int(np.floor(total_phase / (2.0 * np.pi)))
        if wraps >= 1 and "Active Hybrid" in winner:
            reasons.append(f"Accumulated drift ({total_phase:.1f} rad) requires modulo-2-pi flyback ({wraps} wraps).")

        self.report_box.delete("1.0", "end")
        report_lines = [
            f"SYSTEM: {sys_name}",
            "-" * 36,
            f"Classical SQL QFI       : {qfi_sql:.3f}",
            f"Unprotected Bell QFI    : {qfi_unprotected:.3f}",
            f"Passive DFS Singlet QFI : {qfi_dfs:.3f}",
            f"Active Hybrid QFI       : {qfi_active:.3f}",
            "-" * 36,
            f"OPTIMAL STRATEGY:\n>> {winner}",
            f"GAIN OVER SQL: {winner_qfi / qfi_sql:.2f}x",
            "-" * 36,
            "ENGINEERING RATIONALE:",
        ]
        for idx, r in enumerate(reasons, 1):
            report_lines.append(f"{idx}. {r}\n")

        self.report_box.insert("1.0", "\n".join(report_lines))

        corr_grid = np.linspace(0.0, 1.0, 100)
        drift_max = max(0.25, abs(drift_c_min) * 1.4)
        drift_grid = np.linspace(0.005, drift_max, 100)
        CC, DD = np.meshgrid(corr_grid, drift_grid)
        regime = np.zeros_like(CC)

        rows, cols = DD.shape
        for i in range(rows):
            for j in range(cols):
                d_val = DD.item((i, j))
                c_val = CC.item((i, j))
                g_t = 3.8 * d_val * fiber_km * t_int_min
                q_d = qfi_ideal * np.exp(-4.0 * g_t * (1.0 - c_val))
                s_r = (d_val / 60.0) * phase_sens * fiber_km / sample_hz
                r_r = 0.15 * s_r + 0.04
                q_a = qfi_ideal * np.exp(-2.0 * (r_r ** 2))

                if max(q_d, q_a) <= qfi_sql:
                    regime.__setitem__((i, j), 0)
                elif q_d >= 0.92 * q_a:
                    regime.__setitem__((i, j), 2)
                else:
                    regime.__setitem__((i, j), 1)

        self.ax.clear()
        self.ax.set_facecolor("#0d1117")
        cmap = plt.matplotlib.colors.ListedColormap(["#90a4ae", "#1976d2", "#2e7d32"])
        self.ax.pcolormesh(CC, DD, regime, cmap=cmap, shading="auto", vmin=0, vmax=2, alpha=0.9)

        self.ax.plot(noise_corr, abs(drift_c_min), "r*", markersize=15, markeredgecolor="black", markeredgewidth=1.2)
        tx = max(0.05, min(0.55, noise_corr - 0.22))
        ty = min(drift_max * 0.85, abs(drift_c_min) + drift_max * 0.08)
        self.ax.annotate(
            f"{sys_name}\n{winner} ({winner_qfi/qfi_sql:.2f}x SQL)",
            xy=(noise_corr, abs(drift_c_min)),
            xytext=(tx, ty),
            fontsize=8,
            fontweight="bold",
            color="#111111",
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="black", alpha=0.92),
            arrowprops=dict(arrowstyle="->", color="black", lw=1.2),
        )

        handles = [
            mpatches.Patch(color="#2e7d32", label="Passive DFS Singlet"),
            mpatches.Patch(color="#1976d2", label="Active Hybrid (PyTorch+Lock-In)"),
            mpatches.Patch(color="#90a4ae", label="Classical SQL Regime"),
        ]
        self.ax.legend(handles=handles, loc="lower left", fontsize=7.5, framealpha=0.92)
        self.ax.set_title(f"Decision Map (L={fiber_km} km, V={hw_vis}, f_s={sample_hz} Hz)", color="#e6edf3", fontsize=9.5, fontweight="bold")
        self.ax.set_xlabel("Noise Correlation eta", color="#c9d1d9", fontsize=8.5)
        self.ax.set_ylabel("Drift Rate |dT/dt| (degC/min)", color="#c9d1d9", fontsize=8.5)
        self.ax.tick_params(colors="#c9d1d9", labelsize=8)
        self.fig.tight_layout()
        self.canvas.draw()
        self.status_var.set(f"Status: Evaluated '{sys_name}' -> {winner}")


if __name__ == "__main__":
    app = QuantumMetrologyStudioApp()
    app.mainloop()


