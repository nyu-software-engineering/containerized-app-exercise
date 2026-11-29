// Welcome screen elements
const playButton = document.getElementById("play-button");
const welcomeScreen = document.getElementById("welcome-screen");
const cameraScreen = document.getElementById("camera-screen");
const webcam = document.getElementById("webcam");
const cameraError = document.getElementById("camera-error");

// Countdown elements
const countdownOverlay = document.getElementById("countdown-overlay");
const countdownNumber = document.getElementById("countdown-number");
const gameHeading = document.getElementById("game-heading");
const gameInstruction = document.getElementById("game-instruction");

// Gameplay elements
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

// Game settings
const TOTAL_ROUNDS = 5;
const ROUND_TIME = 3;

const gestures = [
    "Raise both hands",
    "Raise your left hand",
    "Raise your right hand",
    "Make a T-pose",
    "Touch your head",
    "Touch your nose"
];

// Game state
let cameraStream = null;
let score = 0;
let currentRound = 0;
let selectedGestures = [];
let capturedImages = [];

playButton.addEventListener("click", startCamera);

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

    } catch (error) {
        stopCamera();

        cameraScreen.classList.add("hidden");
        welcomeScreen.classList.remove("hidden");

        cameraError.textContent =
            "Unable to start the game. Please check your camera permissions.";

        console.error(error);

    } finally {
        playButton.disabled = false;
    }
}

// Stop webcam access
function stopCamera() {
    if (cameraStream) {
        cameraStream.getTracks().forEach(track => track.stop());
        cameraStream = null;
        webcam.srcObject = null;
    }
}

// Wait for a specified amount of time
function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

// Starting countdown
async function startCountdown() {
    gameHeading.textContent = "Get Ready!";
    gameInstruction.textContent =
        "Make sure your upper body is visible.";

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

    await startGame();
}

// Randomly select five unique gestures
function selectGestures() {
    const shuffled = [...gestures];

    for (let i = shuffled.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));

        [shuffled[i], shuffled[j]] =
            [shuffled[j], shuffled[i]];
    }

    return shuffled.slice(0, TOTAL_ROUNDS);
}

// Initialize gameplay
async function startGame() {
    score = 0;
    currentRound = 0;
    capturedImages = [];
    selectedGestures = selectGestures();

    scoreDisplay.textContent = score;

    gameStats.classList.remove("hidden");
    roundProgress.classList.remove("hidden");
    gestureCommand.classList.remove("hidden");
    roundTimer.classList.remove("hidden");

    gameHeading.textContent = "Simon Says...";

    // Automatically play all five rounds
    for (let round = 0; round < TOTAL_ROUNDS; round++) {
        currentRound = round + 1;

        await playRound(selectedGestures[round]);
    }

    endGame();
}

// Play an individual round
async function playRound(gesture) {
    roundCounter.textContent =
        `${currentRound}/${TOTAL_ROUNDS}`;

    gestureCommand.textContent = `${gesture}!`;
    gameFeedback.textContent = "";

    updateRoundProgress();

    // Three-second round countdown
    for (let time = ROUND_TIME; time > 0; time--) {
        gameInstruction.textContent =
            `${time} second${time === 1 ? "" : "s"} left!`;

        updateTimerDots(time);

        // Pulse the webcam border
        webcam.classList.remove("border-pulse");
        void webcam.offsetWidth;
        webcam.classList.add("border-pulse");

        await sleep(1000);
    }

    updateTimerDots(0);
    webcam.classList.remove("border-pulse");

    // Capture the player's gesture
    const image = captureImage();

    capturedImages.push({
        round: currentRound,
        gesture: gesture,
        image: image
    });

    gameInstruction.textContent = "Image captured!";

    // Temporary pause before the next round
    await sleep(1000);
}

// Update the five-round progress bar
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

// Update the three countdown dots
function updateTimerDots(timeRemaining) {
    timerDots.forEach((dot, index) => {
        dot.classList.toggle(
            "inactive",
            index >= timeRemaining
        );
    });
}

// Capture a still image from the webcam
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

    return captureCanvas.toDataURL("image/jpeg", 0.8);
}

// Finish the game
function endGame() {
    gameHeading.textContent = "Game Complete!";
    gameInstruction.textContent = "All five rounds completed.";

    gestureCommand.classList.add("hidden");
    roundTimer.classList.add("hidden");

    roundSegments.forEach(segment => {
        segment.classList.remove("active");
        segment.classList.add("completed");
    });

    stopCamera();

    console.log(
        `Successfully captured ${capturedImages.length} images.`
    );
}

// Release the webcam when leaving the website
window.addEventListener("pagehide", stopCamera);