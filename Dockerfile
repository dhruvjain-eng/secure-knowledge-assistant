FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 FASTEMBED_CACHE_PATH=/models
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# bake models into the image so first request is fast and works offline
RUN python -c "from fastembed import TextEmbedding; from fastembed.rerank.cross_encoder import TextCrossEncoder; TextEmbedding('BAAI/bge-small-en-v1.5'); TextCrossEncoder('Xenova/ms-marco-MiniLM-L-6-v2')"
COPY app ./app
COPY eval ./eval
COPY tests ./tests
EXPOSE 8000 8001
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000"]
