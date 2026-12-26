FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PORT=8000 LP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates ffmpeg libegl1 libgl1 libgl1-mesa-dri libegl-mesa0 espeak-ng fonts-noto-core fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ARG HINDI_VOICES=0
RUN if [ "$HINDI_VOICES" = "1" ]; then pip install --no-cache-dir onnx && python setup_hindi.py && pip uninstall -y onnx; fi
RUN useradd -m studio && mkdir -p /app/renders && chown -R studio:studio /app
USER studio
EXPOSE 8000
CMD ["sh","-c","exec gunicorn --workers 1 --threads 4 --timeout 120 --bind 0.0.0.0:${PORT:-8000} app:app"]
