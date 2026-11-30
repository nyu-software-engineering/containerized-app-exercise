[![ML Client CI](https://github.com/software-students-fall2026/containerized-app-exercise-vision/actions/workflows/ml-client-ci.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/containerized-app-exercise-vision/actions/workflows/ml-client-ci.yml)
[![Web App CI](https://github.com/software-students-fall2026/containerized-app-exercise-vision/actions/workflows/web-app-ci.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/containerized-app-exercise-vision/actions/workflows/web-app-ci.yml)
[![Lint](https://github.com/software-students-fall2026/containerized-app-exercise-vision/actions/workflows/lint.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/containerized-app-exercise-vision/actions/workflows/lint.yml)

# Simon Says Camera Challenge

Simon Says Camera Challenge is an interactive, camera-based game that uses machine learning to recognize hand gestures. Players follow instructions displayed on the screen and perform gestures using their webcam. The application analyzes captured images, determines whether the player followed the instructions correctly, and tracks their score across five rounds.

The application also provides a dashboard where players can view game history, high scores, recognition activity, and gameplay statistics.

The system consists of three interconnected Docker containers: a machine learning client, a Flask web application, and a MongoDB database.

## Team Members

- [Sean Alliman](https://github.com/SeanA12) — Machine learning client, gesture recognition, recognition API, testing, and documentation.
- [Amitav Narayan](https://github.com/AmitavNarayan) — Game logic, scoring, round progression, and testing.
- [Sarah Toussaint](https://github.com/sarahtoussaint) — Web application, frontend, gameplay integration, dashboard, and testing.
- [Krishiv Seth](https://github.com/krishivseth) — MongoDB integration, data persistence, Docker Compose, and database testing.

## Features

- Webcam-based hand gesture recognition using MediaPipe and OpenCV.
- Ten supported hand gestures.
- Interactive Simon Says gameplay with timed instructions.
- Five elimination-based rounds per game.
- Automatic scoring and best-score tracking.
- Retry handling for unclear gesture predictions.
- Player names and final game results.
- Dashboard displaying game history and performance statistics.
- Persistent storage of gameplay and recognition data using MongoDB.
- Automated testing, formatting, linting, and Docker builds through GitHub Actions.

## System Architecture

The application consists of three independent subsystems:

| Subsystem | Description | Default Port |
| --- | --- | --- |
| Machine Learning Client | Analyzes webcam images, classifies hand gestures, and stores recognition results. | 5001 |
| Web Application | Provides the game interface, manages game logic, stores gameplay results, and displays the dashboard. | 5000 |
| MongoDB | Stores recognition results, game records, and gesture attempts. | 27017 |

The browser captures webcam images and sends them to the Flask web application. The web application forwards the images to the machine learning client for analysis. The recognized gesture is returned to the web application, where the game logic determines the result of the player's attempt.

Both the machine learning client and web application communicate with MongoDB using PyMongo.

Docker Compose manages all three containers and their shared network.

## Technologies Used

- Python 3.10
- Flask
- MediaPipe
- OpenCV
- NumPy
- MongoDB and PyMongo
- HTML, CSS, and JavaScript
- Docker and Docker Compose
- Pipenv
- Pytest and pytest-flask
- Black and Pylint
- GitHub Actions

## Requirements

Before running the application, ensure that you have:

- Git
- Docker Desktop for macOS or Windows, or Docker Engine with Docker Compose for Linux
- A modern web browser
- A working webcam with browser camera permissions

Docker must be running before starting the application.

A local Python installation is not required when running the application through Docker Compose.

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/software-students-fall2026/containerized-app-exercise-vision.git
cd containerized-app-exercise-vision
```

### 2. Configure Environment Variables (Optional)

The application includes an `env.example` file containing the default configuration values.

To customize the configuration, copy this file to `.env` in the repository root.

On macOS or Linux:

```bash
cp env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item env.example .env
```

The default configuration is:

```env
MONGO_DBNAME=simon_says
WEB_APP_PORT=5000
ML_CLIENT_PORT=5001
MONGO_PORT=27017
```

Creating a `.env` file is optional because Docker Compose uses these defaults automatically.

### 3. Build and Start the Containers

From the repository root, run:

```bash
docker compose up --build -d
```

This command builds the machine learning and web application images, downloads the official MongoDB image, and starts all three containers.

The initial build may take several minutes.

Verify that the containers are running:

```bash
docker compose ps
```

The following containers should be running:

- `simon-ml-client`
- `simon-web-app`
- `simon-mongodb`

The MongoDB container should report a healthy status.

### 4. Open the Application

Open the following address in your browser:

[http://localhost:5000](http://localhost:5000)

If you changed `WEB_APP_PORT`, use the configured port instead.

## How to Play

1. Enter your player name and click **PLAY**.
2. Allow the browser to access your webcam.
3. Wait for the initial countdown.
4. Follow the instructions displayed on the screen.
5. If the instruction begins with **Simon Says**, perform the requested gesture.
6. If the instruction does not begin with **Simon Says**, do not perform the requested gesture.
7. Each correct response increases your score. An incorrect response ends the current round.
8. Complete all five rounds to view your final results and best score.

Each instruction provides a three-second countdown before the application captures an image for recognition.

Unclear gesture predictions may trigger additional attempts. If the prediction remains inconclusive, the instruction is skipped without awarding points.

Players can start another game or visit the dashboard after completing a game.

### Supported Gestures

- Open Palm
- Fist
- Peace Sign
- Pointing
- Rock Horns
- Three Fingers
- Pinky Up
- Thumbs Up
- Finger Gun
- Shaka

For best recognition results, keep your hand clearly visible within the camera frame and play in a well-lit environment.

## Dashboard

The dashboard is available from the application's welcome and results screens, or directly at:

[http://localhost:5000/dashboard](http://localhost:5000/dashboard)

The dashboard displays:

- Games played
- All-time high score
- Gameplay accuracy
- Total gestures analyzed
- Gesture performance statistics
- Recent game history

Dashboard statistics are generated using data stored in MongoDB.

## Database Configuration and Persistence

The application uses the official `mongo:7` Docker image.

Both Python subsystems connect to MongoDB through the internal Docker network using:

```text
mongodb://mongodb:27017
```

The default database name is `simon_says`.

### Database Collections

| Collection | Stored Data |
| --- | --- |
| `recognitions` | Recognized gestures, hand detection status, image metadata, processing time, and timestamps. |
| `games` | Player names, game identifiers, best scores, rounds played, and completion status. |
| `attempts` | Requested gestures, detected gestures, correctness, round numbers, scores, and timestamps. |

No starter data or manual database initialization is required. Collections are created automatically as the application records gameplay activity.

MongoDB data is stored in a named Docker volume, `mongo-data`, allowing records to persist when containers are stopped or recreated.

To inspect the database, run:

```bash
docker compose exec mongodb mongosh simon_says
```

### Environment Variables

| Variable | Description | Default |
| --- | --- | --- |
| `MONGO_DBNAME` | Shared MongoDB database name | `simon_says` |
| `WEB_APP_PORT` | Published web application port | `5000` |
| `ML_CLIENT_PORT` | Published ML client port | `5001` |
| `MONGO_PORT` | Published MongoDB port | `27017` |

Docker Compose also configures the internal service connections automatically:

| Variable | Container Value |
| --- | --- |
| `MONGO_URI` | `mongodb://mongodb:27017` |
| `ML_CLIENT_URL` | `http://ml-client:5001` |

The default local development configuration does not require database credentials or external API keys. It is intended for local development rather than public deployment.

## Testing and Code Quality

Both Python subsystems have independent dependency configurations and automated tests.

To run tests locally, install Python 3.10 and Pipenv.

```bash
python -m pip install pipenv==2024.4.0
```

The tests use mocked database connections and do not require a running MongoDB container.

### Machine Learning Client

From the repository root:

```bash
cd machine-learning-client
pipenv sync --dev
pipenv run black --check .
pipenv run pylint client.py gesture_detector.py database.py tests/
pipenv run python -m pytest tests/ -v --cov=client --cov=gesture_detector --cov=database --cov-report=term-missing --cov-fail-under=80
```

### Web Application

From the repository root:

```bash
cd web-app
pipenv sync --dev
pipenv run black --check .
pipenv run pylint *.py tests/
pipenv run python -m pytest tests/ -v --cov=app --cov=game_logic --cov=database --cov-report=term-missing --cov-fail-under=80
```

### Verified Test Results

The following results were obtained during local testing of commit `4352603`:

| Subsystem | Tests Passed | Code Coverage | Pylint |
| --- | --- | --- | --- |
| Machine Learning Client | 25/25 | 96.67% | 10/10 |
| Web Application | 55/55 | 98.83% | 10/10 |

All 80 tests passed, and both subsystems exceeded the required minimum code coverage of 80%.

Both subsystems also passed Black formatting checks.

Full containerized gameplay, dashboard functionality, database storage, and database persistence after container recreation were manually verified.

## Continuous Integration

GitHub Actions provides independent CI workflows for the machine learning client and web application.

Each subsystem workflow performs:

- Dependency installation
- Black formatting checks
- Pylint checks
- Unit testing
- Minimum 80% code coverage enforcement
- Docker image builds

The workflows automatically run on pull requests targeting the main branch and when changes are pushed to the main branch.

A separate lint workflow also checks Python formatting and code quality across both subsystems.

The badges at the top of this README display the current workflow status.

## Stopping the Application

From the repository root, run:

```bash
docker compose down
```

This stops and removes the containers while preserving the MongoDB data volume.

To restart the application:

```bash
docker compose up -d
```

To rebuild the application after making code changes:

```bash
docker compose up --build -d
```

To remove the containers and permanently delete all stored database data:

```bash
docker compose down -v
```

Only use the last command if you intentionally want to reset the database.

## Troubleshooting

### Port Already in Use

If a default port is occupied, create a `.env` file using `env.example` and change the corresponding published port.

For example, to use port 5002 for the web application:

```env
WEB_APP_PORT=5002
```

Restart the containers and open:

[http://localhost:5002](http://localhost:5002)

On macOS, AirPlay Receiver may occupy port 5000. Changing the web application port or disabling AirPlay Receiver in System Settings resolves this conflict.

### Camera Access

If the webcam does not activate:

- Ensure that the browser has permission to access the camera.
- Close other applications that may be using the webcam.
- Access the application through localhost.
- Refresh the page and try again.

### Docker or Application Errors

Ensure Docker is running and inspect the container status:

```bash
docker compose ps
```

View recent logs:

```bash
docker compose logs --tail=50
```

## Assignment

This project was developed for the Containerized App Exercise in Software Engineering.

See [instructions.md](./instructions.md) for the original assignment requirements.