const dashboardError = document.getElementById("dashboard-error");
const gameHistory = document.getElementById("game-history");
const accuracyChart = document.getElementById("accuracy-chart");

// retrieve data from Flask
async function fetchData(url) {
    const response = await fetch(url);

    if (!response.ok) {
        throw new Error("Unable to retrieve dashboard data.");
    }

    return response.json();
}

function updateStatistic(id, value) {
    document.getElementById(id).textContent = value;
}

// load dashboard statistics
async function loadStatistics() {
    const data = await fetchData("/api/statistics");

    updateStatistic("games-played", data.games_played);
    updateStatistic("high-score", data.high_score);
    updateStatistic("gestures-analyzed", data.gestures_analyzed);

    updateStatistic("correct-attempts", data.correct_attempts);
    updateStatistic("incorrect-attempts", data.incorrect_attempts);
    updateStatistic("inconclusive-attempts", data.inconclusive_attempts);
    updateStatistic("total-attempts", data.total_attempts);

    const evaluatedAttempts =
        data.correct_attempts + data.incorrect_attempts;

    const accuracy = evaluatedAttempts > 0
        ? `${data.accuracy}%`
        : "—";

    updateStatistic("accuracy", accuracy);
    updateStatistic("chart-accuracy", accuracy);

    updateAccuracyChart(data);
}

function updateAccuracyChart(data) {
    const evaluatedAttempts =
        data.correct_attempts + data.incorrect_attempts;

    if (evaluatedAttempts === 0) {
        accuracyChart.style.background = "#e5e7eb";
        return;
    }

    const accuracy = Math.min(
        100,
        Math.max(0, data.accuracy)
    );

    accuracyChart.style.background = `
        conic-gradient(
            #22c55e 0% ${accuracy}%,
            #f87171 ${accuracy}% 100%
        )
    `;
}

// format database timestamps
function formatDate(timestamp) {
    if (!timestamp) {
        return "—";
    }

    const date = new Date(timestamp);

    if (Number.isNaN(date.getTime())) {
        return "—";
    }

    return date.toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        year: "numeric"
    });
}

function createCell(value) {
    const cell = document.createElement("td");

    cell.textContent = value;

    return cell;
}

function showHistoryMessage(message) {
    gameHistory.replaceChildren();

    const row = document.createElement("tr");
    const cell = createCell(message);

    cell.colSpan = 5;

    row.appendChild(cell);
    gameHistory.appendChild(row);
}

// load last games
async function loadGameHistory() {
    const data = await fetchData("/api/history");

    gameHistory.replaceChildren();

    if (data.games.length === 0) {
        showHistoryMessage("No games recorded yet.");
        return;
    }

    data.games.forEach(game => {
        const row = document.createElement("tr");

        row.appendChild(
            createCell(game.player || "Anonymous")
        );

        row.appendChild(
            createCell(formatDate(game.started_at))
        );

        row.appendChild(
            createCell(game.best_score)
        );

        row.appendChild(
            createCell(
                `${game.rounds_played}/${game.max_rounds}`
            )
        );

        // game completion status
        const statusCell = document.createElement("td");
        const status = document.createElement("span");

        status.textContent = game.finished
            ? "Completed"
            : "Unfinished";

        status.className = game.finished
            ? "status-completed"
            : "status-unfinished";

        statusCell.appendChild(status);
        row.appendChild(statusCell);

        gameHistory.appendChild(row);
    });
}

// initialize the dashboard
async function loadDashboard() {
    dashboardError.textContent = "";

    const results = await Promise.allSettled([
        loadStatistics(),
        loadGameHistory()
    ]);

    if (results[0].status === "rejected") {
        dashboardError.textContent =
            "Unable to load dashboard statistics.";

        console.error(results[0].reason);
    }

    if (results[1].status === "rejected") {
        showHistoryMessage("Unable to load game history.");

        console.error(results[1].reason);
    }
}

// load data when the page opens
document.addEventListener("DOMContentLoaded", loadDashboard);