# Mosaic Core Architecture

## Purpose

Mosaic Core is the durable, local intelligence layer. It runs on the home computer when available and turns approved personal records and connected sources into searchable memory and evidence-backed insights.

## Initial modules

```text
src/mosaic_core/
├── api/          # Local API surface
├── ingestion/    # Source import and normalization
├── memory/       # Structured and semantic memory
├── retrieval/    # Search and evidence selection
├── permissions/  # Source and action authorization
├── tools/        # Controlled external actions
└── provenance/   # Source references and citations
```

## Design principles

- Local storage is the default for durable personal data.
- Inferred information must remain distinguishable from confirmed facts.
- Every answer based on personal sources should preserve provenance.
- Connectors and models are replaceable adapters.
- The system must remain useful even when the VPS is temporarily unavailable.
- Synchronization must be idempotent and version-aware.

## First integration

The first upstream source will be confirmed nutrition and fitness records synchronized from `mosaic-server` using schemas from `mosaic-contracts`.

## Deferred decisions

- Local model selection
- Vector database choice
- Canonical structured-memory database
- Encryption-at-rest strategy
- Conflict handling between edited records
