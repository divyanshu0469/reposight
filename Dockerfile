FROM python:3.10-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml ./
COPY metrics ./metrics

RUN pip install --no-cache-dir \
    lizard==1.17.10 \
    pygount==1.6.1 \
    pytest==8.3.3 \
    && pip install --no-cache-dir -e .

ENV PYTHONPATH=/app

ENTRYPOINT ["python", "-m", "metrics"]
