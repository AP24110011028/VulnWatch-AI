# VulnWatch AI project summary

## Problem

Security teams need to reconcile vulnerability identifiers, severity, affected products and exploitation evidence across advisory sources.

## Proposed solution

VulnWatch brings stored NVD and CISA data into a searchable workspace. Hybrid retrieval combines keyword and semantic search. Deterministic Research, Risk and Remediation stages summarize evidence and uncertainty. An optional local AI Assistant explains concepts and specific advisories. Software monitoring compares user-declared inventory with stored records and creates local alerts.

## Implementation

React and TypeScript provide the interface. FastAPI and SQLAlchemy serve the API and PostgreSQL data. Chroma and Sentence Transformers support semantic search. Alembic manages schema migrations. Authentication uses revocable sessions and ownership checks.

## Limitations

The application is educational. It does not scan systems or apply patches. Local data coverage and model quality vary. Review linked advisories before acting.
