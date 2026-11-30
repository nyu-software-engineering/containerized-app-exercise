const playButton = document.getElementById("play-button");
const welcomeScreen = document.getElementById("welcome-screen");
const cameraScreen = document.getElementById("camera-screen");
const webcam = document.getElementById("webcam");
const cameraError = document.getElementById("camera-error");

const countdownOverlay = document.getElementById("countdown-overlay");
const countdownNumber = document.getElementById("countdown-number");
const gameHeading = document.getElementById("game-heading");
const gameInstruction = document.getElementById("game-instruction");

const gameStats = document.getElementById("game-stats");
const scoreDisplay = document.getElementById("score");
const roundCounter = document.getElementById("round-counter");
const roundProgress = document.getElementById("round-progress");
const roundSegments = document.querySelectorAll(".round-segment");
const gestureCommand = document.getElementById("gesture-command");
const roundTimer = document.getElementById("round-timer");
const timerDots = document.querySelectorAll(".timer-dot");
const gameFeedback = document.getElementById("game-feedback");
const captureCanvas = document.getElementById("capture-canvas");

const ROUND_TIME = 3;

const gestureLabels = {
    open_palm: "Show an open palm",
    fist: "Make a fist",
    thumbs_up: "Give a thumbs up",
    peace_sign: "Make a peace sign",
    pointing: "Point your index finger",
    finger_gun: "Make a finger gun",
    rock_horns: "Make rock horns",
    three_fingers: "Hold up three fingers",
    shaka: "Make a shaka sign",
    pinky_up: "Raise your pinky"
};

let cameraStream = null;
let gameId = null;
let totalRounds = 5;
let currentRound = 0;
let score = 0;
let bestScore = 0;

playButton.addEventListener("click", startCamera);

async function apiRequest(url, options = {}) {
    const response = await fetch(url, options);
    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.error || "Request failed.");
    }

    return data;
}

function postJSON(url, data) {
    return apiRequest(url, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(data)
    });
}

// Request webcam permission
async function startCamera() {
    playButton.disabled = true;
    cameraError.textContent = "";

    try {
        cameraStream = await navigator.mediaDevices.getUserMedia({
            video: true,
            audio: false
        });

        webcam.srcObject = cameraStream;

        welcomeScreen.classList.add("hidden");
        cameraScreen.classList.remove("hidden");

        await webcam.play();
        await startCountdown();
        await startGame();

    } catch (error) {
        stopCamera();

        cameraScreen.classList.add("hidden");
        welcomeScreen.classList.remove("hidden");

        cameraError.textContent = error.message;

        console.error(error);

    } finally {
        playButton.disabled = false;
    }
}

function stopCamera() {
    if (cameraStream) {
        cameraStream.getTracks().forEach(track => track.stop());
        cameraStream = null;
        webcam.srcObject = null;
    }
}

// Delay helper
function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

async function startCountdown() {
    gameStats.classList.add("hidden");
    roundProgress.classList.add("hidden");
    gestureCommand.classList.add("hidden");
    roundTimer.classList.add("hidden");

    gameFeedback.textContent = "";
    gameHeading.textContent = "Get Ready!";
    gameInstruction.textContent =
        "Make sure your hand is clearly visible.";

    countdownOverlay.classList.remove("hidden");

    for (let count = 3; count > 0; count--) {
        countdownNumber.textContent = count;

        countdownNumber.classList.remove("countdown-pop");
        void countdownNumber.offsetWidth;
        countdownNumber.classList.add("countdown-pop");

        await sleep(1000);
    }

    countdownNumber.textContent = "GO!";

    await sleep(700);

    countdownOverlay.classList.add("hidden");
}

async function startGame() {
    const data = await postJSON("/api/game/start", {});

    gameId = data.game_id;
    totalRounds = data.max_rounds;
    bestScore = data.best_score;
    score = 0;

    scoreDisplay.textContent = score;

    gameStats.classList.remove("hidden");
    roundProgress.classList.remove("hidden");
    gestureCommand.classList.remove("hidden");
    roundTimer.classList.remove("hidden");

    for (let round = 0; round < totalRounds; round++) {
        await startRound();
    }

    endGame();
}

