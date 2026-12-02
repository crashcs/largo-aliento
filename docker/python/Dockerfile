# Imagen única para las tareas en Python del hito 1.
# Todo lo que la tarea necesita queda instalado aquí, porque el contenedor
# del agente corre sin red (--network none).
FROM python:3.13-slim

RUN pip install --no-cache-dir "pytest==8.3.5" \
    && useradd --create-home --uid 1000 agente \
    && mkdir -p /repo \
    && chown agente:agente /repo

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_INDEX=1

USER agente
WORKDIR /repo
CMD ["sleep", "infinity"]
