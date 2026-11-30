FROM python:3.10-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN pip install --no-cache-dir pipenv==2024.4.0

COPY Pipfile Pipfile.lock ./

RUN pipenv install --system --deploy

COPY *.py ./
COPY templates ./templates
COPY static ./static

EXPOSE 5000

CMD ["flask", "--app", "app", "run", "--host=0.0.0.0", "--port=5000"]
