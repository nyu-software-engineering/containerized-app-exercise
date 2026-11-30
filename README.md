![Lint-free](https://github.com/nyu-software-engineering/containerized-app-exercise/actions/workflows/lint.yml/badge.svg)

# Containerized App Exercise

Build a containerized app that uses machine learning. See [instructions](./instructions.md) for details.


![Lint](https://github.com/software-students-fall2026/containerized-app-exercise-cozy-crabs/actions/workflows/lint.yml/badge.svg)
![ML Client CI](https://github.com/software-students-fall2026/containerized-app-exercise-cozy-crabs/actions/workflows/ml-client.yml/badge.svg)
![Web App CI](https://github.com/software-students-fall2026/containerized-app-exercise-cozy-crabs/actions/workflows/web-app.yml/badge.svg)

# Cozy Crabs Sound Classifier

Record a clip from your microphone in the browser, and our app tells you what it hears. A machine learning client uses Google's [YAMNet](https://www.tensorflow.org/hub/tutorials/yamnet) model to recognize sounds in each recording (speech, music, a dog barking, typing, and hundreds of other categories) and measures things like duration and loudness. The results are saved to a database, and a web dashboard shows your recording history, the sounds detected in each clip, and stats across all your recordings.

The system runs as three Docker containers:

- **`machine-learning-client/`** – a Python program that picks up new recordings, classifies them with YAMNet, and saves the results to the database
- **`web-app/`** – a Flask app for recording audio and viewing results on the dashboard
- **`mongodb`** – a MongoDB database that both of the above read from and write to

## Team

- [Angelina](https://github.com/ange285)
- [Anthony](https://github.com/aw4580)
- [Daran Tung](https://github.com/slvrtngd)
- [Sara Herschmann](https://github.com/saramhersch)
- [Tristan](https://github.com/Trisolis)

## Running the app

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows, macOS, or Linux)
- [Git](https://git-scm.com/downloads)

That's all you need to run the app. Python and pipenv are only needed to run tests or develop without Docker (see below).

### 1. Clone the repository

```bash
git clone https://github.com/software-students-fall2026/containerized-app-exercise-cozy-crabs.git
cd containerized-app-exercise-cozy-crabs
```

### 2. Set up environment variables

Copy the example file to create your own `.env`:

```bash
# macOS / Linux
cp .env.example .env

# Windows (PowerShell)
Copy-Item .env.example .env
```

Then open `.env` and fill in real values:

| Variable | What it is | Example |
| --- | --- | --- |
| `MONGO_URI` | Connection string for MongoDB. Inside Docker the host is the compose service name `mongodb`; running locally without Docker, use `localhost`. | `mongodb://mongodb:27017/voiceproject` |
| `FLASK_DEBUG` | `1` to turn on Flask debug mode during development, `0` otherwise | `1` |
| `SECRET_KEY` | Secret used by Flask to sign sessions. Set it to any long random string. | `change-me` |

Never commit `.env`. It is already listed in `.gitignore`.

### 3. Start all containers

```bash
docker compose up --build
```

This builds and starts the database, the web app, and the ML client together. Once everything is running, open **http://localhost:5000** in your browser.

To stop everything, press `Ctrl+C`, then run:

```bash
docker compose down
```

### 4. (Optional) Load starter data

To fill the dashboard with 20 fake recordings for testing, run this while the containers are up:

```bash
docker compose exec web-app python seed_data.py
```

You can run it again at any time. It only replaces previously seeded entries and leaves real recordings alone.

## Development

Each subsystem has its own dependencies managed with [pipenv](https://pipenv.pypa.io/) and needs Python 3.12.

```bash
pip install pipenv

cd web-app            # or machine-learning-client
pipenv install --dev
```

### Running tests

```bash
pipenv run pytest --cov=. --cov-report=term-missing
```

Each subsystem must keep at least 80% test coverage. CI fails below that.

### Formatting and linting

```bash
pipenv run black .
pipenv run pylint .
```

Both run automatically on every pull request.

## Continuous integration

GitHub Actions runs three workflows:

- **lint-free** – runs `black` and `pylint` on both subsystems for every push and pull request
- **ML Client CI** and **Web App CI** – install dependencies, run tests with coverage, and build each Docker image on every pull request to `main` and every merge to `main`

## Task board

See our [project board](https://github.com/orgs/software-students-fall2026/projects/102) for tasks and progress.