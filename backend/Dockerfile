FROM python:3.12-slim-bullseye

# Set work directory
WORKDIR /opt/app-root

# Install system dependencies including ffmpeg
RUN apt-get update && apt-get install -y ffmpeg && rm -rf /var/lib/apt/lists/*

# Create processing directory for temporary files during video ingestion
RUN mkdir -p /opt/app-root/processing

# Copy Python Project Files
COPY . /opt/app-root

# Install uv and project dependencies
RUN pip install uv && uv sync --no-dev

# Expose default port
EXPOSE 8080

# Run the application
CMD ["uv", "run", "uvicorn", "video_studio.api:app", "--host", "0.0.0.0", "--port", "8080"]
