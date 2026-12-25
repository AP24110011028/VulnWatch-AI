# Overall system architecture

```mermaid
flowchart LR
  B[React TypeScript browser] -->|Cookie and CSRF| F[FastAPI API]
  F --> A[Session and ownership guards]
  A --> P[(PostgreSQL authoritative data)]
  F --> K[Shared read-only vulnerability API]
  K --> P
  A --> R[Hybrid retrieval]
  R --> P
  R --> C[(Embedded persistent Chroma)]
  R --> E[Cached CPU Sentence Transformers]
  A --> O[Deterministic agent orchestrator]
  O --> R
  A --> REP[Evidence reports: PDF and CSV]
  REP --> P
  A --> CHAT[Existing guarded RAG provider interface]
  CHAT --> L[Optional local Ollama or configured provider]
  W[Separate opt-in scheduler] --> S[NVD and CISA bounded synchronization]
  S --> P
  W --> M[Owner-aware matching and local alerts]
  M --> P
  W -. optional cached-model indexing .-> C
  BK[Explicit local backup CLI] --> P
  BK --> D[Private PostgreSQL archive and manifest]
```

PostgreSQL is authoritative; vectors are rebuildable. Chroma is embedded. Optional Ollama generation runs on a separate loopback service. Deterministic agents and monitoring do not invoke the language model or execute remediation.
