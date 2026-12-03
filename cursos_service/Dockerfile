FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY cursos_api/ ./cursos_api/

EXPOSE 8002

CMD ["uvicorn", "cursos_api.main:app", "--host", "0.0.0.0", "--port", "8002"]
