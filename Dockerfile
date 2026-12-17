FROM python:3.13-alpine
WORKDIR /app
COPY server.py .
COPY static ./static
ENV PORT=8080 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER nobody
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=4s --start-period=5s CMD wget -qO- http://127.0.0.1:${PORT}/healthz || exit 1
CMD ["python", "-I", "server.py"]
