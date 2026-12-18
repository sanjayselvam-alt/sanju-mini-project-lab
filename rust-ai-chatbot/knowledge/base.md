# Sanju AI local knowledge notes

## Rust and Cargo
Rust is a systems programming language focused on memory safety, concurrency, and predictable performance. Cargo is the standard Rust package manager and build tool. Use `cargo new project-name` to create a project, `cargo check` for fast compile feedback, `cargo test` to run unit tests, and `cargo build --release` for an optimized binary. Rust ownership and borrowing rules help prevent many memory-safety errors before a program runs.

## HTTP APIs
An HTTP API exposes resources or actions using HTTP methods such as GET, POST, PUT, PATCH, and DELETE. Validate request data on the server, set explicit timeouts, return useful status codes, and avoid logging credentials or private request bodies. Browser requests are subject to CORS: a server must explicitly allow the calling web origin and required headers.

## SQL and data modeling
Relational databases organize data into tables with typed columns and relationships. Use primary keys to identify rows, foreign keys to enforce relationships, and unique constraints to prevent duplicate identifiers. Parameterized queries protect values from being interpreted as SQL syntax. Index columns used frequently in filters and joins, and use transactions for multi-step changes that must succeed or fail together.

## Python automation
Python is useful for scripting and data automation because it has a readable syntax and a broad standard library. Prefer pathlib for filesystem paths, csv for comma-separated files, json for structured interchange, and unittest or pytest for automated checks. Read source files without modifying them unless the task explicitly requires a write.

## Retrieval-augmented generation
Retrieval-augmented generation (RAG) combines a search step with a language model. The application first retrieves relevant knowledge snippets, then supplies those snippets as context to the model. Retrieval can use lexical baselines such as TF-IDF or semantic embeddings. A retrieval score is a relevance estimate, not proof that a passage is correct. This project uses a small local TF-IDF-style lexical retriever in offline demo mode and can pass retrieved notes to an external OpenAI-compatible chat-completions endpoint when configured.

## Model-provider security
Keep model-provider API keys on the server. Never embed them in HTML, JavaScript, source control, client-visible configuration, or chat history. Use HTTPS for remote providers, apply request size limits and timeouts, restrict CORS to known origins, and require a separate access key before enabling a publicly reachable, billable model provider. Do not send confidential data to a model provider unless its data-handling terms have been reviewed.
