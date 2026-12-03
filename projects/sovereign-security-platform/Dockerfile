FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PLATFORM_STATE_DB=/var/lib/sovereign-platform/control-plane.sqlite3

WORKDIR /opt/sovereign-platform
COPY requirements.txt ./
COPY requirements-postgres.txt ./
ARG INSTALL_POSTGRES=0
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && if [ "$INSTALL_POSTGRES" = "1" ]; then python -m pip install --no-cache-dir -r requirements-postgres.txt; fi \
    && useradd --create-home --uid 10001 --shell /usr/sbin/nologin platform \
    && mkdir -p /var/lib/sovereign-platform \
    && chown -R platform:platform /opt/sovereign-platform /var/lib/sovereign-platform

COPY app ./app
USER platform
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
