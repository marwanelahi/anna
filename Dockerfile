FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1
ENV HF_HOME=/app/cache

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Run Anna as a normal user (number 1000), not as root
RUN useradd --create-home --uid 1000 anna \
    && mkdir -p /app/cache /app/data \
    && chown -R anna:anna /app/cache /app/data

USER anna

EXPOSE 8000

CMD ["uvicorn", "app.server:app", "--host", "0.0.0.0", "--port", "8000"]
