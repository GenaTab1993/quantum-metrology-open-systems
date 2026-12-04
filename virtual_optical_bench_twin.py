# Copyright (c) 2026 Genady Tabachnik
# SPDX-License-Identifier: Apache-2.0
# Repository: https://github.com/GenaTab1993/quantum-metrology-open-systems

import itertools
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.animation import FuncAnimation
import torch
import torch.nn as nn
import torch.optim as optim


class DifferentialThermalNet(nn.Module):
    def __init__(self, window_size: int = 5):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(window_size - 1, 24),
            nn.Tanh(),
            nn.Linear(24, 24),
            nn.Tanh(),
            nn.Linear(24, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


def train_differential_controller(window_size: int = 5):
    torch.manual_seed(42)
    rng = np.random.default_rng(42)
    X_list, y_list = [], []
    rad_per_c = 4.5

    for _ in range(400):
        steps = 60
        t = np.linspace(0, 15, steps)
        dT = rng.uniform(-0.1, 0.35) * t + 0.15 * np.sin(0.5 * t + rng.uniform(0, 3))
        T_meas = rng.uniform(15.0, 45.0) + dT + rng.normal(0, 0.005, size=steps)
        true_phase = dT * rad_per_c

        for i in range(window_size, steps):
            rel_diffs = np.diff(T_meas[i - window_size : i])
            X_list.append(rel_diffs)
            y_list.append([true_phase[i] - true_phase[i - 1]])

    X_t = torch.tensor(np.array(X_list), dtype=torch.float32)
    y_t = torch.tensor(np.array(y_list), dtype=torch.float32)

    model = DifferentialThermalNet(window_size=window_size)
    opt = optim.Adam(model.parameters(), lr=0.005)
    loss_fn = nn.MSELoss()

    for _ in range(250):
        opt.zero_grad()
        loss = loss_fn(model(X_t), y_t)
        loss.backward()
        opt.step()

    model.eval()
    return model


def launch_hybrid_optical_bench():
    print("Training PyTorch + Lock-In Demodulation Controller (Rock-Solid Infinite Lock)...")
    window_size = 5
    ff_model = train_differential_controller(window_size=window_size)

    rad_per_c = 4.5
    piezo_rad_per_volt = 2.5
    visibility = 0.92
    dither_amp = 0.06  # Small modulation amplitude for lock-in error signal
    rng = np.random.default_rng(123)

    grid_x = np.linspace(-3, 3, 120)
    grid_y = np.linspace(-3, 3, 120)
    XX, YY = np.meshgrid(grid_x, grid_y)
    gaussian_beam = np.exp(-(XX**2 + YY**2) / 3.2)

    fig = plt.figure(figsize=(12, 7.2), dpi=120)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1.0])

    ax_bench = fig.add_subplot(gs.__getitem__((0, 0)))
    ax_fringe = fig.add_subplot(gs.__getitem__((0, 1)))
    ax_plot = fig.add_subplot(gs[1, :])

    ax_bench.set_xlim(0, 10)
    ax_bench.set_ylim(0, 6)
    ax_bench.set_title("Virtual Optical Bench (PyTorch Feed-Forward + Lock-In 2π Lock)", fontsize=10, fontweight="bold")
    ax_bench.axis("off")

    ax_bench.add_patch(patches.Rectangle((0.3, 2.6), 1.3, 0.8, color="#b71c1c"))
    ax_bench.text(0.95, 3.0, "650nm\nLaser", color="white", ha="center", va="center", fontsize=8, fontweight="bold")
    ax_bench.add_patch(patches.Ellipse((2.3, 3.0), 0.25, 1.2, color="#81d4fa", alpha=0.8))
    ax_bench.text(2.3, 2.1, "Lens", ha="center", fontsize=8)
    ax_bench.add_patch(patches.Rectangle((3.6, 2.5), 1.0, 1.0, fill=False, edgecolor="#0277bd", lw=2))
    ax_bench.plot([3.6, 4.6], [2.5, 3.5], color="#0277bd", lw=1.5)
    ax_bench.text(4.1, 2.1, "50/50 BS", ha="center", fontsize=8)
    ax_bench.add_patch(patches.Rectangle((3.5, 5.1), 1.2, 0.35, color="#fbc02d"))
    ax_bench.text(4.1, 5.65, "Piezo Mirror (Lock-In 2π)", ha="center", fontsize=8, fontweight="bold")
    ax_bench.add_patch(patches.Circle((6.8, 3.0), 0.75, fill=False, edgecolor="#e65100", lw=2.5))
    ax_bench.text(6.8, 4.0, "Heated Fiber + BME280", color="#e65100", ha="center", fontsize=8, fontweight="bold")
    ax_bench.add_patch(patches.Rectangle((8.6, 2.4), 0.25, 1.2, color="#455a64"))
    ax_bench.text(9.2, 3.0, "End\nMirror", ha="center", va="center", fontsize=8)
    ax_bench.add_patch(patches.Rectangle((3.6, 0.4), 1.0, 0.45, color="#2e7d32"))
    ax_bench.text(4.1, 0.1, "I2C Light Sensor (Detector)", ha="center", fontsize=8, fontweight="bold")
    ax_bench.plot([1.6, 8.6], [3.0, 3.0], color="red", lw=2, alpha=0.7)
    ax_bench.plot([4.1, 4.1], [0.85, 5.1], color="red", lw=2, alpha=0.7)
    status_text = ax_bench.text(6.8, 1.0, "MODE: OPEN LOOP (Drifting)", color="red", fontsize=9, fontweight="bold", ha="center")

    fringe_im = ax_fringe.imshow(gaussian_beam, cmap="hot", vmin=0, vmax=2)
    ax_fringe.set_title("Live Detector Interference Fringes", fontsize=10, fontweight="bold")
    ax_fringe.axis("off")

    t_hist, temp_hist, intensity_hist, piezo_v_hist = [], [], [], []
    line_int, = ax_plot.plot([], [], "b-", lw=2, label="Normalized Interference Intensity (Target = 0.96 Locked)")
    line_volt, = ax_plot.plot([], [], "g--", lw=1.5, label="Wrapped Piezo Voltage (V / 3.3V, 2π Flyback)")
    ax_plot.axvline(5.0, color="purple", ls="-.", lw=1.5, label="Hybrid PyTorch + Lock-In Engaged (t = 5.0 s)")
    ax_plot.set_xlim(0, 30)
    ax_plot.set_ylim(-0.05, 1.15)
    ax_plot.set_xlabel("Simulation Time (seconds) - Close window to stop | Press 's' to save snapshot", fontsize=9)
    ax_plot.set_ylabel("Normalized Signal", fontsize=9)
    ax_plot.grid(True, ls=":", alpha=0.6)
    ax_plot.legend(loc="lower left", fontsize=8)

    state = {"phi_accum": 0.0, "locked_init": False}

    def on_key(event):
        if event.key == "s":
            plt.savefig("hybrid_optical_bench_lock.png", dpi=140)
            print("Saved live snapshot to: hybrid_optical_bench_lock.png")

    fig.canvas.mpl_connect("key_press_event", on_key)

    def update(frame):
        t = frame * 0.25
        dT_true = 0.16 * t + 0.12 * np.sin(0.5 * t)
        T_sensor = 24.0 + dT_true + rng.normal(0, 0.005)
        phi_thermal = dT_true * rad_per_c

        t_hist.append(t)
        temp_hist.append(T_sensor)

        if t >= 5.0 and len(temp_hist) >= window_size:
            if not state["locked_init"]:
                state["phi_accum"] = (T_sensor - 24.0) * rad_per_c
                state["locked_init"] = True
            else:
                # 1. PyTorch Feed-Forward predicts thermal phase step
                rel_diffs = np.diff(temp_hist[-window_size:])
                with torch.no_grad():
                    dphi_pred = ff_model(torch.tensor(rel_diffs, dtype=torch.float32).unsqueeze(0)).item()
                state["phi_accum"] += dphi_pred

                # 2. Synchronous Lock-In Error Signal: I(+dither) - I(-dither)
                err_now = phi_thermal - state["phi_accum"]
                I_plus = 0.5 * (1.0 + visibility * np.cos(err_now - dither_amp)) + rng.normal(0, 0.005)
                I_minus = 0.5 * (1.0 + visibility * np.cos(err_now + dither_amp)) + rng.normal(0, 0.005)
                lockin_error = (I_plus - I_minus) / (visibility * np.sin(dither_amp))
                state["phi_accum"] += 0.45 * lockin_error

            phi_wrapped = float(np.mod(state["phi_accum"], 2.0 * np.pi))
            v_piezo = np.clip(phi_wrapped / piezo_rad_per_volt, 0.0, 3.3)
            phi_piezo = v_piezo * piezo_rad_per_volt
            wraps_count = int(np.floor(state["phi_accum"] / (2.0 * np.pi)))
            status_text.set_text(f"MODE: LOCK-IN + AI | Wraps: {wraps_count} (T={T_sensor:.2f}C)")
            status_text.set_color("green")
        else:
            v_piezo = 0.0
            phi_piezo = 0.0
            status_text.set_text(f"MODE: OPEN LOOP DRIFT (T={T_sensor:.2f}C)")
            status_text.set_color("red")

        net_phase = phi_thermal - phi_piezo
        norm_intensity = 0.5 * (1.0 + visibility * np.cos(net_phase)) + rng.normal(0, 0.006)
        norm_intensity = float(np.clip(norm_intensity, 0.0, 1.0))

        intensity_hist.append(norm_intensity)
        piezo_v_hist.append(v_piezo / 3.3)

        if t > 30.0:
            ax_plot.set_xlim(t - 30.0, t)

        fringe_pattern = gaussian_beam * (1.0 + visibility * np.cos(2.8 * XX + net_phase))
        fringe_im.set_data(fringe_pattern)

        line_int.set_data(t_hist, intensity_hist)
        line_volt.set_data(t_hist, piezo_v_hist)
        return fringe_im, line_int, line_volt, status_text

    ani = FuncAnimation(fig, update, frames=itertools.count(), interval=100, blit=False, cache_frame_data=False)
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    launch_hybrid_optical_bench()
