# Security considerations

## Implemented controls

- Argon2id password hashing and revocable HttpOnly cookie sessions
- CSRF, origin and ownership checks for protected operations
- Bounded requests and rate limits for sensitive endpoints
- Local model connections restricted to loopback
- Evidence quote checks for generated CVE claims
- Spreadsheet formula protection in CSV exports
- Private runtime files, credentials and database backups excluded from source control

## Limitations

This is an educational application. Review dependency advisories, including those affecting ChromaDB, before deployment. The embedded vector store should not be exposed as a public service. General model explanations may be inaccurate. Production operation needs HTTPS, secret management, deployment hardening, security testing and operational review.
