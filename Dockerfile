FROM python:3.10-slim

# Install system dependencies required for ffmpeg and whisperx
RUN apt-get update && apt-get install -y \
    ffmpeg \
    git \
    && rm -rf /var/lib/apt/lists/*

# Create a non-root user and switch to it
RUN useradd --create-home appuser
USER appuser
WORKDIR /home/appuser/app

# Copy requirements first to leverage Docker layer caching
COPY requirements.txt .

# Install Python dependencies and update yt-dlp to the latest version
RUN pip install --no-cache-dir --user -r requirements.txt && \
    pip install --no-cache-dir --user --upgrade yt-dlp

# Add the user's local bin to the PATH
ENV PATH="/home/appuser/.local/bin:${PATH}"

# Copy the rest of the application code
COPY . .

# Set the entrypoint for the container
CMD ["python", "-u", "main.py"]