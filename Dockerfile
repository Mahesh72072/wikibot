# Start from a small Linux computer that already has Python
FROM python:3.12-slim

# Work inside the /app folder
WORKDIR /app

# Install libraries first (Docker caches this step, so rebuilds are faster)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy our code and website
COPY *.py ./
COPY static ./static

# Hugging Face expects the app on port 7860
EXPOSE 7860
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "7860"]