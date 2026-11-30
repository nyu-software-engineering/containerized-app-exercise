[![Lint checks](https://github.com/software-students-fall2026/containerized-app-exercise-pythonists/actions/workflows/lint.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/containerized-app-exercise-pythonists/actions/workflows/lint.yml)
[![ml client ci](https://github.com/software-students-fall2026/containerized-app-exercise-pythonists/actions/workflows/ml-client.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/containerized-app-exercise-pythonists/actions/workflows/ml-client.yml)

<!-- Add the web app and ML client build and test badges when their workflows are available. -->

# Filler Word Coach

Filler Word Coach helps you practice speaking. Record a short talk in your browser to see your transcript, how often you use filler words like "um" and "uh," how fast you speak, and where you pause. The dashboard is designed to track how your filler rate and speaking pace change across sessions.

## Run with Docker Compose

Docker Compose defines three services. The Flask web app serves the recording page and dashboard, the Python ML client uses faster-whisper to transcribe recordings, and MongoDB stores the audio and session data. The ML client treats a gap of at least 1.5 seconds between words as a pause.

### Set up the environment

From a fresh clone, copy the [environment template](env.example) to `.env` in the repository root.

```sh
cp env.example .env
```

On Windows PowerShell, use `Copy-Item env.example .env`.

The template uses `MONGO_URI=mongodb://localhost:27017/` for commands running on your machine. Compose connects its app containers to `mongodb` on the internal network. `MONGO_DB_NAME` sets the database for the ML worker and seed script and defaults to `filler_word_coach`.

### Start the full app

The full stack is still being integrated. The planned startup command runs from the repository root.

```sh
docker compose up --build
```

Compose maps the web app to `http://localhost:5000`. Use `docker compose down` to stop the services.

### Load sample sessions

From the repository root, start MongoDB and install the dependencies needed by the [seed script](scripts/seed.py). Use Python 3.12 and Pipenv.

```sh
docker compose up --wait mongodb
cd web-app
pipenv sync --python 3.12
```

Run the seed script from `web-app` with the root `.env` file.

```sh
PIPENV_DOTENV_LOCATION=../.env pipenv run python ../scripts/seed.py
```

On Windows PowerShell, use these two commands for the same step.

```powershell
$env:PIPENV_DOTENV_LOCATION = "../.env"
pipenv run python ../scripts/seed.py
```

Each run replaces the sessions whose labels start with `Sample session` and inserts eight completed sessions for the dashboard.

## Local development

Install a stable release of Python 3.12 and [Pipenv](https://pipenv.pypa.io/en/latest/). Start each block from the repository root. If Pipenv selects a different Python installation, use the full path to your Python 3.12 executable in place of `3.12` in the command.

### Web app

Install dependencies and run the Flask page tests.

```sh
cd web-app
pipenv sync --dev --python 3.12
pipenv run python -m pytest
```

### ML client

Install dependencies from the lockfile and run the ML client tests.

```sh
cd machine-learning-client
pipenv sync --dev --python 3.12
pipenv run python -m pytest
```

The [test audio](machine-learning-client/tests/fixtures/README.md) includes short clips with reference filler counts and a clip with a long pause. The fixture notes explain where the audio came from and how to read the expected counts.

## Team

- [Hoang Ngo](https://github.com/ogngnaoh)
- [Jolie Leong](https://github.com/jl15113)
- [Layan Alyas](https://github.com/layan-al)
- [Ray Yang](https://github.com/rayyang262)
- [Ryan Lin](https://github.com/ryanwlin)
