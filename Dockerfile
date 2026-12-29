FROM python:3.13-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY ui ui
RUN useradd --create-home appuser && mkdir /data && chown appuser /data
USER appuser