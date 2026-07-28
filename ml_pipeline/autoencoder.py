from __future__ import annotations

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


class FraudAutoEncoder(nn.Module):
    def __init__(self, input_dim: int):
        super().__init__()
        hidden1 = max(48, input_dim * 4)
        hidden2 = max(32, input_dim * 3)
        hidden3 = max(16, input_dim * 2)
        hidden4 = max(8, input_dim + 2)
        latent = max(4, input_dim // 2)
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden1),
            nn.BatchNorm1d(hidden1),
            nn.LeakyReLU(0.2),
            nn.Dropout(0.2),
            nn.Linear(hidden1, hidden2),
            nn.BatchNorm1d(hidden2),
            nn.LeakyReLU(0.2),
            nn.Dropout(0.15),
            nn.Linear(hidden2, hidden3),
            nn.BatchNorm1d(hidden3),
            nn.LeakyReLU(0.2),
            nn.Dropout(0.1),
            nn.Linear(hidden3, hidden4),
            nn.BatchNorm1d(hidden4),
            nn.LeakyReLU(0.2),
            nn.Dropout(0.05),
            nn.Linear(hidden4, latent),
        )
        self.decoder = nn.Sequential(
            nn.Linear(latent, hidden4),
            nn.BatchNorm1d(hidden4),
            nn.LeakyReLU(0.2),
            nn.Linear(hidden4, hidden3),
            nn.BatchNorm1d(hidden3),
            nn.LeakyReLU(0.2),
            nn.Dropout(0.1),
            nn.Linear(hidden3, hidden2),
            nn.BatchNorm1d(hidden2),
            nn.LeakyReLU(0.2),
            nn.Dropout(0.15),
            nn.Linear(hidden2, hidden1),
            nn.BatchNorm1d(hidden1),
            nn.LeakyReLU(0.2),
            nn.Dropout(0.2),
            nn.Linear(hidden1, input_dim),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.decoder(self.encoder(x))


def train_autoencoder(
    normal_scaled: np.ndarray,
    epochs: int = 100,
    batch_size: int = 128,
    seed: int = 42,
) -> tuple[FraudAutoEncoder, list[float]]:
    torch.manual_seed(seed)
    model = FraudAutoEncoder(normal_scaled.shape[1])
    data = torch.tensor(normal_scaled, dtype=torch.float32)
    loader = DataLoader(TensorDataset(data), batch_size=batch_size, shuffle=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-4, weight_decay=1e-5)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingWarmRestarts(optimizer, T_0=20, T_mult=2, eta_min=1e-6)
    loss_fn = nn.MSELoss()
    history: list[float] = []
    model.train()
    for epoch in range(epochs):
        total = 0.0
        count = 0
        for (batch,) in loader:
            optimizer.zero_grad()
            reconstructed = model(batch)
            loss = loss_fn(reconstructed, batch)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            total += float(loss.item()) * len(batch)
            count += len(batch)
        scheduler.step()
        history.append(total / max(count, 1))
    model.eval()
    return model, history


def reconstruction_error(model: FraudAutoEncoder, scaled: np.ndarray) -> np.ndarray:
    with torch.no_grad():
        tensor = torch.tensor(scaled, dtype=torch.float32)
        reconstructed = model(tensor)
        errors = torch.mean((tensor - reconstructed) ** 2, dim=1)
    return errors.cpu().numpy()
