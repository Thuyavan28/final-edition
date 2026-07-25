from __future__ import annotations

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


class FraudAutoEncoder(nn.Module):
    def __init__(self, input_dim: int):
        super().__init__()
        hidden = max(8, input_dim + 2)
        latent = max(4, input_dim // 2)
        self.network = nn.Sequential(
            nn.Linear(input_dim, hidden),
            nn.ReLU(),
            nn.Linear(hidden, latent),
            nn.ReLU(),
            nn.Linear(latent, hidden),
            nn.ReLU(),
            nn.Linear(hidden, input_dim),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


def train_autoencoder(
    normal_scaled: np.ndarray,
    epochs: int = 35,
    batch_size: int = 128,
    seed: int = 42,
) -> tuple[FraudAutoEncoder, list[float]]:
    torch.manual_seed(seed)
    model = FraudAutoEncoder(normal_scaled.shape[1])
    data = torch.tensor(normal_scaled, dtype=torch.float32)
    loader = DataLoader(TensorDataset(data), batch_size=batch_size, shuffle=True)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-5)
    loss_fn = nn.MSELoss()
    history: list[float] = []
    model.train()
    for _ in range(epochs):
        total = 0.0
        count = 0
        for (batch,) in loader:
            optimizer.zero_grad()
            reconstructed = model(batch)
            loss = loss_fn(reconstructed, batch)
            loss.backward()
            optimizer.step()
            total += float(loss.item()) * len(batch)
            count += len(batch)
        history.append(total / max(count, 1))
    model.eval()
    return model, history


def reconstruction_error(model: FraudAutoEncoder, scaled: np.ndarray) -> np.ndarray:
    with torch.no_grad():
        tensor = torch.tensor(scaled, dtype=torch.float32)
        reconstructed = model(tensor)
        errors = torch.mean((tensor - reconstructed) ** 2, dim=1)
    return errors.cpu().numpy()
