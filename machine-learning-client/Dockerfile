FROM python:3.12-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir faster-whisper==1.2.1 pymongo==4.20.2 av==16.1.0

RUN HF_HUB_DISABLE_XET=1 python -c "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-base.en', revision='3d3d5dee26484f91867d81cb899cfcf72b96be6c', local_dir='base.en', allow_patterns=['config.json', 'model.bin', 'tokenizer.json', 'vocabulary.txt'])"

ENV HF_HUB_OFFLINE=1

COPY client.py metrics.py transcribe.py ./

CMD ["python", "client.py"]
