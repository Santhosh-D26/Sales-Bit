# ML Engine Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for ML libraries
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ make libpq-dev && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN python -c "import cmdstanpy; cmdstanpy.install_cmdstan()" && \
    rm -rf /usr/local/lib/python3.11/site-packages/prophet/stan_model/cmdstan-*

# Copy application code
COPY . .

# Create model storage directory
RUN mkdir -p /app/models/saved

EXPOSE 8001

CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8001", "--reload"]
