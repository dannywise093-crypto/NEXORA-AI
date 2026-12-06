"""Evaluate a NEXORA native checkpoint on a separate prepared JSONL corpus."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import torch

from .model import NexoraConfig, NexoraNativeModel
from .tokenizer import ByteTokenizer, BPETokenizer


def load_embedded_tokenizer(metadata):
    kind=metadata.get("type")
    if kind=="utf8-byte-baseline":
        return ByteTokenizer()
    if kind=="bpe-bytelevel":
        from tokenizers import Tokenizer
        raw=metadata.get("json")
        if not raw:
            raise ValueError("Checkpoint does not contain its BPE tokenizer JSON")
        tokenizer=BPETokenizer(Tokenizer.from_str(raw))
        if metadata.get("sha256") is None:
            raise ValueError("Checkpoint is missing tokenizer fingerprint")
        return tokenizer
    raise ValueError(f"Unsupported checkpoint tokenizer: {kind}")


def encode_eval_corpus(path: Path, tokenizer):
    ids=[]
    documents=0
    with path.open("r",encoding="utf-8") as source:
        for line_no,line in enumerate(source,1):
            if not line.strip():
                continue
            try:
                row=json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on evaluation line {line_no}") from exc
            text=row.get("text") if isinstance(row,dict) else None
            if not isinstance(text,str) or not text.strip():
                raise ValueError(f"Evaluation line {line_no} has no text")
            ids.extend(tokenizer.encode(text))
            documents+=1
    if documents<1:
        raise ValueError("Evaluation corpus is empty")
    return torch.tensor(ids,dtype=torch.long),documents


@torch.no_grad()
def score(model,tokens,device):
    block=model.config.block_size
    if tokens.numel()<=1:
        raise ValueError("Evaluation corpus needs at least two tokens")
    total_loss=0.0
    total_tokens=0
    model.eval()
    # Non-overlapping input windows with the next token as the target.
    for start in range(0,tokens.numel()-1,block):
        segment=tokens[start:min(start+block+1,tokens.numel())]
        if segment.numel()<2:
            continue
        x=segment[:-1].unsqueeze(0).to(device)
        y=segment[1:].unsqueeze(0).to(device)
        _,loss=model(x,y)
        count=int(y.numel())
        total_loss+=float(loss.item())*count
        total_tokens+=count
    mean=total_loss/total_tokens
    return {"loss":mean,"perplexity":math.exp(min(mean,20.0)),"scored_tokens":total_tokens}


def main():
    parser=argparse.ArgumentParser(description="Evaluate a NEXORA checkpoint on held-out data.")
    parser.add_argument("--checkpoint",type=Path,required=True)
    parser.add_argument("--data",type=Path,required=True,help="Separate prepared JSONL evaluation corpus.")
    parser.add_argument("--output",type=Path,default=Path("artifacts/nexora-evaluation.json"))
    args=parser.parse_args()
    if not args.checkpoint.is_file() or not args.data.is_file():
        parser.error("checkpoint and evaluation corpus must exist")
    device=torch.device("cuda" if torch.cuda.is_available() else "mps" if hasattr(torch.backends,"mps") and torch.backends.mps.is_available() else "cpu")
    checkpoint=torch.load(args.checkpoint,map_location=device,weights_only=True)
    if checkpoint.get("format")!="nexora-native-checkpoint-v1":
        raise ValueError("Unsupported checkpoint format")
    tokenizer=load_embedded_tokenizer(checkpoint.get("tokenizer",{}))
    config=NexoraConfig(**checkpoint["config"])
    if config.vocab_size!=tokenizer.vocab_size:
        raise ValueError("Checkpoint vocabulary and tokenizer size do not match")
    model=NexoraNativeModel(config).to(device)
    model.load_state_dict(checkpoint["model_state_dict"])
    tokens,documents=encode_eval_corpus(args.data,tokenizer)
    metrics=score(model,tokens,device)
    report={"format":"nexora-evaluation-report-v1","model_id":checkpoint.get("model_id"),
        "checkpoint_sha256":hashlib.sha256(args.checkpoint.read_bytes()).hexdigest(),
        "evaluation_corpus_sha256":hashlib.sha256(args.data.read_bytes()).hexdigest(),
        "evaluation_documents":documents,"device":str(device),"metrics":metrics,
        "note":"Perplexity measures next-token prediction on this corpus; it is not a measure of instruction following, reasoning, factuality, or safety."}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
