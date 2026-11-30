# TACTILE

![Lint-free](https://github.com/nyu-software-engineering/containerized-app-exercise/actions/workflows/lint.yml/badge.svg)
![Machine Learning Client CI](https://github.com/software-students-fall2026/containerized-app-exercise-team-thanks/actions/workflows/machine-learning-client.yml/badge.svg)
![Web App CI](https://github.com/software-students-fall2026/containerized-app-exercise-team-thanks/actions/workflows/web-app.yml/badge.svg)

TACTILE is an interactive music making platform where users can upload audio to generate instruments and layer them together to create music compositions

## Team

- [Robert](https://github.com/rfang1224)
- [Belle](https://github.com/nonyembaezue)
- [Ben](https://github.com/benzaslavsky)
- [Sally](https://github.com/sallyhegab)
- [Selma](https://github.com/berrizy)

## Architecture

The system runs with 3 docker containers:

- MongoDB: The database
- Web-App: The python flask web app application
- Machine-Learning-Client: The machine learning client that processes and analyzes audio

## Prerequisites

- Git
- Docker and Docker Compose
- Python 3 with `pip` and `pipenv`

## Configuration

Create a `.env` file based on the `.env.example` file in the repo root and provide actual values for the dummy values:

```bash
cp .env.example .env
```

| Variable | Description |
| :--- | :--- |
| `MONGO_URI` | MongoDB connection string |
| `MONGO_DBNAME` | MongoDB database name |
| `SECRET_KEY` | Secret key used by the Flask web application for sessions and authentication |

No starter data is required

## Dependencies

Each subsystem has dependencies in `Pipfile` and `Pipfile.lock` with `pipenv`

1. Make sure Python 3 and pipenv are installed

`pip install pipenv`

2. Navigate to the subsystem directory containing the `Pipfile`

```bash
cd web-app
```

```bash
cd machine-learning-client
```

3. Install dependencies from the `Pipfile`

```bash
pipenv install
```

4. Run commands inside the environment using `pipenv run`

- in web-app:
```bash
pipenv run python app.py
```

- in machine-learning-client:
```bash
pipenv run python main.py
```

## Running

1. Make sure Docker is running

2. Start all containers together with Docker Compose:

```bash
docker compose up --build
```

3. Open the web app at `http://localhost:5001`
