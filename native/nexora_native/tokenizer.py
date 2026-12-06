"""A deterministic UTF-8 byte tokenizer for the first training prototype."""

class ByteTokenizer:
    vocab_size = 258
    bos_token_id = 256
    eos_token_id = 257

    def encode(self, text: str, *, add_special_tokens: bool = True) -> list[int]:
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        token_ids = list(text.encode("utf-8"))
        return [self.bos_token_id, *token_ids, self.eos_token_id] if add_special_tokens else token_ids

    def decode(self, token_ids: list[int], *, skip_special_tokens: bool = True) -> str:
        if not isinstance(token_ids, list):
            raise TypeError("token_ids must be a list of integers")
        output = bytearray()
        for token_id in token_ids:
            if isinstance(token_id, bool) or not isinstance(token_id, int):
                raise TypeError("every token ID must be an integer")
            if 0 <= token_id <= 255:
                output.append(token_id)
            elif token_id in (self.bos_token_id, self.eos_token_id) and skip_special_tokens:
                continue
            else:
                raise ValueError(f"token ID outside vocabulary: {token_id}")
        return output.decode("utf-8", errors="replace")
