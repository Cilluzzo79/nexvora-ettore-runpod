FROM python:3.10-slim

WORKDIR /app

# Dipendenze sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

# Installa PyTorch con CUDA 11.8 + altre dipendenze
COPY requirements.txt .
RUN pip install --no-cache-dir torch==2.1.0 --index-url https://download.pytorch.org/whl/cu118 && \
    pip install --no-cache-dir -r requirements.txt

# Pre-scarica Italian-Legal-BERT
RUN python -c "from transformers import AutoTokenizer, AutoModel; \
    AutoTokenizer.from_pretrained('dlicari/Italian-Legal-BERT'); \
    AutoModel.from_pretrained('dlicari/Italian-Legal-BERT')"

COPY handler.py .

CMD ["python", "-u", "handler.py"]
