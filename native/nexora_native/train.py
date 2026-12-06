"""Reproducible NEXORA Free-model pretraining from random initialization."""
import argparse
import hashlib
import json
import math
import random
from pathlib import Path

import torch
from torch import Tensor

from .model import NexoraConfig, NexoraNativeModel, config_to_dict
from .tokenizer import load_tokenizer
from .audit_corpus import validate_approval


def load_tier_config(config_path: Path, tier: str, tokenizer):
    payload=json.loads(config_path.read_text(encoding="utf-8"))
    try:
        settings=payload["tiers"][tier]
    except (KeyError,TypeError) as exc:
        raise ValueError(f"Unknown model tier: {tier}") from exc
    config=NexoraConfig(vocab_size=tokenizer.vocab_size,block_size=int(settings["block_size"]),
        n_layer=int(settings["n_layer"]),n_head=int(settings["n_head"]),n_embd=int(settings["n_embd"]),
        dropout=float(settings.get("dropout",0.1)),bos_token_id=tokenizer.bos_token_id,eos_token_id=tokenizer.eos_token_id)
    config.validate()
    return config


def load_documents(path: Path, tokenizer) -> list[list[int]]:
    documents=[]
    with path.open("r",encoding="utf-8") as source:
        for line_no,line in enumerate(source,1):
            if not line.strip():
                continue
            try:
                record=json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on line {line_no}") from exc
            text=record.get("text") if isinstance(record,dict) else None
            if not isinstance(text,str) or not text.strip():
                raise ValueError(f"Line {line_no} needs non-empty text")
            ids=tokenizer.encode(text)
            if len(ids)>1:
                documents.append(ids)
    if len(documents)<2:
        raise ValueError("At least two non-empty documents are required for a document-level train/validation split")
    return documents


def split_documents(documents: list[list[int]], validation_fraction: float, seed: int):
    if not 0.01<=validation_fraction<=0.5:
        raise ValueError("validation_fraction must be between 0.01 and 0.5")
    order=list(range(len(documents)))
    random.Random(seed).shuffle(order)
    val_count=max(1,min(len(order)-1,round(len(order)*validation_fraction)))
    val_ids=set(order[:val_count])
    train=[token for i,doc in enumerate(documents) if i not in val_ids for token in doc]
    validation=[token for i,doc in enumerate(documents) if i in val_ids for token in doc]
    return torch.tensor(train,dtype=torch.long),torch.tensor(validation,dtype=torch.long)


def get_batch(data: Tensor,batch_size: int,block_size: int,device: torch.device):
    if data.numel()<=block_size+1:
        raise ValueError("Each split must contain more tokens than block_size + 1")
    starts=torch.randint(0,data.numel()-block_size-1,(batch_size,))
    x=torch.stack([data[s:s+block_size] for s in starts])
    y=torch.stack([data[s+1:s+block_size+1] for s in starts])
    return x.to(device),y.to(device)


@torch.no_grad()
def evaluate(model, data: Tensor, batch_size: int, batches: int, device):
    model.eval()
    losses=[]
    for _ in range(batches):
        x,y=get_batch(data,batch_size,model.config.block_size,device)
        _,loss=model(x,y)
        losses.append(float(loss.item()))
    mean_loss=sum(losses)/len(losses)
    return {"loss":mean_loss,"perplexity":math.exp(min(mean_loss,20.0))}


