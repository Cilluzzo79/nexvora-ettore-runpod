"""
handler.py — RunPod Serverless Handler per Ettore batch embedding.
Deploy su RunPod con GPU RTX 3090/4090.

Endpoint API:
  POST https://api.runpod.ai/v2/{endpoint_id}/run
  Body: {
    "input": {
      "documents": [{"titolo": "...", "testo": "...", "riferimento": "...", "metadata": {...}}],
      "specialist": "contratti",
      "fonte": "normattiva",
      "batch_size": 128
    }
  }
"""

import asyncio
import json
import logging
import os
import time

import torch
from transformers import AutoTokenizer, AutoModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ettore-runpod")

# ── Carica modello una sola volta (cold start) ────────────────────────
MODEL_NAME = os.getenv("LEGAL_BERT_MODEL", "dlicari/Italian-Legal-BERT")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

logger.info(f"Caricamento {MODEL_NAME} su {DEVICE}...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModel.from_pretrained(MODEL_NAME).to(DEVICE)
model.eval()
logger.info(f"Modello pronto su {DEVICE} | VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f}GB" if DEVICE == "cuda" else "CPU mode")


def mean_pooling(model_output, attention_mask):
    """Mean pooling sull'ultimo hidden state."""
    token_embeddings = model_output.last_hidden_state
    input_mask_expanded = attention_mask.unsqueeze(-1).expand(token_embeddings.size()).float()
    return torch.sum(token_embeddings * input_mask_expanded, 1) / torch.clamp(
        input_mask_expanded.sum(1), min=1e-9
    )


@torch.no_grad()
def generate_embeddings(texts: list[str], batch_size: int = 128) -> list[list[float]]:
    """Genera embeddings in batch su GPU."""
    all_embeddings = []

    for i in range(0, len(texts), batch_size):
        batch = texts[i: i + batch_size]

        encoded = tokenizer(
            batch,
            padding=True,
            truncation=True,
            max_length=512,
            return_tensors="pt",
        ).to(DEVICE)

        output = model(**encoded)
        embeddings = mean_pooling(output, encoded["attention_mask"])
        embeddings = torch.nn.functional.normalize(embeddings, p=2, dim=1)

        all_embeddings.extend(embeddings.cpu().tolist())

        if len(texts) > batch_size:
            logger.info(f"Batch {i // batch_size + 1}/{(len(texts) - 1) // batch_size + 1}")

    return all_embeddings


async def save_to_db(documents, embeddings, specialist, fonte):
    """Salva embeddings su PostgreSQL + pgvector."""
    import asyncpg

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL non configurata")

    conn = await asyncpg.connect(database_url)
    inserted = 0
    errors = 0

    try:
        for doc, embedding in zip(documents, embeddings):
            try:
                vector_str = f"[{','.join(str(v) for v in embedding)}]"
                metadata_json = json.dumps(doc.get("metadata", {}), ensure_ascii=False)

                await conn.execute(
                    """INSERT INTO ettore_knowledge
                       (specialist, fonte, titolo, testo, riferimento, embedding, metadata)
                       VALUES ($1, $2, $3, $4, $5, $6::vector, $7::jsonb)
                       ON CONFLICT DO NOTHING""",
                    specialist,
                    fonte,
                    doc["titolo"],
                    doc["testo"],
                    doc.get("riferimento"),
                    vector_str,
                    metadata_json,
                )
                inserted += 1
            except Exception as e:
                errors += 1
                logger.error(f"DB insert error: {e}")
    finally:
        await conn.close()

    return inserted, errors


def handler(event: dict) -> dict:
    """Handler RunPod serverless — entry point principale."""
    start = time.monotonic()
    input_data = event.get("input", {})

    documents = input_data.get("documents", [])
    specialist = input_data.get("specialist", "contratti")
    fonte = input_data.get("fonte", "normattiva")
    batch_size = input_data.get("batch_size", 128)

    if not documents:
        return {"error": "Nessun documento fornito"}

    logger.info(f"Job ricevuto: {len(documents)} docs | specialist={specialist} | fonte={fonte}")

    # 1. Genera embeddings su GPU
    texts = [doc["testo"] for doc in documents]
    embeddings = generate_embeddings(texts, batch_size)

    # 2. Salva su DB
    inserted, errors = asyncio.run(save_to_db(documents, embeddings, specialist, fonte))

    elapsed = time.monotonic() - start
    result = {
        "status": "completed",
        "total_documents": len(documents),
        "inserted": inserted,
        "errors": errors,
        "specialist": specialist,
        "fonte": fonte,
        "device": DEVICE,
        "elapsed_seconds": round(elapsed, 1),
        "embeddings_per_second": round(len(documents) / elapsed, 1) if elapsed > 0 else 0,
    }

    logger.info(f"Job completato: {inserted}/{len(documents)} in {elapsed:.1f}s ({result['embeddings_per_second']} emb/s)")
    return result


# ── RunPod Serverless Entry Point ──────────────────────────────────────
import runpod
runpod.serverless.start({"handler": handler})
