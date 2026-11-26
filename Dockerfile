FROM python:3.12-slim

WORKDIR /app

# Install dependencies first so this layer is cached when only code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# Run as an unprivileged user: a compromised app gets no root inside the container.
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000
# 0.0.0.0 so the service is reachable from outside the container
# Create tables once, then replace the shell with gunicorn (exec) so it receives stop signals.
CMD ["sh", "-c", "flask --app app init-db && exec gunicorn --bind 0.0.0.0:8000 --workers 2 'app:create_app()'"]