async function startRound() {
    const data = await postJSON("/api/round/start", {
        game_id: gameId
    });

    if (data.game_over) {
        bestScore = data.best_score;
        return;
    }

    currentRound = data.round;
    score = data.score;

    scoreDisplay.textContent = score;
    roundCounter.textContent =
        `${currentRound}/${totalRounds}`;

    updateRoundProgress();

    gameFeedback.textContent = "";
    gestureCommand.textContent = "";
    gameHeading.textContent = `Round ${currentRound}`;
    gameInstruction.textContent = "Get ready!";

    await sleep(1000);

    let roundOver = false;

    while (!roundOver) {
        const result = await playInstruction();

        roundOver = result.round_over;
    }

    await sleep(1500);
}

async function playInstruction() {
    const instruction = await apiRequest(
        `/api/instruction?game_id=${encodeURIComponent(gameId)}`
    );

    gameHeading.textContent = instruction.simon_says
        ? "Simon Says..."
        : "Your command:";

    gestureCommand.textContent =
        `${gestureLabels[instruction.gesture]}!`;

    gameFeedback.textContent = "";
    gameFeedback.style.color = "white";

    await runRoundTimer();

    let result = await recognizeGesture();

    while (result.retry) {
        gameFeedback.textContent =
            "Gesture unclear. Try again!";

        gameFeedback.style.color = "#fde047";

        await sleep(700);
        await runRoundTimer();

        result = await recognizeGesture();
    }

    if (result.inconclusive) {
        gameFeedback.textContent = "Instruction skipped.";
        gameFeedback.style.color = "#fde047";

        await sleep(1000);

        return result;
    }

    score = result.score;
    bestScore = result.best_score;

    scoreDisplay.textContent = score;

    if (result.correct) {
        gameFeedback.textContent = "Correct! +1";
        gameFeedback.style.color = "#86efac";
    } else {
        gameFeedback.textContent = "Incorrect! Round over.";
        gameFeedback.style.color = "#fca5a5";
    }

    const detected = result.detected_gesture;

    gameInstruction.textContent =
        detected === "no_hand"
            ? "Detected: No hand"
            : `Detected: ${detected.replaceAll("_", " ")}`;

    await sleep(1000);

    return result;
}

async function runRoundTimer() {
    for (let time = ROUND_TIME; time > 0; time--) {
        gameInstruction.textContent =
            `${time} second${time === 1 ? "" : "s"} left!`;

        updateTimerDots(time);

        webcam.classList.remove("border-pulse");
        void webcam.offsetWidth;
        webcam.classList.add("border-pulse");

        await sleep(1000);
    }

    updateTimerDots(0);
    webcam.classList.remove("border-pulse");

    gameInstruction.textContent = "Recognizing gesture...";
}

function captureImage() {
    captureCanvas.width = webcam.videoWidth;
    captureCanvas.height = webcam.videoHeight;

    const context = captureCanvas.getContext("2d");

    context.drawImage(
        webcam,
        0,
        0,
        captureCanvas.width,
        captureCanvas.height
    );

    return new Promise((resolve, reject) => {
        captureCanvas.toBlob(blob => {
            if (blob) {
                resolve(blob);
            } else {
                reject(new Error("Image capture failed."));
            }
        }, "image/jpeg", 0.8);
    });
}

async function recognizeGesture() {
    const image = await captureImage();

    const formData = new FormData();

    formData.append("game_id", gameId);
    formData.append("image", image, "capture.jpg");

    return apiRequest("/api/recognize", {
        method: "POST",
        body: formData
    });
}

function updateRoundProgress() {
    roundSegments.forEach((segment, index) => {
        segment.classList.remove("active", "completed");

        if (index < currentRound - 1) {
            segment.classList.add("completed");
        } else if (index === currentRound - 1) {
            segment.classList.add("active");
        }
    });
}

function updateTimerDots(timeRemaining) {
    timerDots.forEach((dot, index) => {
        dot.classList.toggle(
            "inactive",
            index >= timeRemaining
        );
    });
}

function endGame() {
    gameHeading.textContent = "Game Complete!";
    gameInstruction.textContent =
        `Your best score was ${bestScore}!`;

    gameFeedback.textContent = "";

    gestureCommand.classList.add("hidden");
    roundTimer.classList.add("hidden");

    roundSegments.forEach(segment => {
        segment.classList.remove("active");
        segment.classList.add("completed");
    });

    stopCamera();
}

window.addEventListener("pagehide", stopCamera);