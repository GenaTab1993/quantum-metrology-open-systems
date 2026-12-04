# Copyright (c) 2026 Genady Tabachnik
# SPDX-License-Identifier: Apache-2.0
# Repository: https://github.com/GenaTab1993/quantum-metrology-open-systems

import os
import subprocess
import sys


MODULES = {
    "1": ("Calibrated 127-Qubit Thermal Drift Benchmark (FakeBrisbane)", "thermal_bell_metrology.py"),
    "2": ("Local vs. Collective Dephasing & DFS Crossover Analysis", "correlated_vs_local_qfi.py"),
    "3": ("Real-Time Neural Phase Compensator (PyTorch + BME280)", "neural_phase_compensator.py"),
    "4": ("Closed-Loop Optical Bench Digital Twin (PyTorch + Lock-In 2π)", "virtual_optical_bench_twin.py"),
    "5": ("Schrödinger vs. Heisenberg Computational Profiler", "picture_performance_profiler.py"),
    "6": ("Interactive Engineering Architecture Advisor", "interactive_architecture_advisor.py"),
    "7": ("Symbolic Logical Consistency Verification (SymPy)", "logical_consistency_check.py"),
}


def resolve_module_path(filename: str) -> str | None:
    """Locate module whether in root directory, src/, or verification/."""
    search_dirs = (".", "src", "verification")
    for folder in search_dirs:
        candidate = os.path.join(folder, filename)
        if os.path.exists(candidate):
            return candidate
    return None


def main():
    while True:
        print("\n" + "=" * 72)
        print("  QUANTUM METROLOGY & OPEN-SYSTEMS ENGINE — COMMAND CENTER")
        print("=" * 72)
        for key, (title, fname) in MODULES.items():
            status = "READY" if resolve_module_path(fname) else "MISSING"
            print(f"  [{key}] {title} ({status})")
        print("  [0] Exit")
        print("=" * 72)

        choice = input("Select a module number to execute: ").strip()
        if choice == "0":
            print("Exiting Quantum Metrology Engine.")
            break

        if choice not in MODULES:
            print("Invalid selection. Please enter a number between 0 and 7.")
            continue

        title, fname = MODULES[choice]
        target_path = resolve_module_path(fname)
        if not target_path:
            print(f"Error: Could not locate '{fname}' in root, src/, or verification/.")
            continue

        print(f"\n>>> Launching: {title} ({target_path})...\n")
        subprocess.run([sys.executable, target_path], check=False)


if __name__ == "__main__":
    main()
