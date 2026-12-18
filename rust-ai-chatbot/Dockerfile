FROM rust:1.85-bookworm AS builder
WORKDIR /app
COPY Cargo.toml ./
COPY src ./src
COPY static ./static
COPY knowledge ./knowledge
RUN cargo build --release

FROM debian:bookworm-slim
RUN useradd --system --uid 10001 --create-home appuser
WORKDIR /app
COPY --from=builder /app/target/release/rust-ai-chatbot /usr/local/bin/rust-ai-chatbot
USER appuser
ENV HOST=0.0.0.0
ENV PORT=8787
ENV CHAT_MODE=demo
EXPOSE 8787
ENTRYPOINT ["/usr/local/bin/rust-ai-chatbot"]
