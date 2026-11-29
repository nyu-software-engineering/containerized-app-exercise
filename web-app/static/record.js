let recorder = null;
let stream = null;
let chunks = [];
let blob = null;

const form = document.getElementById("add-sound-form")
const name = document.getElementById("name")
const start = document.getElementById("record-start")
const stops = document.getElementById("record-stop")

start.addEventListener("click", async() => {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    recorder = new MediaRecorder(stream);
    chunks = [];

    recorder.ondataavailable = function (event){
        chunks.push(event.data)
    };

    recorder.onstop = function(){
        stream.getTracks().forEach(function(track){
            track.stop();
        });

        blob = new Blob(chunks, { type: "audio/webm" });
    };

    recorder.start();
    start.disabled = true;
    stops.disabled = false;
});

stops.addEventListener("click", () => {
    recorder.stop();
    start.disabled = false;
    stops.disabled = true;
});

form.addEventListener("submit", function(event){
    if(!blob) return;

    event.preventDefault();
    var data = new FormData(form);
    data.set("audio_file", blob, "audio.webm");

    fetch(form.action, { method: "POST", body: data }).then(function(){
        window.location.href = form.dataset.homeUrl;
    });
});