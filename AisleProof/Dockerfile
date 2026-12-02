FROM python:3.12-slim
WORKDIR /bench
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python restore_images.py
CMD ["python", "-m", "aisleproof", "verify", "sample"]
