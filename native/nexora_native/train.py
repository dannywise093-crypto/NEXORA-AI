"""Train the NEXORA decoder-only prototype from scratch on licensed JSONL text."""

import argparse
import json
import random
from pathlib import Path

import torch
from torch import Tensor

from .model import NexoraConfig, NexoraNativeModel, config_to_dict
from .tokenizer import ByteTokenizer


def load_tier_config(config_path: Path, tier: str) -> NexoraConfig:
    payload = json.loads(config_path.read_text(encoding="utf-8"))
    try:
        settings = payload["tiers"][tier]
        tokenizer = payload["tokenizer"]
    except (KeyError, TypeError) as exc:
        raise ValueError(f"Unknown or invalid model tier: {tier}") from exc
    if tokenizer.get("type") != "utf8-byte-baseline":
        raise ValueError("This trainer only supports utf8-byte-baseline")
    config = NexoraConfig(
        vocab_size=int(tokenizer["vocab_size"]),
        block_size=int(settings["block_size"]),
        n_layer=int(settings["n_layer"]),
        n_head=int(settings["n_head"]),
        n_embd=int(settings["n_embd"]),
        dropout=float(settings.get("dropout", 0.1)),
    )
    config.validate()
    return config


def load_corpus(path: Path, tokenizer: ByteTokenizer) -> Tensor:
    token_ids: list[int] = []
    with path.open("r", encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on line {line_number}") from exc
            text = record.get("text") if isinstance(record, dict) else None
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"Line {line_number} must contain a non-empty text field")
            token_ids.extend(tokenizer.encode(text))
    if not token_ids:
        raise ValueError("The training corpus contains no text records")
    return torch.tensor(token_ids, dtype=torch.long)


def get_batch(data: Tensor, batch_size: int, block_size: int, device: torch.device):
    if data.numel() <= block_size + 1:
        raise ValueError("Corpus must contain more tokens than block_size + 1")
    starts = torch.randint(0, data.numel() - block_size - 1, (batch_size,))
    inputs = torch.stack([data[start:start + block_size] for start in starts])
    targets = torch.stack([data[start + 1:start + block_size + 1] for start in starts])
    return inputs.to(device), targets.to(device)


def evaluate(model: NexoraNativeModel, train_data: Tensor, val_data: Tensor,
             batch_size: int, device: torch.device) -> dict[str, float]:
    model.eval()
    results = {}
    with torch.no_grad():
        for name, data in (("train", train_data), ("validation", val_data)):
            losses = []
            for _ in range(10):
                x, y = get_batch(data, batch_size, model.config.block_size, device)
                _, loss = model(x, y)
                if loss is not None:
                    losses.append(float(loss.item()))
            results[name] = sum(losses) / max(1, len(losses))
    model.train()
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Train a NEXORA native model from scratch.")
    parser.add_argument("--data", type=Path, required=True, help="Licensed JSONL corpus; each line contains a text field.")
    parser.add_argument("--config", type=Path, default=Path("configs/model-family.json"))
    parser.add_argument("--tier", choices=("free", "medium", "high", "max"), default="free")
    parser.add_argument("--steps", type=int, default=2000)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--eval-interval", type=int, default=100)
    parser.add_argument("--output", type=Path, default=Path("artifacts/nexora-free.pt"))
    args = parser.parse_args()
    if args.steps < 1 or args.batch_size < 1 or args.eval_interval < 1 or args.learning_rate <= 0:
        parser.error("steps, batch-size, eval-interval, and learning-rate must be positive")

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        device = torch.device("cuda")
    elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        device = torch.device("mps")
    else:
        device = torch.device("cpu")

    config = load_tier_config(args.config, args.tier)
    tokenizer = ByteTokenizer()
    all_tokens = load_corpus(args.data, tokenizer)
    split_at = int(all_tokens.numel() * 0.95)
    if split_at <= config.block_size + 1 or all_tokens.numel() - split_at <= config.block_size + 1:
        raise ValueError("Corpus is too small for the configured context window and train/validation split")
    train_data, val_data = all_tokens[:split_at], all_tokens[split_at:]

    model = NexoraNativeModel(config).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate)
    parameter_count = sum(parameter.numel() for parameter in model.parameters())
    print(f"Training NEXORA {args.tier} from random initialization on {device}; parameters={parameter_count:,}; tokens={all_tokens.numel():,}")

    for step in range(1, args.steps + 1):
        model.train()
        x, y = get_batch(train_data, args.batch_size, config.block_size, device)
        _, loss = model(x, y)
        if loss is None:
            raise RuntimeError("Training loss was not computed")
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if step == 1 or step % args.eval_interval == 0 or step == args.steps:
            metrics = evaluate(model, train_data, val_data, args.batch_size, device)
            print(f"step={step} train_loss={metrics['train']:.4f} validation_loss={metrics['validation']:.4f}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    torch.save({
        "format": "nexora-native-checkpoint-v1",
        "tier": args.tier,
        "model_id": f"nexora-{args.tier}",
        "config": config_to_dict(config),
        "model_state_dict": model.cpu().state_dict(),
        "training": {
            "steps": args.steps,
            "seed": args.seed,
            "learning_rate": args.learning_rate,
            "batch_size": args.batch_size,
            "device": str(device),
            "train_tokens": int(train_data.numel()),
            "validation_tokens": int(val_data.numel()),
            "objective": "causal_next_token_prediction",
        },
    }, args.output)
    print(f"Saved NEXORA checkpoint: {args.output}")


if __name__ == "__main__":
    main()
