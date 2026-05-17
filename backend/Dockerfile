FROM python:3.12-slim

# Prevents Python from buffering stdout/stderr, ensuring logs appear in real time
# in Docker. Without this, container logs can be delayed or lost on crash.
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Install jeip_core first — it changes less often than backend code,
# so Docker can cache this layer across rebuilds.
COPY ../packages/core /packages/core
RUN pip install --no-cache-dir -e /packages/core

# Install backend dependencies in a separate layer for the same caching reason.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend application code last — this is the layer that changes most often.
COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
