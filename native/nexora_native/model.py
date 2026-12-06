"""Small decoder-only Transformer initialized from random weights."""

from dataclasses import asdict, dataclass
import torch
from torch import nn
from torch.nn import functional as F


@dataclass
class NexoraConfig:
    vocab_size: int = 258
    block_size: int = 512
    n_layer: int = 8
    n_head: int = 6
    n_embd: int = 384
    dropout: float = 0.1

    def validate(self) -> None:
        if self.vocab_size < 258:
            raise ValueError("vocab_size must include byte, BOS, and EOS tokens")
        if self.block_size < 8:
            raise ValueError("block_size must be at least 8")
        if self.n_layer < 1 or self.n_head < 1 or self.n_embd < 8:
            raise ValueError("model dimensions must be positive")
        if self.n_embd % self.n_head != 0:
            raise ValueError("n_embd must be divisible by n_head")
        if not 0.0 <= self.dropout < 1.0:
            raise ValueError("dropout must be in [0, 1)")


class CausalSelfAttention(nn.Module):
    def __init__(self, config: NexoraConfig) -> None:
        super().__init__()
        self.n_head = config.n_head
        self.head_dim = config.n_embd // config.n_head
        self.qkv = nn.Linear(config.n_embd, 3 * config.n_embd)
        self.projection = nn.Linear(config.n_embd, config.n_embd)
        self.attention_dropout = config.dropout
        self.residual_dropout = nn.Dropout(config.dropout)

    def forward(self, hidden: torch.Tensor) -> torch.Tensor:
        batch, length, channels = hidden.shape
        query, key, value = self.qkv(hidden).split(channels, dim=-1)
        query = query.view(batch, length, self.n_head, self.head_dim).transpose(1, 2)
        key = key.view(batch, length, self.n_head, self.head_dim).transpose(1, 2)
        value = value.view(batch, length, self.n_head, self.head_dim).transpose(1, 2)
        attended = F.scaled_dot_product_attention(
            query, key, value, is_causal=True,
            dropout_p=self.attention_dropout if self.training else 0.0,
        )
        attended = attended.transpose(1, 2).contiguous().view(batch, length, channels)
        return self.residual_dropout(self.projection(attended))


class TransformerBlock(nn.Module):
    def __init__(self, config: NexoraConfig) -> None:
        super().__init__()
        self.attention_norm = nn.LayerNorm(config.n_embd)
        self.attention = CausalSelfAttention(config)
        self.mlp_norm = nn.LayerNorm(config.n_embd)
        self.mlp = nn.Sequential(
            nn.Linear(config.n_embd, 4 * config.n_embd),
            nn.GELU(),
            nn.Linear(4 * config.n_embd, config.n_embd),
            nn.Dropout(config.dropout),
        )

    def forward(self, hidden: torch.Tensor) -> torch.Tensor:
        hidden = hidden + self.attention(self.attention_norm(hidden))
        return hidden + self.mlp(self.mlp_norm(hidden))


class NexoraNativeModel(nn.Module):
    def __init__(self, config: NexoraConfig) -> None:
        super().__init__()
        config.validate()
        self.config = config
        self.token_embedding = nn.Embedding(config.vocab_size, config.n_embd)
        self.position_embedding = nn.Embedding(config.block_size, config.n_embd)
        self.embedding_dropout = nn.Dropout(config.dropout)
        self.blocks = nn.Sequential(*(TransformerBlock(config) for _ in range(config.n_layer)))
        self.final_norm = nn.LayerNorm(config.n_embd)
        self.language_head = nn.Linear(config.n_embd, config.vocab_size, bias=False)
        self.language_head.weight = self.token_embedding.weight
        self.apply(self._initialize_weights)

    @staticmethod
    def _initialize_weights(module: nn.Module) -> None:
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if module.bias is not None:
                nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    def forward(self, token_ids: torch.Tensor, targets: torch.Tensor | None = None):
        if token_ids.ndim != 2:
            raise ValueError("token_ids must have shape [batch, sequence]")
        batch, length = token_ids.shape
        if length < 1 or length > self.config.block_size:
            raise ValueError("sequence length is outside the configured context window")
        positions = torch.arange(length, device=token_ids.device)
        hidden = self.embedding_dropout(self.token_embedding(token_ids) + self.position_embedding(positions))
        hidden = self.final_norm(self.blocks(hidden))
        logits = self.language_head(hidden)
        loss = None
        if targets is not None:
            if targets.shape != token_ids.shape:
                raise ValueError("targets must have the same shape as token_ids")
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), targets.reshape(-1))
        return logits, loss

    @torch.no_grad()
    def generate(self, token_ids: torch.Tensor, *, max_new_tokens: int = 64,
                 temperature: float = 0.8, top_k: int = 40) -> torch.Tensor:
        if max_new_tokens < 1 or max_new_tokens > 512:
            raise ValueError("max_new_tokens must be between 1 and 512")
        if temperature <= 0:
            raise ValueError("temperature must be greater than zero")
        self.eval()
        for _ in range(max_new_tokens):
            context = token_ids[:, -self.config.block_size:]
            logits, _ = self(context)
            next_logits = logits[:, -1, :] / temperature
            if top_k > 0:
                count = min(top_k, next_logits.size(-1))
                values, _ = torch.topk(next_logits, count)
                next_logits[next_logits < values[:, [-1]]] = float("-inf")
            next_token = torch.multinomial(F.softmax(next_logits, dim=-1), num_samples=1)
            token_ids = torch.cat((token_ids, next_token), dim=1)
            if torch.all(next_token == 257):
                break
        return token_ids


def config_to_dict(config: NexoraConfig) -> dict:
    return asdict(config)
