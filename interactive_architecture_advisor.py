# Copyright (c) 2026 Genady Tabachnik
# SPDX-License-Identifier: Apache-2.0
# Repository: https://github.com/GenaTab1993/quantum-metrology-open-systems

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches


def prompt_float(prompt_text: str, default_val: float) -> float:
    raw = input(f"{prompt_text} [Enter = {default_val}]: ").strip()
    if not raw:
        return default_val
    try:
        return float(raw)
    except ValueError:
        print(f"  Invalid number, using default: {default_val}")
        return default_val


def evaluate_and_plot_system():
    print("\n" + "=" * 72)
    print("  INTERACTIVE QUANTUM & OPTICAL ARCHITECTURE ADVISOR")
    print("=" * 72)
    print("Enter your proposed system specifications (or press Enter for default):\n")

    sys_name = input("System Name [Enter = Custom Optical QKD Link]: ").strip()
    if not sys_name:
        sys_name = "Custom Optical QKD Link"

    fiber_km = prompt_float("1. Fiber / Interaction Length L (km)", 2.0)
    drift_c_min = prompt_float("2. Thermal Drift Rate |dT/dt| (degC/min)", 0.0605)
    noise_corr = float(np.clip(prompt_float("3. Noise Correlation eta (0.0 = local, 1.0 = shared)", 0.92), 0.0, 1.0))
    hw_vis = float(np.clip(prompt_float("4. Hardware Baseline Visibility V (0.0 to 1.0)", 0.94), 0.01, 1.0))
    sample_hz = max(0.1, prompt_float("5. Control Sample Rate f_s (Hz)", 4.0))
    t_int_min = max(0.1, prompt_float("6. Required Integration Window t_int (min)", 5.0))

    num_qubits = 2
    phase_sens = 5.2  # rad / (degC * km)
    dphi_dt_sec = (abs(drift_c_min) / 60.0) * phase_sens * fiber_km
    step_rad = dphi_dt_sec / sample_hz
    gamma_t = 3.8 * abs(drift_c_min) * fiber_km * t_int_min

    # QFI calculations across the 4 candidate regimes
    qfi_sql = float(num_qubits)
    qfi_ideal = float(num_qubits ** 2) * (hw_vis ** 2)
    qfi_unprotected = qfi_ideal * np.exp(-4.0 * gamma_t)
    qfi_dfs = qfi_ideal * np.exp(-4.0 * gamma_t * (1.0 - noise_corr))

    res_rms = 0.15 * step_rad + 0.04
    qfi_active = qfi_ideal * np.exp(-2.0 * (res_rms ** 2))

    # Decision logic with detailed engineering justification
    reasons = []
    if max(qfi_dfs, qfi_active) <= qfi_sql:
        winner = "Classical Multi-Shot SQL (Unentangled)"
        winner_qfi = qfi_sql
        reasons.append(f"Hardware visibility (V={hw_vis:.2f}) or noise level limits entangled QFI ({max(qfi_dfs, qfi_active):.2f}) below SQL ({qfi_sql:.2f}).")
        reasons.append("Entanglement provides no metrological gain; use simpler unentangled laser probes.")
    elif qfi_dfs >= 0.92 * qfi_active:
        winner = "Passive Symmetry Encoding (DFS Singlet |Psi->)"
        winner_qfi = qfi_dfs
        reasons.append(f"High environmental noise correlation (eta={noise_corr:.2f}) turns drift into a harmless global phase.")
        reasons.append(f"DFS preserves {qfi_dfs:.2f} QFI ({qfi_dfs/qfi_sql:.2f}x over SQL) without costly piezo/AI control hardware.")
    else:
        winner = "Active Hybrid Control (PyTorch Feed-Forward + Lock-In 2-pi)"
        winner_qfi = qfi_active
        reasons.append(f"Uncorrelated noise fraction (1 - eta = {1.0 - noise_corr:.2f}) degrades passive DFS QFI to {qfi_dfs:.2f}.")
        reasons.append(f"Active stabilization locks phase within {res_rms:.3f} rad RMS, preserving {qfi_active:.2f} QFI ({qfi_active/qfi_sql:.2f}x over SQL).")
        if step_rad > 0.12:
            reasons.append(f"Fast step drift ({step_rad:.3f} rad/sample > 0.12 rad) requires PyTorch Feed-Forward to prevent cycle slips.")
        else:
            reasons.append(f"Moderate step drift ({step_rad:.3f} rad/sample) can be handled by Lock-In PI, with PyTorch enhancing transient lock.")

    total_phase_rad = abs(drift_c_min) * phase_sens * fiber_km * t_int_min
    wraps_needed = int(np.floor(total_phase_rad / (2.0 * np.pi)))
    if wraps_needed >= 1 and "Active Hybrid" in winner:
        reasons.append(f"Total accumulated drift ({total_phase_rad:.1f} rad) exceeds 2-pi; modulo 2-pi piezo flyback ({wraps_needed} wraps) is mandatory.")

    # Print detailed report
    print("\n" + "=" * 72)
    print(f"  RECOMMENDATION REPORT: {sys_name}")
    print("=" * 72)
    print(f"  * Classical SQL Baseline QFI           : {qfi_sql:.3f}")
    print(f"  * Unprotected Entangled QFI            : {qfi_unprotected:.3f}")
    print(f"  * Passive Symmetry (DFS Singlet) QFI   : {qfi_dfs:.3f}")
    print(f"  * Active Hybrid (PyTorch+Lock-In) QFI  : {qfi_active:.3f}")
    print("-" * 72)
    print(f"  >>> OPTIMAL ARCHITECTURE : {winner}")
    print(f"  >>> EXPECTED GAIN        : {winner_qfi / qfi_sql:.2f}x over Classical Limit")
    print("-" * 72)
    print("  ENGINEERING JUSTIFICATION:")
    for idx, r in enumerate(reasons, 1):
        print(f"   {idx}. {r}")
    print("=" * 72 + "\n")

    # Build 2D Phase Decision Map for the user's specific Fiber Length & Visibility
    corr_grid = np.linspace(0.0, 1.0, 120)
    drift_max = max(0.25, abs(drift_c_min) * 1.4)
    drift_grid = np.linspace(0.005, drift_max, 120)
    CC, DD = np.meshgrid(corr_grid, drift_grid)
    regime = np.zeros_like(CC)

    rows, cols = DD.shape
    for i in range(rows):
        for j in range(cols):
            d_val = DD.item((i, j))
            c_val = CC.item((i, j))
            g_t = 3.8 * d_val * fiber_km * t_int_min
            q_dfs = qfi_ideal * np.exp(-4.0 * g_t * (1.0 - c_val))
            s_rad = (d_val / 60.0) * phase_sens * fiber_km / sample_hz
            r_rms = 0.15 * s_rad + 0.04
            q_act = qfi_ideal * np.exp(-2.0 * (r_rms ** 2))

            if max(q_dfs, q_act) <= qfi_sql:
                regime.__setitem__((i, j), 0)
            elif q_dfs >= 0.92 * q_act:
                regime.__setitem__((i, j), 2)
            else:
                regime.__setitem__((i, j), 1)

    fig, ax = plt.subplots(figsize=(9.5, 5.8), dpi=130)
    cmap = plt.matplotlib.colors.ListedColormap(["#cfd8dc", "#1976d2", "#2e7d32"])
    ax.pcolormesh(CC, DD, regime, cmap=cmap, shading="auto", vmin=0, vmax=2, alpha=0.88)

    # Mark the user's exact engineered system on the map
    ax.plot(noise_corr, abs(drift_c_min), "r*", markersize=16, markeredgecolor="black", markeredgewidth=1.2)
    text_x = max(0.05, min(0.62, noise_corr - 0.25))
    text_y = min(drift_max * 0.88, abs(drift_c_min) + drift_max * 0.08)
    ax.annotate(
        f"YOUR SYSTEM: {sys_name}\nWinner: {winner}\nQFI = {winner_qfi:.2f} ({winner_qfi/qfi_sql:.2f}x SQL)",
        xy=(noise_corr, abs(drift_c_min)),
        xytext=(text_x, text_y),
        fontsize=8.5,
        fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="black", alpha=0.92),
        arrowprops=dict(arrowstyle="->", color="black", lw=1.4),
    )

    legend_handles = [
        mpatches.Patch(color="#2e7d32", label="Passive Symmetry Encoding (DFS Singlet |Ψ⁻⟩)"),
        mpatches.Patch(color="#1976d2", label="Active Hybrid Control (PyTorch + Lock-In 2π)"),
        mpatches.Patch(color="#cfd8dc", label="Classical SQL Regime (No Entanglement Gain)"),
    ]
    ax.legend(handles=legend_handles, loc="lower left", fontsize=8.5, framealpha=0.95)
    ax.set_title(f"Architecture Decision Map (L={fiber_km} km, V={hw_vis}, f_s={sample_hz} Hz, t={t_int_min} min)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Environmental Noise Correlation η (0 = Local, 1 = Common-Mode)", fontsize=10, fontweight="bold")
    ax.set_ylabel("Thermal Drift Rate |dT/dt| (°C / min)", fontsize=10, fontweight="bold")
    ax.grid(True, linestyle=":", alpha=0.45)

    plt.tight_layout()
    plt.savefig("custom_system_recommendation.png")
    print("Saved custom decision plot to: custom_system_recommendation.png")
    plt.show()


if __name__ == "__main__":
    evaluate_and_plot_system()
