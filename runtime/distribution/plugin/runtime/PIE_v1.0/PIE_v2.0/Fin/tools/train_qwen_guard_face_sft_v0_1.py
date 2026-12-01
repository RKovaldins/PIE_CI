from __future__ import annotations

"""Continue one Fin Qwen guard adapter on typed, falsifiable faces."""

import argparse
import hashlib
import json
import math
import random
import statistics
from pathlib import Path
from typing import Any, Iterable

import torch


FIN_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CORPUS_ROOT = FIN_ROOT / "training" / "dual_qwen_v0_1"
DEFAULT_START_ROOT = FIN_ROOT / "models" / "dual_qwen_v0_1_canary"
DEFAULT_OUTPUT_ROOT = FIN_ROOT / "models" / "dual_qwen_v0_1_bootstrap"


def sha256_file(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def tensor_hash(parameters: Iterable[tuple[str, torch.Tensor]]) -> str:
    result = hashlib.sha256()
    for name, value in sorted(parameters):
        result.update(name.encode("utf-8"))
        result.update(value.detach().cpu().contiguous().float().numpy().tobytes())
    return result.hexdigest()


def directory_hash(root: Path, *, excluded: set[str] | None = None) -> str:
    excluded = excluded or set()
    result = hashlib.sha256()
    for path in sorted(row for row in root.rglob("*") if row.is_file()):
        relative = str(path.relative_to(root)).replace("\\", "/")
        if relative in excluded:
            continue
        result.update(relative.encode("utf-8"))
        result.update(bytes.fromhex(sha256_file(path)))
    return result.hexdigest()


def read_rows(path: Path) -> list[list[dict[str, str]]]:
    rows: list[list[dict[str, str]]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        value = json.loads(line)
        messages = value.get("messages") or []
        if (
            len(messages) == 3
            and [row.get("role") for row in messages] == ["system", "user", "assistant"]
            and all(isinstance(row.get("content"), str) for row in messages)
        ):
            rows.append(messages)
    return rows


def _token_list(value: Any) -> list[int]:
    if isinstance(value, dict) or hasattr(value, "keys"):
        value = value["input_ids"]
    if hasattr(value, "tolist"):
        value = value.tolist()
    if value and isinstance(value[0], list):
        value = value[0]
    return [int(row) for row in value]


def encode_sft(tokenizer: Any, messages: list[dict[str, str]], *, max_length: int) -> dict[str, list[int]]:
    """Mask system/user tokens so only the typed assistant face is learned."""
    if len(messages) != 3 or messages[-1].get("role") != "assistant":
        raise ValueError("typed-face SFT requires system, user, assistant messages")
    prompt = _token_list(tokenizer.apply_chat_template(
        messages[:-1], tokenize=True, add_generation_prompt=True, enable_thinking=False,
    ))
    complete = _token_list(tokenizer.apply_chat_template(
        messages, tokenize=True, add_generation_prompt=False, enable_thinking=False,
    ))
    if len(complete) <= len(prompt):
        raise ValueError("chat template produced no assistant completion tokens")
    if complete[:len(prompt)] != prompt:
        raise ValueError("assistant completion is not a suffix of the prompt chat template")
    if len(complete) > max_length:
        raise ValueError(
            "typed-face row exceeds max_length; truncation is forbidden because the "
            f"question/face relation would be destroyed ({len(complete)} > {max_length})"
        )
    labels = [-100] * len(prompt) + complete[len(prompt):]
    return {"input_ids": complete, "labels": labels, "attention_mask": [1] * len(complete)}


def token_budget_report(
    tokenizer: Any,
    rows: list[list[dict[str, str]]],
    *,
    max_length: int,
    split: str,
) -> dict[str, Any]:
    """Prove that every question and complete typed face fits before training."""
    lengths: list[int] = []
    prompt_lengths: list[int] = []
    assistant_lengths: list[int] = []
    oversized: list[dict[str, int]] = []
    for index, messages in enumerate(rows):
        prompt = _token_list(tokenizer.apply_chat_template(
            messages[:-1], tokenize=True, add_generation_prompt=True, enable_thinking=False,
        ))
        complete = _token_list(tokenizer.apply_chat_template(
            messages, tokenize=True, add_generation_prompt=False, enable_thinking=False,
        ))
        if len(complete) <= len(prompt) or complete[:len(prompt)] != prompt:
            raise ValueError(f"{split} row {index} has a non-recoverable assistant boundary")
        lengths.append(len(complete))
        prompt_lengths.append(len(prompt))
        assistant_lengths.append(len(complete) - len(prompt))
        if len(complete) > max_length:
            oversized.append({"row": index, "tokens": len(complete)})
    if not lengths:
        raise ValueError(f"{split} split is empty")
    ordered = sorted(lengths)
    report = {
        "split": split,
        "rows": len(lengths),
        "max_length": max_length,
        "full_row_tokens": {
            "min": min(lengths),
            "median": statistics.median(lengths),
            "p95": ordered[int(0.95 * (len(ordered) - 1))],
            "max": max(lengths),
        },
        "prompt_tokens": {"min": min(prompt_lengths), "max": max(prompt_lengths)},
        "assistant_tokens": {"min": min(assistant_lengths), "max": max(assistant_lengths)},
        "oversized_rows": len(oversized),
        "first_oversized": oversized[:8],
        "full_question_and_face_preserved": not oversized,
    }
    if oversized:
        raise ValueError(
            f"{split} has {len(oversized)} rows above max_length={max_length}; "
            f"largest={max(lengths)}. Increase the declared window or rebuild the corpus."
        )
    return report


def collate(tokenizer: Any, messages: list[list[dict[str, str]]], *, max_length: int) -> dict[str, torch.Tensor]:
    encoded = [encode_sft(tokenizer, row, max_length=max_length) for row in messages]
    width = max(len(row["input_ids"]) for row in encoded)
    pad = int(tokenizer.pad_token_id)
    return {
        "input_ids": torch.tensor([
            row["input_ids"] + [pad] * (width - len(row["input_ids"])) for row in encoded
        ], dtype=torch.long),
        "attention_mask": torch.tensor([
            row["attention_mask"] + [0] * (width - len(row["attention_mask"])) for row in encoded
        ], dtype=torch.long),
        "labels": torch.tensor([
            row["labels"] + [-100] * (width - len(row["labels"])) for row in encoded
        ], dtype=torch.long),
    }


def batches(rows: list[Any], *, batch_size: int, generator: random.Random):
    order = list(range(len(rows)))
    generator.shuffle(order)
    for start in range(0, len(order), batch_size):
        yield [rows[index] for index in order[start:start + batch_size]]


def validate_training_output(output: Path, parent: Path) -> None:
    """A descendant must never replace its parent or reuse a prior run directory."""
    output, parent = output.resolve(), parent.resolve()
    if output == parent or parent.is_relative_to(output) or output.is_relative_to(parent):
        raise ValueError("successor output overlaps its protected parent")
    if output.exists():
        raise FileExistsError(f"successor output already exists: {output}")


@torch.no_grad()
def evaluate(model: Any, tokenizer: Any, rows: list[Any], *, max_length: int, limit: int = 16) -> float | None:
    if not rows:
        return None
    model.eval()
    losses = []
    for row in rows[:limit]:
        encoded = collate(tokenizer, [row], max_length=max_length)
        encoded = {key: value.to(model.device) for key, value in encoded.items()}
        result = model(**encoded)
        value = float(result.loss.detach().cpu())
        if not math.isfinite(value):
            raise FloatingPointError("non-finite evaluation loss; no successor qualification")
        losses.append(value)
    return sum(losses) / len(losses)


def main() -> None:
    parser = argparse.ArgumentParser(description="Typed-face SFT for one Fin Qwen guard.")
    parser.add_argument("--role", required=True, choices=("Q_sys", "Q_dom"))
    parser.add_argument("--base-model", type=Path, default=FIN_ROOT / "models" / "base" / "Qwen3-0.6B")
    parser.add_argument("--corpus-root", type=Path, default=DEFAULT_CORPUS_ROOT)
    parser.add_argument("--start-root", type=Path, default=DEFAULT_START_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--steps", type=int, default=100)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--gradient-accumulation", type=int, default=4)
    parser.add_argument("--max-length", type=int, default=1024)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--seed", type=int, default=11)
    parser.add_argument("--run-kind", choices=("CANARY", "BOOTSTRAP", "TRAIN"), default="BOOTSTRAP")
    parser.add_argument("--checkpoint-every", type=int, default=25)
    parser.add_argument("--resume-from", type=Path)
    parser.add_argument("--preflight", action="store_true")
    args = parser.parse_args()
    if min(args.steps, args.batch_size, args.gradient_accumulation, args.max_length) < 1:
        parser.error("steps, batch size, accumulation and context window must be positive")

    role_root = args.corpus_root / args.role
    face_manifest_path = role_root / "face_manifest.json"
    train_path = role_root / "face_train.jsonl"
    eval_path = role_root / "face_eval.jsonl"
    domain_manifest_path = role_root / "manifest.json"
    start_adapter = args.resume_from or (args.start_root / args.role)
    start_weights = start_adapter / "adapter_model.safetensors"
    start_receipt_path = start_adapter / (
        "checkpoint-receipt.json" if args.resume_from else "training-receipt.json"
    )
    base_weight = args.base_model / "model.safetensors"
    for path in (
        face_manifest_path, train_path, eval_path, domain_manifest_path,
        start_weights, start_receipt_path,
    ):
        if not path.is_file():
            raise FileNotFoundError(f"missing typed-face training artifact: {path}")

    manifest = json.loads(face_manifest_path.read_text(encoding="utf-8"))
    if manifest.get("guard_role") != args.role:
        raise ValueError("typed-face manifest belongs to another guard")
    if manifest.get("train_sha256") != sha256_file(train_path):
        raise ValueError("typed-face train split changed after manifest")
    if manifest.get("eval_sha256") != sha256_file(eval_path):
        raise ValueError("typed-face eval split changed after manifest")
    if manifest.get("domain_manifest_sha256") != sha256_file(domain_manifest_path):
        raise ValueError("domain-adaptation manifest changed before typed-face SFT")
    start_receipt = json.loads(start_receipt_path.read_text(encoding="utf-8"))
    if start_receipt.get("role") != args.role:
        raise ValueError("starting adapter belongs to another guard")
    recorded_start_hash = str(
        start_receipt.get("adapter_model_sha256")
        or (start_receipt.get("lineage") or {}).get("adapter_model_sha256")
        or ""
    )
    if recorded_start_hash != sha256_file(start_weights):
        raise ValueError("starting adapter changed after its training receipt")
    initial_step = int(start_receipt.get("step") or 0) if args.resume_from else 0
    if args.resume_from:
        if start_receipt.get("face_manifest_sha256") != sha256_file(face_manifest_path):
            raise ValueError("resume checkpoint belongs to another typed-face manifest")
        if start_receipt.get("base_weight_sha256") != sha256_file(base_weight):
            raise ValueError("resume checkpoint belongs to another base model")
        if initial_step >= args.steps:
            raise ValueError("resume checkpoint is already at or beyond requested total steps")

    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(args.base_model, local_files_only=True)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    train_rows = read_rows(train_path)
    eval_rows = read_rows(eval_path)
    if not train_rows:
        raise RuntimeError("empty typed-face training split")
    token_budget = {
        "train": token_budget_report(
            tokenizer, train_rows, max_length=args.max_length, split="train",
        ),
        "eval": token_budget_report(
            tokenizer, eval_rows, max_length=args.max_length, split="eval",
        ),
    }
    preflight = {
        "schema": "fin-qwen-guard-face-sft-preflight-v0.1",
        "role": args.role,
        "base_model": str(args.base_model.resolve()),
        "base_weight_sha256": sha256_file(base_weight),
        "start_adapter": str(start_adapter.resolve()),
        "start_adapter_sha256": sha256_file(start_weights),
        "face_manifest": str(face_manifest_path.resolve()),
        "face_manifest_sha256": sha256_file(face_manifest_path),
        "train_sha256": sha256_file(train_path),
        "eval_sha256": sha256_file(eval_path),
        "device": "cuda" if torch.cuda.is_available() else "cpu",
        "cuda_device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "token_budget": token_budget,
    }
    if args.preflight:
        print(json.dumps(preflight, indent=2, ensure_ascii=False))
        return

    # Check before allocating or changing weights. Resumes use a NEW output root.
    validate_training_output(args.output_root, args.start_root)
    if args.resume_from:
        validate_training_output(args.output_root, args.resume_from)
    args.output_root.mkdir(parents=True, exist_ok=False)

    from peft import PeftModel
    from transformers import AutoModelForCausalLM

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    base = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        local_files_only=True,
        dtype=(torch.bfloat16 if torch.cuda.is_available() and torch.cuda.is_bf16_supported()
               else torch.float32),
    )
    if torch.cuda.is_available():
        base = base.cuda()
    base.config.use_cache = False
    base.gradient_checkpointing_enable()
    model = PeftModel.from_pretrained(base, str(start_adapter), is_trainable=True)
    if hasattr(model, "enable_input_require_grads"):
        model.enable_input_require_grads()
    trainable = [(name, value) for name, value in model.named_parameters() if value.requires_grad]
    if not trainable:
        raise RuntimeError("starting adapter exposed no trainable weights")
    before_hash = tensor_hash(trainable)
    before_eval = evaluate(model, tokenizer, eval_rows, max_length=args.max_length)

    optimizer = torch.optim.AdamW((value for _, value in trainable), lr=args.lr)
    if args.resume_from:
        optimizer_path = start_adapter / "optimizer.pt"
        if not optimizer_path.is_file():
            raise FileNotFoundError("resume checkpoint has no optimizer state")
        if start_receipt.get("optimizer_sha256") != sha256_file(optimizer_path):
            raise ValueError("resume optimizer changed after checkpoint receipt")
        optimizer.load_state_dict(torch.load(optimizer_path, map_location=model.device, weights_only=False))
    generator = random.Random(args.seed)
    model.train()
    optimizer.zero_grad(set_to_none=True)
    step = initial_step
    micro_step = initial_step * args.gradient_accumulation
    last_loss = math.nan
    while step < args.steps:
        for batch in batches(train_rows, batch_size=args.batch_size, generator=generator):
            encoded = collate(tokenizer, batch, max_length=args.max_length)
            encoded = {key: value.to(model.device) for key, value in encoded.items()}
            result = model(**encoded)
            loss = result.loss / args.gradient_accumulation
            loss.backward()
            last_loss = float(result.loss.detach().cpu())
            if not math.isfinite(last_loss):
                raise FloatingPointError(f"non-finite training loss at micro-step {micro_step}")
            micro_step += 1
            if micro_step % args.gradient_accumulation:
                continue
            torch.nn.utils.clip_grad_norm_((value for _, value in trainable), 1.0, error_if_nonfinite=True)
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)
            step += 1
            if step == 1 or step % 25 == 0 or step == args.steps:
                print(f"{args.role} face-SFT step {step}/{args.steps} loss {last_loss:.6f}", flush=True)
            if (
                args.checkpoint_every > 0
                and step % args.checkpoint_every == 0
                and step < args.steps
            ):
                checkpoint = args.output_root / "_checkpoints" / args.role / f"step_{step:06d}"
                checkpoint.mkdir(parents=True, exist_ok=True)
                model.save_pretrained(checkpoint, safe_serialization=True)
                optimizer_path = checkpoint / "optimizer.pt"
                torch.save(optimizer.state_dict(), optimizer_path)
                checkpoint_receipt = {
                    "schema": "fin-qwen-guard-face-sft-checkpoint-v0.1",
                    "role": args.role,
                    "step": step,
                    "requested_total_steps": args.steps,
                    "adapter_model_sha256": sha256_file(checkpoint / "adapter_model.safetensors"),
                    "optimizer_sha256": sha256_file(optimizer_path),
                    "face_manifest_sha256": sha256_file(face_manifest_path),
                    "base_weight_sha256": sha256_file(base_weight),
                    "recover_with": (
                        f"--resume-from {checkpoint} --steps {args.steps} "
                        f"--max-length {args.max_length}"
                    ),
                }
                (checkpoint / "checkpoint-receipt.json").write_text(
                    json.dumps(checkpoint_receipt, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )
                print(f"{args.role} recoverable checkpoint {checkpoint}", flush=True)
            if step >= args.steps:
                break

    after_hash = tensor_hash(trainable)
    if any(not bool(torch.isfinite(value).all()) for _, value in trainable):
        raise FloatingPointError("non-finite adapter weights; no final successor saved")
    after_eval = evaluate(model, tokenizer, eval_rows, max_length=args.max_length)
    output = args.output_root / args.role
    output.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(output, safe_serialization=True)
    tokenizer.save_pretrained(output / "tokenizer")
    adapter_model_path = output / "adapter_model.safetensors"
    weight_changed = before_hash != after_hash
    receipt = {
        "schema": "fin-qwen-guard-face-sft-training-receipt-v0.1",
        "status": f"{args.run_kind}_TYPED_FACE_ADAPTER_WEIGHT_CHANGED" if weight_changed else "NO_WEIGHT_CHANGE",
        "role": args.role,
        "run_kind": args.run_kind,
        "training_stage": "TYPED_FACE_SFT",
        "deployment_eligible": False,
        "deployment_gate": "held typed-face generation and closed Factorio world-cut qualification remain required",
        "preflight": preflight,
        "training": {
            "steps": args.steps,
            "initial_step": initial_step,
            "batch_size": args.batch_size,
            "gradient_accumulation": args.gradient_accumulation,
            "max_length": args.max_length,
            "learning_rate": args.lr,
            "last_loss": last_loss,
            "eval_loss_before": before_eval,
            "eval_loss_after": after_eval,
            "assistant_tokens_only": True,
        },
        "parameters": {
            "total": sum(value.numel() for value in model.parameters()),
            "trainable": sum(value.numel() for _, value in trainable),
        },
        "lineage": {
            "base_model": str(args.base_model.resolve()),
            "parent_adapter": str(start_adapter.resolve()),
            "parent_adapter_model_sha256": sha256_file(start_weights),
            "parent_training_receipt": str(start_receipt_path.resolve()),
            "parent_training_receipt_sha256": sha256_file(start_receipt_path),
            "training_manifest": str(face_manifest_path.resolve()),
            "training_manifest_sha256": sha256_file(face_manifest_path),
            "adapter_before_sha256": before_hash,
            "adapter_after_sha256": after_hash,
            "adapter_model_sha256": sha256_file(adapter_model_path),
            "adapter_artifact_set_sha256": directory_hash(output, excluded={"training-receipt.json"}),
        },
        "authority": "typed faces remain proposals; warden rank/recovery and Factorio world return remain authoritative",
        "supervision_authority": manifest.get("training_kind"),
        "world_certified_training": bool(manifest.get("world_certified_training", False)),
    }
    (output / "training-receipt.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
    )
    print(json.dumps({
        "status": receipt["status"],
        "role": args.role,
        "output": str(output.resolve()),
        "trainable_parameters": receipt["parameters"]["trainable"],
        "eval_loss_before": before_eval,
        "eval_loss_after": after_eval,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
