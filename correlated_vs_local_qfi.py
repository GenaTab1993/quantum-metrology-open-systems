# Copyright (c) 2026 Genady Tabachnik
# SPDX-License-Identifier: Apache-2.0
# Repository: https://github.com/GenaTab1993/quantum-metrology-open-systems

import numpy as np
import matplotlib.pyplot as plt


def simulate_noise_channels():
    # Time axis (minutes) aligned with benchtop BME280 thermal drift (-0.0605 C/min)
    t_min = np.linspace(0, 10, 200)
    drift_rate = 0.0605  # |dT/dt| in degC/min
    # Effective dephasing strength gamma * t driven by thermal fluctuations
    gamma_t = 3.8 * drift_rate * t_min

    # 1. Standard Quantum Limit (SQL) for 2 unentangled qubits: F_Q = N = 2
    qfi_sql = np.full_like(t_min, 2.0)

    # 2. Local (Uncorrelated) Dephasing on Bell state |Phi+>:
    # Off-diagonal coherence decays as exp(-2 * gamma * t), QFI scales as 4 * exp(-4 * gamma * t)
    coherence_local = np.exp(-2.0 * gamma_t)
    qfi_local = 4.0 * (coherence_local ** 2)

    # 3. Correlated (Collective) Dephasing on Antisymmetric Bell state |Psi-> (DFS)
    # vs Symmetric Bell state |Phi+> (Super-decoherence: decays as exp(-4 * gamma * t))
    coherence_collective_sym = np.exp(-4.0 * gamma_t)
    qfi_collective_sym = 4.0 * (coherence_collective_sym ** 2)

    # Antisymmetric state |Psi-> acquires a global phase under collective noise -> Decoherence-Free Subspace
    # Including minor residual fiber birefringence leakage (2% of gamma_t)
    coherence_dfs = np.exp(-0.04 * gamma_t)
    qfi_dfs = 4.0 * (coherence_dfs ** 2)

    # Create 2-panel engineering figure
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7.5), dpi=140, sharex=True)

    # Top panel: Quantum Fisher Information (QFI)
    ax1.plot(t_min, qfi_dfs, "g-", linewidth=2.2, label="Collective Noise on |Psi-> (Decoherence-Free Subspace)")
    ax1.plot(t_min, qfi_local, "b-", linewidth=2.0, label="Local Independent Dephasing on |Phi+>")
    ax1.plot(t_min, qfi_collective_sym, "r--", linewidth=1.8, label="Collective Noise on |Phi+> (Super-Decoherence)")
    ax1.plot(t_min, qfi_sql, "k:", linewidth=1.6, label="Standard Quantum Limit (SQL, Unentangled N=2)")

    ax1.set_ylabel("Quantum Fisher Information (QFI)", fontsize=10, fontweight="bold")
    ax1.set_title("Local vs. Collective Thermal Dephasing Under Real BME280 Drift (-0.0605 C/min)", fontsize=11, fontweight="bold")
    ax1.grid(True, linestyle=":", alpha=0.6)
    ax1.legend(loc="upper right", fontsize=8.5)
    ax1.set_ylim(-0.2, 4.4)

    # Bottom panel: Entanglement / Coherence Survival
    ax2.plot(t_min, coherence_dfs, "g-", linewidth=2.2, label="DFS Coherence |Psi-> (Protected against common-mode drift)")
    ax2.plot(t_min, coherence_local, "b-", linewidth=2.0, label="Local Noise Coherence exp(-2*gamma*t)")
    ax2.plot(t_min, coherence_collective_sym, "r--", linewidth=1.8, label="Super-Decoherence exp(-4*gamma*t)")

    # Highlight crossover point where local entangled QFI drops below classical SQL
    crossover_idx = np.where(qfi_local < qfi_sql)[0][0]
    t_cross = t_min[crossover_idx]
    ax1.axvline(t_cross, color="gray", linestyle="-.", alpha=0.8)
    ax1.annotate(f"Quantum Advantage Lost\n(t = {t_cross:.2f} min)",
                 xy=(t_cross, 2.0), xytext=(t_cross + 0.8, 2.55),
                 arrowprops=dict(arrowstyle="->", color="black", lw=1.0),
                 fontsize=8.5, fontweight="bold")

    ax2.set_xlabel("Elapsed Lab Time (minutes) - Real Benchtop Sensor Thermal Drift", fontsize=10)
    ax2.set_ylabel("Off-Diagonal Coherence |rho_ij|", fontsize=10, fontweight="bold")
    ax2.grid(True, linestyle=":", alpha=0.6)
    ax2.legend(loc="upper right", fontsize=8.5)
    ax2.set_ylim(-0.05, 1.08)

    plt.tight_layout()
    plt.savefig("correlated_vs_local_qfi.png")
    print(f"Simulation complete! Quantum advantage crossover under local noise occurs at t = {t_cross:.2f} min.")
    print("Saved plot to: correlated_vs_local_qfi.png")


if __name__ == "__main__":
    simulate_noise_channels()
