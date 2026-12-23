FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
COPY wheels/ /wheels/
RUN python -m pip install --no-index --no-cache-dir --require-hashes \
    --find-links=/wheels -r requirements.txt
RUN useradd -m campus && mkdir /data && chown campus:campus /data
COPY app/ ./app/
USER campus
EXPOSE 8080
CMD ["python", "-m", "app.api.v1"]
