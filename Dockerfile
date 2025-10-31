# Use an official lightweight Python image
FROM python:3.11-slim

# Set working directory inside container
WORKDIR /app

# Copy project files into container
COPY . .

# Install Poetry
RUN pip install poetry

# Install dependencies via Poetry (without dev packages)
RUN poetry install --no-root --no-interaction --no-ansi

# Expose port for FastAPI
EXPOSE 8000

# Run the app
CMD ["poetry", "run", "uvicorn", "orchestrator.main:app", "--host", "0.0.0.0", "--port", "8000"]
