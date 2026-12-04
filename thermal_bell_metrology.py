# Copyright (c) 2026 Genady Tabachnik
# SPDX-License-Identifier: Apache-2.0
# Repository: https://github.com/GenaTab1993/quantum-metrology-open-systems

import numpy as np
import matplotlib.pyplot as plt
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime.fake_provider import FakeBrisbane


def build_entangled_phase_circuit(phase_rad: float) -> QuantumCircuit:
    """Create a 2-qubit Bell state with an optical/thermal phase shift on qubit 1."""
    qc = QuantumCircuit(2, 2)
    qc.h(0)
    qc.cx(0, 1)
    qc.rz(phase_rad, 1)
    qc.h(0)
    qc.h(1)
    qc.measure([0, 1], [0, 1])
    return qc


def compute_parity_visibility(counts: dict, shots: int) -> float:
    """Calculate expectation value <XX> = P(00) + P(11) - P(01) - P(10)."""
    even = counts.get("00", 0) + counts.get("11", 0)
    odd = counts.get("01", 0) + counts.get("10", 0)
    return (even - odd) / shots


def run_benchmark():
    shots = 4096
    time_minutes = np.linspace(0, 10, 15)

    # Real hardware drift rate measured on benchtop BME280 sensor (-0.0605 degC/min)
    drift_rate_c_per_min = -0.0605
    delta_temp_c = drift_rate_c_per_min * time_minutes

    # Fiber-optic thermal phase sensitivity (rad per degC over 1 km standard fiber)
    phase_sensitivity_rad_per_c = 5.2
    phases = np.abs(delta_temp_c) * phase_sensitivity_rad_per_c

    ideal_sim = AerSimulator()
    noisy_hw_backend = FakeBrisbane()
    noisy_sim = AerSimulator.from_backend(noisy_hw_backend)

    ideal_vis = []
    noisy_vis = []

    print("Running entangled phase metrology benchmark on 127-qubit calibrated backend...")
    for phi in phases:
        qc = build_entangled_phase_circuit(float(phi))

        res_ideal = ideal_sim.run(qc, shots=shots).result().get_counts()
        ideal_vis.append(compute_parity_visibility(res_ideal, shots))

        t_qc = transpile(qc, noisy_sim)
        res_noisy = noisy_sim.run(t_qc, shots=shots).result().get_counts()
        noisy_vis.append(compute_parity_visibility(res_noisy, shots))

    plt.figure(figsize=(10, 5.5), dpi=140)
    plt.plot(time_minutes, np.cos(phases), "k--", linewidth=1.5, label="Analytical Theory: cos(phi(T))")
    plt.plot(time_minutes, ideal_vis, "bo-", markersize=5, label="Ideal Qiskit Statevector (No Hardware Noise)")
    plt.plot(time_minutes, noisy_vis, "rs-", markersize=5, label="Calibrated 127-Qubit Hardware Model (FakeBrisbane)")

    plt.title("Entangled Bell-State Phase Drift Under Real BME280 Thermal Ramp (-0.0605 C/min)", fontsize=11, fontweight="bold")
    plt.xlabel("Elapsed Lab Time (minutes) - Real Benchtop Sensor Drift", fontsize=10)
    plt.ylabel("Two-Qubit Parity Visibility <XX>", fontsize=10)
    plt.grid(True, linestyle=":", alpha=0.6)
    plt.legend(loc="best", fontsize=9)
    plt.tight_layout()
    plt.savefig("qpu_thermal_drift_benchmark.png")
    print("Benchmark complete! Saved plot to: qpu_thermal_drift_benchmark.png")


if __name__ == "__main__":
    run_benchmark()
