# Local AI Assistant

The optional assistant supports two kinds of questions.

- General concepts use a curated glossary or the configured local model. Answers include a plain-language explanation, uses or key points, and an example. General model knowledge is not independently verified.
- Specific CVE questions retrieve stored advisory evidence. Generated claims must pass citation and quote checks. For a single explicit CVE, invalid generated citations can fall back to a validated stored excerpt with a notice.

## Setup

Follow the [README](../README.md#optional-local-ai-assistant) to install Ollama, pull the model and enable the assistant. Keep its service bound to loopback. Model weights and runtime files are excluded from the repository.

## Limitations

The application uses a bounded local dataset. Missing records do not establish safety. Citation matching cannot establish all factual entailment. General explanations can contain errors. The assistant does not scan or patch systems.
