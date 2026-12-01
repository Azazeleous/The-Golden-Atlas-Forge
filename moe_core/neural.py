"""Optional PyTorch token-level MoE router (8 experts, top-2 by default)."""

from __future__ import annotations

from typing import Any

try:
    import torch
    from torch import nn
except ImportError as exc:  # pragma: no cover - exercised only without the optional dependency
    raise ImportError("Install PyTorch to use moe_core.neural") from exc


class DynamicBrainRouter(nn.Module):
    """Sparse top-k expert dispatch for [tokens, d_model] or [batch, seq, d_model]."""

    def __init__(
        self,
        d_model: int,
        num_experts: int = 8,
        experts_per_token: int = 2,
        hidden_dim: int | None = None,
    ) -> None:
        super().__init__()
        if d_model < 1 or num_experts < 1:
            raise ValueError("d_model and num_experts must be positive")
        if not 1 <= experts_per_token <= min(3, num_experts):
            raise ValueError("experts_per_token must be between 1 and min(3, num_experts)")
        hidden = hidden_dim or d_model * 2
        self.d_model = d_model
        self.num_experts = num_experts
        self.experts_per_token = experts_per_token
        self.gatekeeper = nn.Linear(d_model, num_experts, bias=False)
        self.experts = nn.ModuleList([
            nn.Sequential(
                nn.Linear(d_model, hidden),
                nn.GELU(),
                nn.Linear(hidden, d_model),
            )
            for _ in range(num_experts)
        ])

    def forward(self, inputs: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, dict[str, torch.Tensor]]:
        if inputs.ndim not in (2, 3):
            raise ValueError("inputs must have shape [tokens, d_model] or [batch, seq, d_model]")
        if inputs.shape[-1] != self.d_model:
            raise ValueError(f"expected final dimension {self.d_model}, got {inputs.shape[-1]}")

        original_shape = inputs.shape
        flat = inputs.reshape(-1, self.d_model)
        probabilities = torch.softmax(self.gatekeeper(flat), dim=-1)
        selected_probabilities, selected_indices = torch.topk(
            probabilities, k=self.experts_per_token, dim=-1, largest=True, sorted=True
        )
        weights = selected_probabilities / selected_probabilities.sum(dim=-1, keepdim=True).clamp_min(1e-9)

        output = torch.zeros_like(flat)
        for expert_index, expert in enumerate(self.experts):
            token_indices, slots = torch.where(selected_indices == expert_index)
            if token_indices.numel() == 0:
                continue
            expert_output = expert(flat.index_select(0, token_indices))
            contribution = expert_output * weights[token_indices, slots].unsqueeze(-1)
            output = output.index_add(0, token_indices, contribution)

        assignment_counts = torch.bincount(
            selected_indices.reshape(-1), minlength=self.num_experts
        ).to(dtype=probabilities.dtype)
        assignment_fraction = assignment_counts / max(1, selected_indices.numel())
        mean_probability = probabilities.mean(dim=0)
        auxiliary_loss = self.num_experts * torch.sum(mean_probability * assignment_fraction)

        trace = {
            "expert_indices": selected_indices.reshape(*original_shape[:-1], self.experts_per_token),
            "expert_weights": weights.reshape(*original_shape[:-1], self.experts_per_token),
            "load_fraction": assignment_fraction,
        }
        return output.reshape(original_shape), auxiliary_loss, trace


class FrozenBaseWithLoRA(nn.Module):
    """Frozen base module plus a separately trainable low-rank residual adapter."""

    def __init__(
        self,
        base: nn.Module,
        input_dim: int,
        output_dim: int,
        rank: int = 8,
        alpha: float = 16.0,
    ) -> None:
        super().__init__()
        if rank < 1:
            raise ValueError("rank must be positive")
        self.base = base
        for parameter in self.base.parameters():
            parameter.requires_grad_(False)
        self.lora_a = nn.Linear(input_dim, rank, bias=False)
        self.lora_b = nn.Linear(rank, output_dim, bias=False)
        nn.init.kaiming_uniform_(self.lora_a.weight, a=5 ** 0.5)
        nn.init.zeros_(self.lora_b.weight)
        self.scale = alpha / rank

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        return self.base(inputs) + self.lora_b(self.lora_a(inputs)) * self.scale
