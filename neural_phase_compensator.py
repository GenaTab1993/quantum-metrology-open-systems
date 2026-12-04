# Copyright (c) 2026 Genady Tabachnik
# SPDX-License-Identifier: Apache-2.0
# Repository: https://github.com/GenaTab1993/quantum-metrology-open-systems

import numpy as np
import matplotlib.pyplot as plt
import torch
import torch.nn as nn
import torch.optim as optim


class ThermalPhaseCompensatorNet(nn.Module):
    """PyTorch neural network predicting active phase compensation from benchtop sensor history."""

    def __init__(self, window_size: int = 5):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(window_size, 32),
            nn.Tanh(),
            nn.Linear(32, 32),
            nn.Tanh(),
            nn.Linear(32, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


def generate_sensor_training_data(num_trajectories: int = 400, steps: int = 60, window_size: int = 5):
    """Simulate noisy BME280 thermal drift trajectories and target optical phase shifts."""
    rng = np.random.default_rng(42)
    X_list, y_list = [], []
    phase_sens = 5.2  # rad / degC

    for _ in range(num_trajectories):
        # Vary drift rate around measured benchtop -0.0605 degC/min
        drift = rng.uniform(-0.09, -0.03)
        t = np.linspace(0, 10, steps)
        # True temperature with slight thermal nonlinearity + sensor noise
        temp_true = drift * t + 0.004 * (t ** 2) * np.sign(drift)
        temp_measured = temp_true + rng.normal(0, 0.008, size=steps)
        target_phase = np.abs(temp_true) * phase_sens

        for i in range(window_size, steps):
            X_list.append(temp_measured[i - window_size : i])
            y_list.append([target_phase[i]])

    return torch.tensor(np.array(X_list), dtype=torch.float32), torch.tensor(np.array(y_list), dtype=torch.float32)


def train_and_evaluate():
    torch.manual_seed(7)
    window_size = 5
    X_train, y_train = generate_sensor_training_data(window_size=window_size)

    model = ThermalPhaseCompensatorNet(window_size=window_size)
    criterion = nn.MSELoss()
    optimizer = optim.Adam(model.parameters(), lr=0.005)

    print("Training PyTorch neural phase compensator on noisy thermal telemetry...")
    for epoch in range(250):
        optimizer.zero_grad()
        preds = model(X_train)
        loss = criterion(preds, y_train)
        loss.backward()
        optimizer.step()

    print(f"Training complete! Final MSE Loss: {loss.item():.6f} rad^2")

    # Evaluate on a fresh unseen benchtop drift trajectory (-0.0605 degC/min)
    rng = np.random.default_rng(101)
    steps = 60
    t = np.linspace(0, 10, steps)
    temp_true = -0.0605 * t - 0.004 * (t ** 2)
    temp_noisy = temp_true + rng.normal(0, 0.008, size=steps)
    true_phase = np.abs(temp_true) * 5.2

    predicted_phase = np.zeros(steps)
    model.eval()
    with torch.no_grad():
        for i in range(window_size, steps):
            win = torch.tensor(temp_noisy[i - window_size : i], dtype=torch.float32).unsqueeze(0)
            predicted_phase[i] = model(win).item()

    # Interferometric Bell-state parity visibility <XX> = cos(phi_residual)
    # Including realistic hardware baseline visibility of 0.94 (from FakeBrisbane)
    hw_baseline = 0.94
    vis_uncompensated = hw_baseline * np.cos(true_phase)
    vis_compensated = hw_baseline * np.cos(true_phase - predicted_phase)

    # Plot comparison
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7.2), dpi=140, sharex=True)

    ax1.plot(t[window_size:], true_phase[window_size:], "k--", linewidth=1.8, label="True Fiber Phase Drift phi(T)")
    ax1.plot(t[window_size:], predicted_phase[window_size:], "g-", linewidth=2.0, label="PyTorch Predicted Compensation Phase")
    ax1.set_ylabel("Optical Phase Shift (rad)", fontsize=10, fontweight="bold")
    ax1.set_title("Real-Time Neural Phase Compensation for Entangled Fiber Channels (PyTorch + BME280)", fontsize=11, fontweight="bold")
    ax1.grid(True, linestyle=":", alpha=0.6)
    ax1.legend(loc="upper left", fontsize=9)

    ax2.plot(t[window_size:], vis_uncompensated[window_size:], "r--", linewidth=1.8, label="Uncompensated Bell Visibility <XX> (Channel Collapse)")
    ax2.plot(t[window_size:], vis_compensated[window_size:], "b-", linewidth=2.2, label="PyTorch-Stabilized Bell Visibility <XX> (Active Lock)")
    ax2.set_xlabel("Elapsed Lab Time (minutes) - Noisy BME280 Sensor Stream", fontsize=10)
    ax2.set_ylabel("Parity Visibility <XX>", fontsize=10, fontweight="bold")
    ax2.set_ylim(-1.05, 1.08)
    ax2.grid(True, linestyle=":", alpha=0.6)
    ax2.legend(loc="lower left", fontsize=9)

    plt.tight_layout()
    plt.savefig("neural_phase_stabilization.png")
    print("Saved stabilization plot to: neural_phase_stabilization.png")


if __name__ == "__main__":
    train_and_evaluate()
