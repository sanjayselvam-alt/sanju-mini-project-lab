# Third-Party Notices

This repository contains original mini-projects and uses third-party
dependencies and external services. Their copyrights, licenses, marks, and
service terms remain with their respective owners; they are not relicensed by
this repository's MIT OR Apache-2.0 notice.

## Rust dependency manifests

The direct Rust dependencies are declared in:

- [rust-ai-chatbot/Cargo.toml](rust-ai-chatbot/Cargo.toml)
- [rust-wasm/Cargo.toml](rust-wasm/Cargo.toml)

These include Axum, Reqwest, Serde, Serde JSON, Tokio, Tower HTTP, Base64,
Regex, URL, and wasm-bindgen. Their upstream license identifiers and notices
are maintained by the crate authors and package registries. Consult the exact
crate versions resolved at build time and retain their license texts and
notices when redistributing compiled or source distributions.

## External models and services

- **Qwen3 4B**, where used through the separate CHIMK local-inference setup,
  is distributed under Apache License 2.0 according to the project
  documentation: https://huggingface.co/Qwen/Qwen3-4B
- **Ollama** is a separately licensed model runtime:
  https://github.com/ollama/ollama
- **Pollinations** is an external inference service used by the Sanju AI
  integration: https://gen.pollinations.ai/
- GitHub Pages, Firebase Hosting, and Render are external hosting services
  governed by their own platform terms.

## Project content and browser tools

Each project README describes its own operation and any external endpoints.
Browser-local tools process selected user data locally as documented; external
API requests are sent to the endpoint the user selects. Do not assume that
external API responses, sample datasets, fonts, icons, or assets can be
redistributed under this repository's dual-license choice.

## Scope

The MIT OR Apache-2.0 dual license covers only original code and documentation
that Sanjay Selvam is authorized to license. It does not change any third-party
crate, model, API, dataset, media, or service license.
