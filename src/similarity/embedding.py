from collections.abc import Sequence
from dataclasses import asdict, dataclass
from itertools import product
from pathlib import Path
import random

import numpy as np
import torch
from torch.nn import functional as F
from transformers import AutoModel, AutoTokenizer

from src.data.frozen_pairs import FrozenPairs
from src.data.pair_models import PairRecord


PRETRAINED_MODELS = {
    "codebert": "microsoft/codebert-base",
    "unixcoder": "microsoft/unixcoder-base",
}


@dataclass(frozen=True)
class EncoderConfig:
    family: str
    source: str
    revision: str | None
    max_length: int
    device: str


@dataclass(frozen=True)
class Trial:
    learning_rate: float
    margin: float
    batch_size: int


class CodeEncoder:
    def __init__(self, config: EncoderConfig, *, checkpoint: Path | None = None) -> None:
        source = str(checkpoint) if checkpoint is not None else config.source
        options = {"local_files_only": True} if Path(source).is_dir() else {"revision": config.revision}
        self.tokenizer = AutoTokenizer.from_pretrained(source, **options)
        self.model = AutoModel.from_pretrained(source, add_pooling_layer=False, **options)
        capacity = self.model.config.max_position_embeddings - self.tokenizer.pad_token_id - 1
        if config.max_length > capacity:
            raise ValueError(f"Encoder supports at most {capacity} tokens")
        self.model.to(config.device)
        self.config = config
        self.revision = self.model.config._commit_hash or config.revision

    def tokenize(self, texts: Sequence[str]) -> list[list[int]]:
        if self.config.family == "codebert":
            return self.tokenizer(list(texts), truncation=True, max_length=self.config.max_length)["input_ids"]

        mode = self.tokenizer.convert_tokens_to_ids("<encoder-only>")
        if mode == self.tokenizer.unk_token_id:
            raise ValueError("UniXcoder tokenizer is missing the <encoder-only> token")
        prefix = [self.tokenizer.cls_token_id, mode, self.tokenizer.sep_token_id]
        suffix = [self.tokenizer.sep_token_id]
        token_ids = self.tokenizer(
            list(texts), add_special_tokens=False, truncation=True, max_length=self.config.max_length - 4,
        )["input_ids"]
        return [prefix + tokens + suffix for tokens in token_ids]

    def forward(self, token_ids: Sequence[list[int]]) -> torch.Tensor:
        batch = self.tokenizer.pad({"input_ids": list(token_ids)}, padding=True, return_tensors="pt")
        batch = batch.to(self.config.device)
        hidden = self.model(**batch).last_hidden_state
        mask = batch["attention_mask"].unsqueeze(-1)
        pooled = (hidden * mask).sum(dim=1) / mask.sum(dim=1).clamp_min(1)
        return F.normalize(pooled, dim=1)

    @torch.inference_mode()
    def scores(self, dataset: FrozenPairs, batch_size: int) -> np.ndarray:
        self.model.eval()
        sample_ids = sorted({sample_id for pair in dataset.pairs for sample_id in pair.canonical_key})
        vectors = {}
        for start in range(0, len(sample_ids), batch_size):
            keys = sample_ids[start : start + batch_size]
            ids = self.tokenize([dataset.sources[key].text for key in keys])
            embeddings = self.forward(ids).cpu().numpy()
            vectors.update(zip(keys, embeddings, strict=True))
        return np.clip(np.array([
            np.dot(vectors[pair.sample_a_id], vectors[pair.sample_b_id]) for pair in dataset.pairs
        ], dtype=np.float64), -1.0, 1.0)

    def save(self, destination: Path) -> None:
        self.model.save_pretrained(destination, safe_serialization=True)
        self.tokenizer.save_pretrained(destination)


def _contrastive_loss(scores: torch.Tensor, labels: torch.Tensor, margin: float) -> torch.Tensor:
    positive = (1 - scores).square()
    negative = F.relu(scores - margin).square()
    return torch.where(labels == 1, positive, negative).mean()


def _epoch(
    encoder: CodeEncoder, pairs: Sequence[PairRecord], source_ids: dict[str, list[int]],
    *, batch_size: int, margin: float, optimizer=None,
) -> float:
    training = optimizer is not None
    encoder.model.train(training)
    total_loss = 0.0
    with torch.set_grad_enabled(training):
        for start in range(0, len(pairs), batch_size):
            batch = pairs[start : start + batch_size]
            ids = [source_ids[pair.sample_a_id] for pair in batch]
            ids.extend(source_ids[pair.sample_b_id] for pair in batch)
            left, right = encoder.forward(ids).chunk(2)
            scores = (left * right).sum(dim=1).clamp(-1, 1)
            labels = torch.tensor([pair.label for pair in batch], device=scores.device)
            loss = _contrastive_loss(scores, labels, margin)
            if not bool(torch.isfinite(loss)):
                raise RuntimeError("Non-finite contrastive loss")
            if training:
                optimizer.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(encoder.model.parameters(), max_norm=1.0)
                optimizer.step()
            total_loss += loss.item() * len(batch)
    return total_loss / len(pairs)


def tune_encoder(
    config: EncoderConfig, dataset: FrozenPairs, train_pairs: Sequence[PairRecord],
    validation_pairs: Sequence[PairRecord], *, output: Path, epochs: int, seed: int,
    learning_rates: Sequence[float], margins: Sequence[float], batch_sizes: Sequence[int],
) -> dict:
    history = []
    best = None
    reference_margin = 0.2
    sample_ids = sorted({
        sample_id for pair in (*train_pairs, *validation_pairs) for sample_id in pair.canonical_key
    })
    token_ids: dict[str, list[int]] = {}
    for trial_index, values in enumerate(product(learning_rates, margins, batch_sizes), start=1):
        trial = Trial(*values)
        torch.manual_seed(seed)
        rng = random.Random(seed)
        encoder = CodeEncoder(config)
        optimizer = torch.optim.AdamW(encoder.model.parameters(), lr=trial.learning_rate)
        if not token_ids:
            for start in range(0, len(sample_ids), 256):
                keys = sample_ids[start : start + 256]
                ids = encoder.tokenize([dataset.sources[key].text for key in keys])
                token_ids.update(zip(keys, ids, strict=True))
        shuffled = list(train_pairs)
        for epoch in range(1, epochs + 1):
            rng.shuffle(shuffled)
            train_loss = _epoch(
                encoder, shuffled, token_ids, batch_size=trial.batch_size,
                margin=trial.margin, optimizer=optimizer,
            )
            validation_loss = _epoch(
                encoder, validation_pairs, token_ids, batch_size=trial.batch_size, margin=reference_margin,
            )
            record = {
                "trial": trial_index, "epoch": epoch, **asdict(trial),
                "train_loss": train_loss, "validation_loss": validation_loss,
            }
            print(f"Trial {trial_index}, epoch {epoch}: validation loss {validation_loss:.6f}", flush=True)
            history.append(record)
            if best is None or validation_loss < best["validation_loss"]:
                encoder.save(output)
                best = record
        del optimizer, encoder
    return {"selection_margin": reference_margin, "best": best, "history": history}
