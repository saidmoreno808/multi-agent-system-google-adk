FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy configuration files
COPY pyproject.toml .

# Install dependencies (using pip for simplicity without poetry in runtime container for now)
# In a real production setup, we would export requirements.txt from poetry
# For phase 0, we install poetry and configure it
RUN pip install poetry && \
    poetry config virtualenvs.create false && \
    poetry install --no-interaction --no-ansi --no-root # Install basic dependencies

# Install ADK from source manually (Robustness fix)
RUN git clone --branch v1.23.0 https://github.com/google/adk-python.git /tmp/adk && \
    pip install --no-cache-dir /tmp/adk && \
    rm -rf /tmp/adk

# Copy application code
COPY agents/ /app/agents/
COPY libs/ /app/libs/

# Create a non-root user
RUN useradd -m adkuser
USER adkuser

# Default command (overridden in docker-compose)
CMD ["python", "agents/coordinator/src/main.py"]
