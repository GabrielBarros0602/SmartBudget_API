# The same version as .python-version, which is what the tests run on.
FROM python:3.15-slim AS build

RUN python -m venv /venv
COPY requirements.txt .
RUN /venv/bin/pip install --no-cache-dir -r requirements.txt


FROM python:3.15-slim

ENV PATH=/venv/bin:$PATH \
    PYTHONUNBUFFERED=1

COPY --from=build /venv /venv

WORKDIR /srv
COPY alembic.ini .
COPY alembic alembic
COPY app app

# Owns nothing here, so the process cannot rewrite its own code. By number, so
# an orchestrator that refuses root can tell without reading /etc/passwd.
USER 10001

EXPOSE 8000

# Starts the API and nothing else: migrations are a separate command (ADR-004).
# The server would otherwise believe the X-Forwarded-For of some connections, and
# the client can write that one. CLIENT_ADDRESS_HEADER is what decides.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers"]
