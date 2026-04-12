FROM python:3.10-slim

WORKDIR /app

# Install system dependencies for PyTorch Geometric and sentence-transformers
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libopenblas-dev \
    libomp-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create directories for models and cache
RUN mkdir -p /tmp/gnn_models /tmp/llama_index_cache /tmp/bytewax_checkpoints

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
