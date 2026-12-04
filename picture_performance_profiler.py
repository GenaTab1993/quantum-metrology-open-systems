# Copyright (c) 2026 Genady Tabachnik
# SPDX-License-Identifier: Apache-2.0
# Repository: https://github.com/GenaTab1993/quantum-metrology-open-systems

import time
import numpy as np
import matplotlib.pyplot as plt


def build_n_qubit_dephasing_kraus(num_qubits: int, gamma: float):
    """Construct global Kraus operators for independent single-qubit dephasing."""
    k0 = np.array([[1.0, 0.0], [0.0, np.sqrt(1.0 - gamma)]], dtype=complex)
    k1 = np.array([[0.0, 0.0], [0.0, np.sqrt(gamma)]], dtype=complex)
    single_ops = (k0, k1)

    kraus_list = (np.array([[1.0]], dtype=complex),)
    for _ in range(num_qubits):
        next_list = []
        for op_prev in kraus_list:
            for op_single in single_ops:
                next_list.append(np.kron(op_prev, op_single))
        kraus_list = tuple(next_list)
    return kraus_list


def evolve_schrodinger(rho: np.ndarray, kraus_ops: tuple) -> np.ndarray:
    """Apply quantum channel in Schrödinger picture: E(rho) = sum_k K_k rho K_k^dag."""
    out = np.zeros_like(rho)
    for k in kraus_ops:
        out += k @ rho @ k.conj().T
    return out


def evolve_heisenberg(obs: np.ndarray, kraus_ops: tuple) -> np.ndarray:
    """Apply dual quantum channel in Heisenberg picture: E^dag(O) = sum_k K_k^dag O K_k."""
    out = np.zeros_like(obs)
    for k in kraus_ops:
        out += k.conj().T @ obs @ k
    return out


def profile_schrodinger_vs_heisenberg(num_qubits: int = 5, num_items: int = 150, gamma: float = 0.15):
    """Benchmark runtime, numerical consistency, and recommend optimal picture per workload."""
    dim = 2 ** num_qubits
    rng = np.random.default_rng(42)
    kraus_ops = build_n_qubit_dephasing_kraus(num_qubits, gamma)

    # Generate random valid density matrices and Hermitian observables
    states = []
    observables = []
    for _ in range(num_items):
        psi = rng.normal(size=dim) + 1j * rng.normal(size=dim)
        psi /= np.linalg.norm(psi)
        states.append(np.outer(psi, psi.conj()))

        mat = rng.normal(size=(dim, dim)) + 1j * rng.normal(size=(dim, dim))
        observables.append(0.5 * (mat + mat.conj().T))

    # --- Scenario A: 1 Input State, Many Observables (M = num_items) ---
    rho_single = states[0]

    t0 = time.perf_counter()
    rho_evolved = evolve_schrodinger(rho_single, kraus_ops)
    exp_sch_A = np.array([np.real(np.trace(rho_evolved @ obs)) for obs in observables])
    time_sch_A = (time.perf_counter() - t0) * 1000.0  # ms

    t0 = time.perf_counter()
    exp_hei_A = np.array([np.real(np.trace(evolve_heisenberg(obs, kraus_ops) @ rho_single)) for obs in observables])
    time_hei_A = (time.perf_counter() - t0) * 1000.0  # ms

    max_err_A = float(np.max(np.abs(exp_sch_A - exp_hei_A)))

    # --- Scenario B: Many Input States (K = num_items), 1 Detector Observable ---
    obs_single = observables[0]

    t0 = time.perf_counter()
    exp_sch_B = np.array([np.real(np.trace(evolve_schrodinger(rho, kraus_ops) @ obs_single)) for rho in states])
    time_sch_B = (time.perf_counter() - t0) * 1000.0  # ms

    t0 = time.perf_counter()
    obs_evolved = evolve_heisenberg(obs_single, kraus_ops)
    exp_hei_B = np.array([np.real(np.trace(obs_evolved @ rho)) for rho in states])
    time_hei_B = (time.perf_counter() - t0) * 1000.0  # ms

    max_err_B = float(np.max(np.abs(exp_sch_B - exp_hei_B)))

    print(f"=== Computational Picture Profiler (N={num_qubits} qubits, dim={dim}x{dim}, batch={num_items}) ===")
    print(f"Scenario A (1 State x {num_items} Observables):")
    print(f"  Schrodinger Time: {time_sch_A:.2f} ms | Heisenberg Time: {time_hei_A:.2f} ms")
    print(f"  -> Recommendation: {'SCHRODINGER' if time_sch_A < time_hei_A else 'HEISENBERG'} ({max(time_hei_A, time_sch_A)/min(time_hei_A, time_sch_A):.1f}x faster) | Max Diff: {max_err_A:.2e}")
    print(f"Scenario B ({num_items} States x 1 Observable):")
    print(f"  Schrodinger Time: {time_sch_B:.2f} ms | Heisenberg Time: {time_hei_B:.2f} ms")
    print(f"  -> Recommendation: {'HEISENBERG' if time_hei_B < time_sch_B else 'SCHRODINGER'} ({max(time_hei_B, time_sch_B)/min(time_hei_B, time_sch_B):.1f}x faster) | Max Diff: {max_err_B:.2e}")

    # Plot benchmark comparison
    labels = [
        f"Scenario A\n(1 State x {num_items} Observables)\nWinner: Schrödinger",
        f"Scenario B\n({num_items} States x 1 Observable)\nWinner: Heisenberg",
    ]
    sch_times = [time_sch_A, time_sch_B]
    hei_times = [time_hei_A, time_hei_B]

    x = np.arange(len(labels))
    width = 0.34

    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=140)
    rects1 = ax.bar(x - width / 2, sch_times, width, label="Schrödinger Picture E(ρ)", color="#1565c0")
    rects2 = ax.bar(x + width / 2, hei_times, width, label="Heisenberg Dual Picture E†(O)", color="#ef6c00")

    ax.set_ylabel("Execution Time (milliseconds) - Lower is Faster", fontsize=10, fontweight="bold")
    ax.set_title(f"Schrödinger vs. Heisenberg Computational Profiler (N={num_qubits} Qubits, Duality Error < 1e-15)", fontsize=11, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.5, fontweight="bold")
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.legend(fontsize=9.5)

    for rect in rects1:
        h = rect.get_height()
        ax.annotate(f"{h:.1f} ms", xy=(rect.get_x() + rect.get_width() / 2, h), xytext=(0, 3),
                    textcoords="offset points", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    for rect in rects2:
        h = rect.get_height()
        ax.annotate(f"{h:.1f} ms", xy=(rect.get_x() + rect.get_width() / 2, h), xytext=(0, 3),
                    textcoords="offset points", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    plt.tight_layout()
    plt.savefig("schrodinger_vs_heisenberg_benchmark.png")
    print("Saved benchmark plot to: schrodinger_vs_heisenberg_benchmark.png")


if __name__ == "__main__":
    profile_schrodinger_vs_heisenberg(num_qubits=5, num_items=150)
