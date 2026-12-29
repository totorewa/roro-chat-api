# Use official Python base image
FROM python:3.13-alpine

# Set working directory
WORKDIR /app

# Copy requirements first to leverage Docker cache
COPY requirements.txt constraints.txt ./
RUN pip install --no-cache-dir -r requirements.txt -c constraints.txt

# Copy application files
COPY . .

# Run as a normal user, who can only write to config and data
RUN adduser -D -H -u 10001 app && mkdir -p config data/gamestates && chown -R app config data
USER app

# Expose the port
EXPOSE 8080

# Run the API
ENTRYPOINT ["fastapi", "run", "main.py", "--port", "8080"]
