from __future__ import annotations

"""Train one physically separate Qwen LoRA guard from its role corpus."""

import argparse
import hashlib
import json
import math
import random
from pathlib import Path
from typing import Any

import torch


FIN_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CORPUS_ROOT = FIN_ROOT / "training" / "dual_qwen_v0_1"
DEFAULT_OUTPUT_ROOT = FIN_ROOT / "models" / "dual_qwen_v0_1"


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_file(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def tensor_hash(parameters) -> str:
    result = hashlib.sha256()
    for name, value in sorted(parameters):
        result.update(name.encode("utf-8"))
        result.update(value.detach().cpu().contiguous().float().numpy().tobytes())
    return result.hexdigest()


def directory_hash(root: Path, *, excluded: set[str] | None = None) -> str:
    excluded = excluded or set()
    result = hashlib.sha256()
    for path in sorted(
        row for row in root.rglob("*")
        if row.is_file() and str(row.relative_to(root)).replace("\\", "/") not in excluded
    ):
        result.update(str(path.relative_to(root)).replace("\\", "/").encode("utf-8"))
        result.update(bytes.fromhex(sha256_file(path)))
    return result.hexdigest()


def read_rows(path: Path) -> list[str]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        value = json.loads(line)
        text = str(value.get("text") or "").strip()
        if text:
            rows.append(text)
    return rows


def batches(rows: list[str], *, batch_size: int, generator: random.Random):
    order = list(range(len(rows)))
    generator.shuffle(order)
    for start in range(0, len(order), batch_size):
        yield [rows[index] for index in order[start:start + batch_size]]


@torch.no_grad()
def evaluate(model, tokenizer, rows: list[str], *, max_length: int, limit: int = 32) -> float | None:
    if not rows:
        return None
    model.eval()
    losses = []
    for text in rows[:limit]:
        encoded = tokenizer(
            text,
            return_tensors="pt",
            truncation=True,
            max_length=max_length,
        )
        encoded = {key: value.to(model.device) for key, value in encoded.items()}
        result = model(**encoded, labels=encoded["input_ids"])
        losses.append(float(result.loss.detach().cpu()))
    return sum(losses) / len(losses)


def main() -> None:
    parser = argparse.ArgumentParser(description="Train one Fin Qwen guard LoRA checkpoint.")
    parser.add_argument("--role", required=True, choices=("Q_sys", "Q_dom"))
    parser.add_argument("--base-model", default="Qwen/Qwen3-0.6B")
    parser.add_argument("--corpus-root", type=Path, default=DEFAULT_CORPUS_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--steps", type=int, default=200)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--gradient-accumulation", type=int, default=8)
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--lora-rank", type=int, default=8)
    parser.add_argument("--seed", type=int, default=11)
    parser.add_argument("--run-kind", choices=("CANARY", "BOOTSTRAP", "TRAIN"), default="TRAIN")
    parser.add_argument("--allow-download", action="store_true")
    parser.add_argument("--preflight", action="store_true")
    args = parser.parse_args()

    role_dir = args.corpus_root / args.role
    manifest_path = role_dir / "manifest.json"
    train_path = role_dir / "train.jsonl"
    eval_path = role_dir / "eval.jsonl"
    for path in (manifest_path, train_path, eval_path):
        if not path.is_file():
            raise FileNotFoundError(f"missing role corpus artifact: {path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("guard_role") != args.role:
        raise ValueError("training manifest belongs to a different guard")
    if manifest.get("train_sha256") != sha256_file(train_path):
        raise ValueError("training corpus changed after its manifest was written")
    if manifest.get("eval_sha256") != sha256_file(eval_path):
        raise ValueError("evaluation corpus changed after its manifest was written")

    from transformers import AutoConfig

    local_only = not args.allow_download
    config = AutoConfig.from_pretrained(args.base_model, local_files_only=local_only)
    base_path = Path(args.base_model)
    base_weight = base_path / "model.safetensors" if base_path.is_dir() else None
    preflight = {
        "schema": "fin-qwen-guard-training-preflight-v0.1",
        "role": args.role,
        "base_model": args.base_model,
        "base_architecture": list(getattr(config, "architectures", []) or []),
        "base_declared_parameters": getattr(config, "num_parameters", None),
        "hidden_size": getattr(config, "hidden_size", None),
        "layers": getattr(config, "num_hidden_layers", None),
        "attention_heads": getattr(config, "num_attention_heads", None),
        "manifest_sha256": sha256_file(manifest_path),
        "train_sha256": sha256_file(train_path),
        "eval_sha256": sha256_file(eval_path),
        "device": "cuda" if torch.cuda.is_available() else "cpu",
        "cuda_device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "base_weight_sha256": sha256_file(base_weight) if base_weight and base_weight.is_file() else None,
    }
    if args.preflight:
        print(json.dumps(preflight, indent=2))
        return

    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    tokenizer = AutoTokenizer.from_pretrained(args.base_model, local_files_only=local_only)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        local_files_only=local_only,
        dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
    )
    if torch.cuda.is_available():
        model = model.cuda()
    model.config.use_cache = False
    model.gradient_checkpointing_enable()
    lora = LoraConfig(
        r=args.lora_rank,
        lora_alpha=2 * args.lora_rank,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=("q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"),
    )
    model = get_peft_model(model, lora)
    trainable = [(name, value) for name, value in model.named_parameters() if value.requires_grad]
    before_hash = tensor_hash(trainable)
    train_rows = read_rows(train_path)
    eval_rows = read_rows(eval_path)
    if not train_rows:
        raise RuntimeError("empty training corpus")
    before_eval = evaluate(model, tokenizer, eval_rows, max_length=args.max_length)
    optimizer = torch.optim.AdamW((value for _, value in trainable), lr=args.lr)
    generator = random.Random(args.seed)
    model.train()
    optimizer.zero_grad(set_to_none=True)
    step = 0
    micro_step = 0
    last_loss = math.nan
    while step < args.steps:
        for batch in batches(train_rows, batch_size=args.batch_size, generator=generator):
            encoded = tokenizer(
                batch,
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=args.max_length,
            )
            encoded = {key: value.to(model.device) for key, value in encoded.items()}
            labels = encoded["input_ids"].clone()
            labels[encoded.get("attention_mask", torch.ones_like(labels)) == 0] = -100
            result = model(**encoded, labels=labels)
            loss = result.loss / args.gradient_accumulation
            loss.backward()
            last_loss = float(result.loss.detach().cpu())
            micro_step += 1
            if micro_step % args.gradient_accumulation:
                continue
            torch.nn.utils.clip_grad_norm_((value for _, value in trainable), 1.0)
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)
            step += 1
            if step == 1 or step % 25 == 0 or step == args.steps:
                print(f"{args.role} step {step}/{args.steps} loss {last_loss:.6f}", flush=True)
            if step >= args.steps:
                break

    after_hash = tensor_hash(trainable)
    after_eval = evaluate(model, tokenizer, eval_rows, max_length=args.max_length)
    output = args.output_root / args.role
    output.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(output, safe_serialization=True)
    tokenizer.save_pretrained(output / "tokenizer")
    adapter_model_path = output / "adapter_model.safetensors"
    weight_changed = before_hash != after_hash
    receipt = {
        "schema": "fin-qwen-guard-lora-training-receipt-v0.1",
        "status": f"{args.run_kind}_SEPARATE_GUARD_ADAPTER_WEIGHT_CHANGED" if weight_changed else "NO_WEIGHT_CHANGE",
        "role": args.role,
        "run_kind": args.run_kind,
        "deployment_eligible": False,
        "deployment_gate": "typed-face qualification plus closed world-cut qualification is still required",
        "preflight": preflight,
        "training": {
            "steps": args.steps,
            "batch_size": args.batch_size,
            "gradient_accumulation": args.gradient_accumulation,
            "max_length": args.max_length,
            "learning_rate": args.lr,
            "last_loss": last_loss,
            "eval_loss_before": before_eval,
            "eval_loss_after": after_eval,
        },
        "parameters": {
            "total": sum(value.numel() for value in model.parameters()),
            "trainable": sum(value.numel() for _, value in trainable),
            "lora_rank": args.lora_rank,
        },
        "lineage": {
            "base_model": args.base_model,
            "training_manifest": str(manifest_path.resolve()),
            "training_manifest_sha256": sha256_file(manifest_path),
            "adapter_before_sha256": before_hash,
            "adapter_after_sha256": after_hash,
            "adapter_model_sha256": sha256_file(adapter_model_path),
            "adapter_artifact_set_sha256": directory_hash(
                output, excluded={"training-receipt.json"},
            ),
        },
        "authority": "generated adapter weights remain non-evidentiary; the deterministic warden and Factorio grade them",
    }
    receipt_path = output / "training-receipt.json"
    receipt_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": receipt["status"],
        "role": args.role,
        "output": str(output.resolve()),
        "trainable_parameters": receipt["parameters"]["trainable"],
        "eval_loss_before": before_eval,
        "eval_loss_after": after_eval,
    }, indent=2))


if __name__ == "__main__":
    main()
