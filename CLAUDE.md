# Nexvora Ettore RunPod — Claude Code Instructions

> Repo: `nexvora-ettore-runpod` (GPU compute via RunPod Serverless per Ettore)
> Governance: Spec-Driven Development framework in `../nexvora-docs/`

## REGOLA #0 — Code-first, mai doc storica

Quando codice e doc differiscono, IL CODICE VINCE. `../nexvora-docs/docs/archive/` è obsoleta.

## REGOLA #1 — Consulta SDD prima di codare

1. **Constitution**: `Read ../nexvora-docs/docs/constitution/NEXVORA_CONSTITUTION.md`
2. **Spec ettore-runpod**: `Glob ../nexvora-docs/docs/specs/ettore-runpod/**/*.md` (vuota — target F4)
3. **Spec correlate**: `nexvora-ettore-rag/CLAUDE.md` per contesto agente legale

Se manca spec → fermati e chiedi a @mauro di aprire `SPEC-RUNPOD-NNN`.

## Constitution — principi rilevanti

- **P-07 Secrets via env**: API key RunPod, eventuali HuggingFace tokens
- **P-10 Cost ceiling**: GPU RunPod è la voce di costo più alta. Cap mensile per organization tassativo
- **P-11 Hallucination boundary**: output structured per ogni inferenza che produce dati strutturati
- **P-08 PII**: input GPU può contenere PII (documenti legali). No logging contenuti

## Cosa è questo servizio

Servizio GPU computing su RunPod Serverless per task pesanti dell'agente Ettore:
- Possibile re-ranking documenti retrieval (cross-encoder)
- Possibile fine-tuned LLM legale specializzato
- Possibile OCR documenti scannerizzati (cross-encoder + OCR pipeline)

## PR convention

Body PR cita:
- `Spec-ID: SPEC-RUNPOD-NNN`
- OPPURE `no-spec-needed: <motivo>`

## Branch naming

`feat/<slug>` / `fix/<slug>` / `chore/<slug>` / `hotfix/<slug>`

## Anti-pattern RunPod-specific

- ❌ Cold start overhead non gestito (warm pool config se latency critica)
- ❌ Input non batched (GPU underutilization)
- ❌ Log contenuto request in chiaro (P-08, può essere documento legale)
- ❌ Timeout configurato troppo alto (cost runaway su request infinite)

## Top gap correlati

- Issue #24 (G-A2) — cost ceiling per agent: Ettore via RunPod contribuisce al cap
- Issue #5/#6/#7 — RAG infrastruttura (RunPod può essere parte della pipeline retrieval)

## Quick reference

- Constitution: `../nexvora-docs/docs/constitution/NEXVORA_CONSTITUTION.md`
- ADR-0002 (pgvector): `../nexvora-docs/docs/adr/0002-pgvector-su-supabase.md`
- Glossary (Ettore agente legale): `../nexvora-docs/docs/governance/GLOSSARY.md`
- SDD process: `../nexvora-docs/docs/governance/SDD_PROCESS.md`
