FROM python:3.13.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
# Alembic migrations, so the deployer can create the tables from the image: alembic upgrade head
COPY alembic.ini .
COPY alembic ./alembic

ENV PYTHONUNBUFFERED=1

CMD ["python", "-m", "src.main"]
