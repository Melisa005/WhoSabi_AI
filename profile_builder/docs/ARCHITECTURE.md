# Architecture — revised WhoSabi AI Profile Builder

The provider submits a category, profession, skills, services, location, optional experience and rough notes, and optional descriptions of uploaded portfolio work. Pydantic validates input. The selected generator constructs draft text. Ollama uses JSON-schema structured output; Python checks required fields, exact service and portfolio ID alignment, restricted skill tags, and selected lexical warning terms. On failed validation it attempts **one** corrective generation. If both fail, the deterministic template returns a draft.

Generated content is never identity verification, image interpretation, or approval. The provider edits and approves content in WhoSabi's own UI/backend. The backend must store approval state and handle publication, authenticated ownership, moderation and audit history.

**Risk:** A fluent but incorrect generated description might pass all string-based checks. An allowed service name does not prove that a model-written description is supported by underlying facts; human review is required. Untrusted rough notes and descriptions are explicitly framed as data, but model-level prompt injection is not eliminated. Do not supply credentials, sensitive documents or private client information to this endpoint.
