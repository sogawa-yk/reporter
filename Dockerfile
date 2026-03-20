FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml .
COPY src/ src/

RUN pip install --no-cache-dir ".[web]"

EXPOSE 8000

ENV WEB_LISTEN_HOST=0.0.0.0
ENV WEB_LISTEN_PORT=8000

CMD ["python", "-m", "reporter.web"]
