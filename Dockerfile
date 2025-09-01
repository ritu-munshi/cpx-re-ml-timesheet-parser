# syntax=docker/dockerfile:1
FROM python:3.11-slim AS base
ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

# Install system packages required for ODBC / pyodbc and building wheels
# unixodbc provides libodbc.so.2 which fixes ImportError: libodbc.so.2: cannot open
RUN apt-get update \
	&& apt-get install -y --no-install-recommends \
	   build-essential \
	   gcc \
	   g++ \
	   unixodbc \
	   unixodbc-dev \
	   apt-transport-https \
	   ca-certificates \
	   curl \
	&& rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
# Install Python deps (wheels may need build tools installed)
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# Development stage
FROM base AS dev
CMD ["uvicorn", "app.main:app", "--reload", "--host", "0.0.0.0", "--port", "8000"]

# Production stage
FROM base AS prod
ENV PYTHONUNBUFFERED=1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
