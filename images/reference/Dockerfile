FROM docker.io/library/python:3.13-slim-bookworm@sha256:2250ab58be81eeb3fc8bf1aed26c0cf3f3067a82646d2d769e032613e7432d7f
COPY requirements.lock /tmp/requirements.lock
RUN pip install --no-cache-dir --require-hashes -r /tmp/requirements.lock && rm /tmp/requirements.lock
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
USER 65532:65532
ENTRYPOINT ["mcp-server-time"]
