
# Simon Says Camera Challenge — Architecture

## Project Overview

Simon Says Camera Challenge is a webcam-based game where players respond to commands using hand gestures.

The application consists of three Docker containers:

1. Flask web application
2. Python machine learning client
3. MongoDB database

Docker Compose manages the containers, networking, environment configuration, and database persistence.

## Web Application

Directory: `web-app/`

Responsibilities:

- Display the game interface and capture webcam images through the browser.
- Forward captured images to the ML client through HTTP requests.
- Generate Simon Says instructions using the game logic module.
- Evaluate recognized gestures against the current instruction.
- Manage scoring, retries, and five-round game progression.
- Store game results and gesture attempts in MongoDB.
- Display final results, high scores, game history, and dashboard statistics.

Main components:

- `app.py` — Flask application and API endpoints.
- `game_logic.py` — Game rules, scoring, and round management.
- `database.py` — Database storage and retrieval.
- `templates/` — HTML pages.
- `static/` — JavaScript and CSS.

## Machine Learning Client

Directory: `machine-learning-client/`

Responsibilities:

- Receive captured images through the recognition API.
- Process images using OpenCV.
- Detect hand landmarks using MediaPipe.
- Classify hand gestures based on landmark positions.
- Return recognition results to the web application.
- Store recognition results and processing metadata in MongoDB.

Main components:

- `client.py` — Flask recognition API.
- `gesture_detector.py` — Hand detection and gesture classification.
- `database.py` — Recognition result persistence.

Supported gestures:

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

The client also returns `no_hand` when no hand is detected and `unknown` when a detected gesture cannot be classified.

## MongoDB

The database uses the official `mongo:7` Docker image.

Database name: `simon_says`

Collections:

- `recognitions` — Gesture recognition results and processing metadata.
- `games` — Player information, scores, round progression, and completion status.
- `attempts` — Individual gesture attempts and gameplay results.

Both Python subsystems communicate with MongoDB using PyMongo.

A named Docker volume preserves database records across container restarts and recreation.

## System Communication

```text
             Browser / Webcam
                    |
                    v
             Flask Web App
              |          |
              v          v
          Game Logic   ML Client
                         |
                         v
                  Gesture Detection
                         |
                         v
          Flask Web App    ML Client
                |              |
                v              v
                   MongoDB
                      |
                      v
               Flask Dashboard
```

### Gameplay Data Flow

1. The web application generates a game instruction.
2. The browser displays the instruction and captures a webcam image.
3. The browser sends the image to the web application.
4. The web application forwards the image to the ML client's `/recognize` endpoint.
5. The ML client analyzes the image, stores recognition data, and returns the recognized gesture.
6. The game logic evaluates the response and updates the player's score and round status.
7. The web application stores gameplay results in MongoDB.
8. The browser displays feedback and continues the game.
9. The dashboard retrieves stored records and displays gameplay statistics.

## Container Configuration

| Service | Default Port |
| --- | --- |
| Web Application | 5000 |
| Machine Learning Client | 5001 |
| MongoDB | 27017 |

Internal service connections:

- Web app to ML client: `http://ml-client:5001`
- Python subsystems to MongoDB: `mongodb://mongodb:27017`

All three services communicate through the shared Docker Compose network.

## Testing and Code Quality

- Each Python subsystem has its own Pipfile and tests directory.
- Pytest provides automated unit testing.
- Pytest-flask supports web application testing.
- Mocked database connections isolate database tests.
- Black and Pylint enforce formatting and code quality.
- Independent GitHub Actions workflows enforce testing, minimum 80% code coverage, and Docker image builds.

## Implementation Status

The following components have been implemented and verified:

- Hand gesture recognition and HTTP API.
- Game rules, scoring, and round progression.
- Webcam-based gameplay interface.
- Results screen and dashboard.
- MongoDB integration and persistent storage.
- Dockerfiles and Docker Compose configuration.
- Automated tests and continuous integration.

Full containerized gameplay and database persistence have been manually tested.

See [README.md](./README.md) for installation, configuration, gameplay, and testing instructions.