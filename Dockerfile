FROM python:3.12-slim

WORKDIR /app

# Copy application source and static frontend
COPY app.py ./
COPY static/ ./static/

ENV HOST=0.0.0.0
ENV PORT=8000

EXPOSE 8000

CMD ["python", "app.py"]
