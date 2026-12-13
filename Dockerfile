FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOST=0.0.0.0 \
    PORT=7860 \
    CORS_ALLOW_ORIGINS=https://tangngocphung.github.io

RUN useradd -m -u 1000 user
WORKDIR /home/user/app

# Install CPU-only PyTorch wheel (~200 MB vs ~2.5 GB CUDA build) for fast Spaces builds.
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu "torch>=2.2,<3"

COPY requirements-space.txt ./
RUN pip install --no-cache-dir -r requirements-space.txt

COPY --chown=user:user server.py inference.py model_bootstrap.py ./
COPY --chown=user:user dist ./dist
RUN mkdir -p /home/user/app/.runtime/checkpoints /home/user/app/.runtime/huggingface \
    && chown -R user:user /home/user/app

USER user
EXPOSE 7860

CMD ["python", "server.py", "--host", "0.0.0.0", "--port", "7860"]
