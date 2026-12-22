FROM python:3.11-slim

WORKDIR /app
COPY mcp_server/pyproject.toml /app/mcp_server/pyproject.toml
RUN pip install --no-cache-dir -e /app/mcp_server

COPY mcp_server /app/mcp_server

ENV PYTHONPATH=/app
EXPOSE 8001
CMD ["uvicorn", "mcp_server.server:app", "--host", "0.0.0.0", "--port", "8001"]
