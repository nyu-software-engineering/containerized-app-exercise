# TACTILE

[![Lint-free](https://github.com/software-students-fall2026/containerized-app-exercise-team-thanks/actions/workflows/lint.yml/badge.svg)](https://github.com/software-students-fall2026/containerized-app-exercise-team-thanks/actions/workflows/lint.yml)
[![Machine Learning Client CI](https://github.com/software-students-fall2026/containerized-app-exercise-team-thanks/actions/workflows/machine-learning-client.yml/badge.svg)](https://github.com/software-students-fall2026/containerized-app-exercise-team-thanks/actions/workflows/machine-learning-client.yml)
[![Web App CI](https://github.com/software-students-fall2026/containerized-app-exercise-team-thanks/actions/workflows/web-app.yml/badge.svg)](https://github.com/software-students-fall2026/containerized-app-exercise-team-thanks/actions/workflows/web-app.yml)

TACTILE is an interactive music-making web app. Users record or upload everyday sounds, TACTILE analyzes each one and turns it into an instrument, and users layer those instruments together into their own compositions.

## Team

- [Robert](https://github.com/rfang1224)
- [Belle](https://github.com/nonyembaezue)
- [Ben](https://github.com/benzaslavsky)
- [Sally](https://github.com/sallyhegab)
- [Selma](https://github.com/berrizy)

## Architecture

The system runs as three Docker containers:

| Container | What it does |
| :--- | :--- |
| `mongodb` | MongoDB database that stores users, sounds, and audio files |
| `web-app` | Flask web app where users sign up, upload sounds, and browse, search, edit, and delete them |
| `machine-learning-client` | Python client that analyzes uploaded audio and turns it into instruments |

## Prerequisites

- [Git](https://git-scm.com/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (includes Docker Compose)
- Python 3.10 and [pipenv](https://pipenv.pypa.io/) (only needed to run tests or run without Docker)

## Configuration

1. Copy the example environment file in the repo root:

    ```bash
    cp .env.example .env
    ```

2. Open `.env` and replace `SECRET_KEY` with your own random string.

| Variable | Description |
| :--- | :--- |
| `SECRET_KEY` | Secret key Flask uses to sign login sessions |
| `WEB_PORT` | Port the web app is served on (default `5001`) |
| `MONGO_URI` | MongoDB connection string, only used when running without Docker |
| `MONGO_DBNAME` | MongoDB database name, only used when running without Docker |

When you use Docker Compose, `MONGO_URI` and `MONGO_DBNAME` are set for you in `docker-compose.yml`.

## Running the app

1. Make sure Docker is running.

2. Build and start all three containers:

    ```bash
    docker compose up --build
    ```

3. Open [http://localhost:5001](http://localhost:5001), sign up, and log in.

4. To stop everything:

    ```bash
    docker compose down
    ```

## Starter data (optional)

No starter data is required. To fill your account with five sample sounds, sign up first and then run:

```bash
docker compose exec web-app python seed.py <your-username>
```

## Running the tests

Each subsystem has its own dependencies in its `Pipfile`. To run a subsystem's tests:

1. Install pipenv:

    ```bash
    pip install pipenv
    ```

2. Go into the subsystem folder, either `web-app` or `machine-learning-client`:

    ```bash
    cd web-app
    ```

3. Install its dependencies, including the test tools:

    ```bash
    pipenv sync --dev
    ```

4. Run the tests with a coverage report:

    ```bash
    pipenv run pytest --cov=.
    ```

The tests use a fake in-memory database, so MongoDB does not need to be running.
