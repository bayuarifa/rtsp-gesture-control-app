FROM python:3.11-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OPENCV_FFMPEG_THREADS=1 OPENCV_FFMPEG_CAPTURE_OPTIONS=rtsp_transport;tcp
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl libgl1 libglib2.0-0 libportaudio2 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir --only-binary=:all: -r requirements.txt && python -m pip check
COPY fetch_models.sh ./
RUN sh fetch_models.sh
COPY main.py test_main.py ./
RUN python -m unittest -v && python main.py --smoke-test
CMD ["python","main.py"]
