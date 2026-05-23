FROM python:3.10-slim
RUN pip install flask psycopg2-binary
WORKDIR /app
COPY . .
ENV PYTHONUNBUFFERED=1
CMD ["python", "app.py"]  