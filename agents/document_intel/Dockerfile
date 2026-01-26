FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml .
RUN pip install poetry && \
    poetry config virtualenvs.create false && \
    poetry install --no-interaction --no-ansi --no-root

# Install ADK from source manually (Robustness fix)
RUN git clone --branch v1.23.0 https://github.com/google/adk-python.git /tmp/adk && \
    pip install --no-cache-dir /tmp/adk && \
    rm -rf /tmp/adk

COPY agents/ /app/agents/
COPY libs/ /app/libs/

RUN useradd -m adkuser
USER adkuser

CMD ["python", "agents/document_intel/src/main.py"]
