# 1. Use Python 3.10 Slim (Lightweight)
FROM python:3.10-slim

# 2. Set working folder
WORKDIR /app

# 3. Install ONLY the essentials 
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 4. Copy and Install Python libraries
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy your code
COPY . .

# 6. Expose the port
EXPOSE 8501

# 7. Run the app
CMD ["python", "-m", "streamlit", "run", "app/frontend.py"]