FROM python:3.12-slim

WORKDIR /app

COPY requirements-mcp.txt .
RUN pip install --no-cache-dir -r requirements-mcp.txt

COPY blog_mcp_server.py .

# Render/Railway inject $PORT; the server reads it. /mcp is the endpoint path.
CMD ["python", "blog_mcp_server.py"]
