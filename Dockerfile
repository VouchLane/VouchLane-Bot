FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN useradd --create-home --uid 10001 store
COPY requirements.txt .
RUN --mount=type=secret,id=build_ca,target=/etc/ssl/certs/ca-certificates.crt pip install --no-cache-dir -r requirements.txt
COPY --chown=store:store . .
USER store
CMD ["python", "main.py"]
