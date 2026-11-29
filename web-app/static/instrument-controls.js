document.addEventListener("DOMContentLoaded", () => {
    const audio = document.getElementById("audio-player");
    const volumeSlider = document.getElementById("volume-slider");
    const speedSlider = document.getElementById("speed-slider");
    const pitchSlider = document.getElementById("pitch-slider");
    const volumeValue = document.getElementById("volume-value");
    const speedValue = document.getElementById("speed-value");
    const pitchValue = document.getElementById("pitch-value");
    const resetButton = document.getElementById("reset-settings-btn");

    if (!volumeSlider || !speedSlider || !pitchSlider) {
        const volume = Number(audio.dataset.volume ?? 100);
        const speed = Number(audio.dataset.speed ?? 1);
        const pitch = Number(audio.dataset.pitch ?? 0);

        audio.volume = volume / 100;
        audio.preservesPitch = false;
        audio.playbackRate = speed * Math.pow(2, pitch / 12);
        return;
    }

    if (!volumeValue || !speedValue ||
        !pitchValue || !resetButton) {
        return;
    }

    function updateSettings() {
        const speed = Number(speedSlider.value);
        const pitch = Number(pitchSlider.value);
        const pitchFactor = Math.pow(2, pitch / 12);

        audio.volume = Number(volumeSlider.value) / 100;
        audio.preservesPitch = false;
        audio.playbackRate = speed * pitchFactor;

        volumeValue.textContent = volumeSlider.value + "%";
        speedValue.textContent = speedSlider.value + "x";
        pitchValue.textContent = pitchSlider.value + " semitones";
    }

    volumeSlider.addEventListener("input", updateSettings);
    speedSlider.addEventListener("input", updateSettings);
    pitchSlider.addEventListener("input", updateSettings);

    resetButton.addEventListener("click", () => {
        volumeSlider.value = 100;
        speedSlider.value = 1;
        pitchSlider.value = 0;
        updateSettings();
    });

    updateSettings();
});