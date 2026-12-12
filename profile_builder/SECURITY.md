# Security and disclosure

This is a capstone prototype, not a production identity or qualification verification system.

- Do not commit `.env`, tokens, real customer records, or raw survey respondent data.
- The demo API token is only a prototype safeguard. Add backend authentication, rate limits, input/output logging controls, and human approval before deploying.
- Do not expose Ollama's local inference endpoint on the open internet without proper network protection.
- Generated profile text is untrusted until a professional approves it.
- If you find a potential vulnerability, report it privately to the repository maintainers rather than opening a public issue containing secrets or personal data.
