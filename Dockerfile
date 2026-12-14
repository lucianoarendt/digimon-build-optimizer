# Estágio 1: compila o núcleo do A* em Rust
FROM rust:1-slim AS search
WORKDIR /build
COPY search-rs/ ./
RUN cargo build --release

# Estágio 2: serviço web em Python
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src/ src/
RUN pip install --no-cache-dir ".[web]"
COPY --from=search /build/target/release/dbo-search /usr/local/bin/dbo-search
ENV DBO_SEARCH_BIN=/usr/local/bin/dbo-search
# Render (e outras plataformas) informam a porta em $PORT; localmente cai na 8000
ENV PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn digimon_optimizer.web.app:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
