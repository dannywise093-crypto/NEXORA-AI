"""Private HTTP serving prototype for trained NEXORA-native checkpoints."""
import os, secrets
from pathlib import Path
from typing import Any
import torch
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from .model import NexoraConfig, NexoraNativeModel
from .tokenizer import ByteTokenizer, BPETokenizer

app=FastAPI(title="NEXORA Native Runtime",version="0.2.0")
_model: NexoraNativeModel|None=None
_tokenizer=ByteTokenizer()
_device=torch.device("cuda" if torch.cuda.is_available() else "mps" if hasattr(torch.backends,"mps") and torch.backends.mps.is_available() else "cpu")
_model_id="nexora-free"

class Message(BaseModel):
    role: str=Field(pattern="^(system|user|assistant)$")
    content: str=Field(min_length=1,max_length=8000)
class ChatRequest(BaseModel):
    model: str="nexora-free"
    messages: list[Message]=Field(min_length=1,max_length=16)
    max_tokens: int=Field(default=64,ge=1,le=128)
    temperature: float=Field(default=0.8,gt=0.0,le=2.0)

def load_checkpoint():
    global _model,_model_id,_tokenizer
    checkpoint_path=os.getenv("NEXORA_FREE_CHECKPOINT","").strip()
    if not checkpoint_path: return
    path=Path(checkpoint_path)
    if not path.is_file(): raise RuntimeError("NEXORA_FREE_CHECKPOINT does not point to a checkpoint file")
    payload: dict[str,Any]=torch.load(path,map_location=_device,weights_only=True)
    if payload.get("format")!="nexora-native-checkpoint-v1" or payload.get("tier")!="free":
        raise RuntimeError("Checkpoint is not a supported NEXORA Free native artifact")
    tokenizer_data=payload.get("tokenizer",{})
    if tokenizer_data.get("type")=="bpe-bytelevel":
        try:
            from tokenizers import Tokenizer
            backend=Tokenizer.from_str(tokenizer_data["json"])
            _tokenizer=BPETokenizer(backend)
        except Exception as exc: raise RuntimeError("Checkpoint contains an invalid embedded tokenizer") from exc
    elif tokenizer_data.get("type") in (None,"utf8-byte-baseline"):
        _tokenizer=ByteTokenizer()
    else: raise RuntimeError("Checkpoint tokenizer type is unsupported")
    config=NexoraConfig(**payload["config"])
    if config.vocab_size!=_tokenizer.vocab_size or config.bos_token_id!=_tokenizer.bos_token_id or config.eos_token_id!=_tokenizer.eos_token_id:
        raise RuntimeError("Checkpoint model and tokenizer configuration do not match")
    _model=NexoraNativeModel(config).to(_device)
    _model.load_state_dict(payload["model_state_dict"]); _model.eval()
    _model_id=str(payload.get("model_id","nexora-free"))

@app.on_event("startup")
def startup(): load_checkpoint()

@app.get("/health")
def health():
    return {"service":"nexora-native-runtime","status":"ready" if _model is not None else "checkpoint_missing",
        "model":_model_id if _model is not None else None,"device":str(_device),
        "native_weights_loaded":_model is not None,"tokenizer":getattr(_tokenizer,"tokenizer_type","unknown")}

@app.post("/v1/chat/completions")
def chat_completion(payload: ChatRequest,authorization: str|None=Header(default=None)):
    expected=os.getenv("NEXORA_RUNTIME_TOKEN","")
    supplied=authorization[7:].strip() if authorization and authorization.startswith("Bearer ") else ""
    if not expected or not supplied or not secrets.compare_digest(supplied,expected):
        raise HTTPException(status_code=401,detail="Valid NEXORA runtime bearer token required")
    if payload.model not in ("nexora-free","nexora-free-native-prototype"):
        raise HTTPException(status_code=404,detail="Requested native model is not available on this runtime")
    if _model is None: raise HTTPException(status_code=503,detail="NEXORA Free native checkpoint is not loaded")
    if payload.messages[-1].role!="user": raise HTTPException(status_code=400,detail="Latest message must have role 'user'")
    prompt="\n".join(f"{m.role.upper()}: {m.content}" for m in payload.messages)+"\nASSISTANT:"
    encoded=[_tokenizer.bos_token_id,*_tokenizer.encode(prompt,add_special_tokens=False)]
    token_ids=torch.tensor([encoded],dtype=torch.long,device=_device)
    if token_ids.size(1)>_model.config.block_size: token_ids=token_ids[:,-_model.config.block_size:]
    prompt_tokens=int(token_ids.size(1))
    with torch.no_grad(): generated=_model.generate(token_ids,max_new_tokens=payload.max_tokens,temperature=payload.temperature)
    completion=_tokenizer.decode(generated[0,prompt_tokens:].tolist()).strip()
    if not completion: raise HTTPException(status_code=502,detail="Native model generated an empty completion")
    completion_tokens=len(_tokenizer.encode(completion,add_special_tokens=False))
    return {"id":"chatcmpl_nexora_native_"+secrets.token_hex(12),"object":"chat.completion","model":_model_id,
        "choices":[{"index":0,"message":{"role":"assistant","content":completion},"finish_reason":"stop"}],
        "usage":{"prompt_tokens":prompt_tokens,"completion_tokens":completion_tokens,"total_tokens":prompt_tokens+completion_tokens},
        "nexora":{"runtime":"nexora-native","weights_loaded":True,"instruction_tuned":False}}
