FROM python:3.10-slim
RUN pip install psycopg2-binary
WORKDIR /app
COPY . .
# чтобы видеть stdout в реальном времени
ENV PYTHONUNBUFFERED=1 
CMD ["python", "main.py"]