def main():
    parser=argparse.ArgumentParser(description="Train the NEXORA Free base model from random initialization.")
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--config",type=Path,default=Path("configs/model-family.json"))
    parser.add_argument("--tier",choices=("free",),default="free")
    parser.add_argument("--tokenizer-type",choices=("bpe-bytelevel","utf8-byte-baseline"),default="bpe-bytelevel")
    parser.add_argument("--tokenizer-file",type=Path,default=Path("artifacts/tokenizer.json"))
    parser.add_argument("--corpus-manifest",type=Path,default=None)
    parser.add_argument("--audit-report",type=Path,required=True,help="Aggregate corpus audit JSON")
    parser.add_argument("--approval-record",type=Path,required=True,help="Human-reviewed corpus approval JSON")
    parser.add_argument("--steps",type=int,default=5000)
    parser.add_argument("--batch-size",type=int,default=8)
    parser.add_argument("--learning-rate",type=float,default=3e-4)
    parser.add_argument("--seed",type=int,default=42)
    parser.add_argument("--eval-interval",type=int,default=250)
    parser.add_argument("--eval-batches",type=int,default=20)
    parser.add_argument("--validation-fraction",type=float,default=0.05)
    parser.add_argument("--output",type=Path,default=Path("artifacts/nexora-free.pt"))
    parser.add_argument("--metrics",type=Path,default=Path("artifacts/nexora-free-training.jsonl"))
    args=parser.parse_args()
    if min(args.steps,args.batch_size,args.eval_interval,args.eval_batches)<1 or args.learning_rate<=0:
        parser.error("steps, batch size, evaluation settings, and learning rate must be positive")
    random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)
    device=torch.device("cuda" if torch.cuda.is_available() else "mps" if hasattr(torch.backends,"mps") and torch.backends.mps.is_available() else "cpu")
    tokenizer=load_tokenizer(args.tokenizer_type,args.tokenizer_file if args.tokenizer_type=="bpe-bytelevel" else None)
    config=load_tier_config(args.config,args.tier,tokenizer)
    approval=validate_approval(args.data,args.audit_report,args.approval_record)
    documents=load_documents(args.data,tokenizer)
    train_data,val_data=split_documents(documents,args.validation_fraction,args.seed)
    if train_data.numel()<=config.block_size+1 or val_data.numel()<=config.block_size+1:
        raise ValueError("Corpus is too small for this context length and document-level validation split")
    model=NexoraNativeModel(config).to(device)
    optimizer=torch.optim.AdamW(model.parameters(),lr=args.learning_rate,betas=(0.9,0.95),weight_decay=0.1)
    parameter_count=sum(p.numel() for p in model.parameters())
    corpus_sha=hashlib.sha256(args.data.read_bytes()).hexdigest()
    manifest=json.loads(args.corpus_manifest.read_text(encoding="utf-8")) if args.corpus_manifest else None
    tokenizer_json=tokenizer.backend.to_str() if args.tokenizer_type=="bpe-bytelevel" else None
    tokenizer_sha=hashlib.sha256(args.tokenizer_file.read_bytes()).hexdigest() if tokenizer_json else None
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.metrics.parent.mkdir(parents=True,exist_ok=True)
    best_val=float("inf")
    print(f"NEXORA {args.tier} from-scratch pretraining | {device} | {parameter_count:,} parameters | {len(documents):,} documents")
    with args.metrics.open("w",encoding="utf-8") as log:
        for step in range(1,args.steps+1):
            model.train()
            x,y=get_batch(train_data,args.batch_size,config.block_size,device)
            _,loss=model(x,y)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.0)
            optimizer.step()
            if step==1 or step%args.eval_interval==0 or step==args.steps:
                train_metrics=evaluate(model,train_data,args.batch_size,args.eval_batches,device)
                val_metrics=evaluate(model,val_data,args.batch_size,args.eval_batches,device)
                row={"step":step,"train_loss":train_metrics["loss"],"train_perplexity":train_metrics["perplexity"],
                    "validation_loss":val_metrics["loss"],"validation_perplexity":val_metrics["perplexity"]}
                log.write(json.dumps(row)+"\n")
                log.flush()
                print(json.dumps(row))
                if val_metrics["loss"]<best_val:
                    best_val=val_metrics["loss"]
                    checkpoint={"format":"nexora-native-checkpoint-v1","tier":"free","model_id":"nexora-free",
                        "config":config_to_dict(config),"model_state_dict":model.cpu().state_dict(),
                        "tokenizer":{"type":args.tokenizer_type,"json":tokenizer_json,"sha256":tokenizer_sha},
                        "data":{"corpus_sha256":corpus_sha,"corpus_manifest":manifest,"audit_report_sha256":hashlib.sha256(args.audit_report.read_bytes()).hexdigest(),"human_approval":approval,
                            "document_count":len(documents),"validation_fraction":args.validation_fraction},
                        "training":{"step":step,"target_steps":args.steps,"seed":args.seed,"learning_rate":args.learning_rate,
                            "batch_size":args.batch_size,"device":str(device),"train_tokens":int(train_data.numel()),
                            "validation_tokens":int(val_data.numel()),"objective":"causal_next_token_prediction",
                            "parameter_count":parameter_count,"best_validation_loss":best_val,
                            "best_validation_perplexity":val_metrics["perplexity"]}}
                    torch.save(checkpoint,args.output)
                    model.to(device)
                    print(f"Saved best checkpoint at step {step}: {args.output}")
    print("Training run complete. Review held-out metrics and run the evaluation suite before using this checkpoint.")


if __name__=="__main__":
    main()
