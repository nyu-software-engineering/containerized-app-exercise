#Python img 
FROM python:3.12

# Install FFmpeg for audio decoding
RUN apt-get update && apt-get install -y ffmpeg

WORKDIR /app

# Pipenv installation

RUN pip install --no-cache-dir pipenv

COPY Pipfile Pipfile.lock ./

RUN pipenv install --system --deploy

# Copy entire dir 
COPY . .

# Download the YAMNet sound classification model
RUN mkdir -p models && \
    curl -fL https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/float32/1/yamnet.tflite \
    -o models/yamnet.tflite

#Python Settings

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

CMD [ "python", "main.py"]