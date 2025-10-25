# Use Python 3.12 slim image as base
FROM python:3.12-slim

# Set working directory in container
WORKDIR /app

# Install uv
RUN pip install uv

# Copy project configuration files
COPY pyproject.toml uv.lock README.md ./

# Copy the source code
COPY src/ ./src/

RUN uv venv

# Install dependencies using uv
RUN uv pip install -e .

# Command to run the application
# CMD ["python", "-m", "sampling.server"]


# Expose the port the app runs on
EXPOSE 8080

#Heakth check endpoint
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health').read()" || exit 1


# Command to run the application
CMD ["uv", "run", "sampling-elicitation"]
