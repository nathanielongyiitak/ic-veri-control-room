FROM python:3.11-slim

# Force the OS to patch all known vulnerabilities and clean up the cache
RUN apt-get update && apt-get upgrade -y && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install dependencies deterministically
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY . .

# Create a dummy log file just so the code has something to parse for testing
RUN echo "▲ TYPE: M1_Width\n▲ TYPE: Poly_Density\n▲ TYPE: M1_Width" > sample_run.log

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]