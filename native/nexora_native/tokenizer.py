"""NEXORA tokenizer interfaces: byte baseline and trainable BPE tokenizer."""
from pathlib import Path
import json

class ByteTokenizer:
    vocab_size = 258
    bos_token_id = 256
    eos_token_id = 257
    tokenizer_type = "utf8-byte-baseline"
    def encode(self, text: str, *, add_special_tokens: bool = True) -> list[int]:
        if not isinstance(text, str): raise TypeError("text must be a string")
        ids = list(text.encode("utf-8"))
        return [self.bos_token_id, *ids, self.eos_token_id] if add_special_tokens else ids
    def decode(self, token_ids: list[int], *, skip_special_tokens: bool = True) -> str:
        if not isinstance(token_ids, list): raise TypeError("token_ids must be a list")
        output = bytearray()
        for token_id in token_ids:
            if isinstance(token_id, bool) or not isinstance(token_id, int): raise TypeError("token IDs must be integers")
            if 0 <= token_id <= 255: output.append(token_id)
            elif token_id in (self.bos_token_id, self.eos_token_id) and skip_special_tokens: continue
            else: raise ValueError(f"token ID outside vocabulary: {token_id}")
        return output.decode("utf-8", errors="replace")

class BPETokenizer:
    tokenizer_type = "bpe-bytelevel"
    def __init__(self, backend):
        self.backend = backend
        self.vocab_size = backend.get_vocab_size()
        self.bos_token_id = backend.token_to_id("[BOS]")
        self.eos_token_id = backend.token_to_id("[EOS]")
        if self.bos_token_id is None or self.eos_token_id is None: raise ValueError("BPE tokenizer requires BOS/EOS")
    def encode(self, text: str, *, add_special_tokens: bool = True) -> list[int]:
        if not isinstance(text, str): raise TypeError("text must be a string")
        ids = self.backend.encode(text).ids
        return [self.bos_token_id, *ids, self.eos_token_id] if add_special_tokens else ids
    def decode(self, token_ids: list[int], *, skip_special_tokens: bool = True) -> str:
        return self.backend.decode(token_ids, skip_special_tokens=skip_special_tokens)
    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True); self.backend.save(str(path))
    @classmethod
    def train(cls, corpus_path: Path, output_path: Path, vocab_size: int = 16000, min_frequency: int = 2, limit: int | None = None):
        try:
            from tokenizers import Tokenizer, models, pre_tokenizers, decoders, trainers
        except ImportError as exc: raise RuntimeError("Install native/requirements.txt to train BPE") from exc
        if vocab_size < 512 or min_frequency < 1: raise ValueError("vocab_size must be >=512 and min_frequency >=1")
        def lines():
            count = 0
            with corpus_path.open("r", encoding="utf-8") as source:
                for line in source:
                    if not line.strip(): continue
                    row = json.loads(line); value = row.get("text") if isinstance(row, dict) else None
                    if not isinstance(value, str) or not value.strip(): raise ValueError("Corpus line lacks non-empty text")
                    yield value; count += 1
                    if limit is not None and count >= limit: break
        backend = Tokenizer(models.BPE(unk_token="[UNK]"))
        backend.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
        backend.decoder = decoders.ByteLevel()
        trainer = trainers.BpeTrainer(vocab_size=vocab_size, min_frequency=min_frequency,
            special_tokens=["[UNK]", "[BOS]", "[EOS]", "[PAD]"], initial_alphabet=pre_tokenizers.ByteLevel.alphabet())
        backend.train_from_iterator(lines(), trainer=trainer)
        result = cls(backend); result.save(output_path); return result
    @classmethod
    def load(cls, path: Path):
        from tokenizers import Tokenizer
        return cls(Tokenizer.from_file(str(path)))

def load_tokenizer(tokenizer_type: str, path: Path | None = None):
    if tokenizer_type == "utf8-byte-baseline": return ByteTokenizer()
    if tokenizer_type == "bpe-bytelevel":
        if path is None: raise ValueError("BPE tokenizer path is required")
        return BPETokenizer.load(path)
    raise ValueError(f"Unsupported tokenizer type: {tokenizer_type}")
