"""TACTILE machine learning client for retrieving and analyzing audio."""

import os
import io
import tempfile
import time

import gridfs
import librosa
import numpy as np
import pymongo
import soundfile as sf



def connect_to_database():
    """Connect to the TACTILE MongoDB database."""
    mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    database_name = os.getenv("MONGO_DBNAME", "tactile")

    client = pymongo.MongoClient(mongo_uri)
    client.admin.command("ping")

    database = client[database_name]

    return client, database


def analyze_audio(audio, sample_rate):
    """Extract audio features using librosa."""

    tempo, _ = librosa.beat.beat_track(y=audio, sr=sample_rate)

    spectral_centroid = librosa.feature.spectral_centroid(y=audio, sr=sample_rate)

    spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio, sr=sample_rate)

    zero_crossing_rate = librosa.feature.zero_crossing_rate(y=audio)

    rms = librosa.feature.rms(y=audio)

    return {
        "tempo": float(np.asarray(tempo).mean()),
        "spectral_centroid": float(np.mean(spectral_centroid)),
        "spectral_bandwidth": float(np.mean(spectral_bandwidth)),
        "zero_crossing_rate": float(np.mean(zero_crossing_rate)),
        "rms_energy": float(np.mean(rms)),
    }

def detect_transients(audio, sample_rate):
    """Detect individual sound events in an audio recording."""

    hop_length = 512

    onset_frames = librosa.onset.onset_detect(
        y=audio,
        sr=sample_rate,
        hop_length=hop_length,
        backtrack=True
    )

    onset_times = librosa.frames_to_time(
        onset_frames,
        sr=sample_rate,
        hop_length=hop_length
    )

    return onset_times.tolist()


def extract_percussion_samples(audio, sample_rate, onset_times):
    """Extract short percussion samples around detected transients."""

    samples = []
    sample_length = int(sample_rate * 0.25)
    last_onset = -1

    for onset_time in onset_times:

        if onset_time - last_onset < 0.12:
            continue

        start = max(0, int((onset_time - 0.015) * sample_rate))
        end = min(len(audio), start + sample_length)

        sample = audio[start:end]

        sample = librosa.util.fix_length(
            sample, size=sample_length
        )

        envelope = np.ones(sample_length)
        fade_start = int(sample_length * 0.65)
        envelope[fade_start:] = np.linspace(
            1.0, 0.0, sample_length - fade_start
        )

        sample = sample * envelope
        samples.append((sample, onset_time))

        last_onset = onset_time

    return samples


def transform_audio(audio, sample_rate, instrument="atmosphere", onset_times=None, bpm=100):
    """Transform everyday sounds into musical instrument sounds."""

    if instrument == "percussion":
        if onset_times is None:
            onset_times = detect_transients(audio, sample_rate)

        samples = extract_percussion_samples(
            audio, sample_rate, onset_times
        )

        if not samples:
            return audio

        # Use the detected BPM to create a sixteenth-note grid.
        bpm = max(float(bpm), 1)
        beat_duration = 60 / bpm
        step_duration = beat_duration / 4

        sample_times = [onset_time for _, onset_time in samples]

        # Quantize each detected tap to the nearest sixteenth note.
        quantized_times = [
            round(onset_time / step_duration) * step_duration
            for onset_time in sample_times
        ]

        sample_length = max(len(sample) for sample, _ in samples)

        composition_length = max(
            len(audio),
            int((max(quantized_times) * sample_rate) + sample_length)
        )

        composition = np.zeros(composition_length)

        # Give each detected tap its own position and character.
        for index, (sample, onset_time) in enumerate(samples):
            position = int(quantized_times[index] * sample_rate)

            pitch = [0, 1, -1, 2, 0, -1][index % 6]

            sample = librosa.effects.pitch_shift(
                sample, sr=sample_rate, n_steps=pitch
            )

            # Create musical accents based on beat position.
            step_index = int(round(quantized_times[index] / step_duration))

            beat_in_bar = (step_index // 4) % 4
            subdivision = step_index % 4

            if subdivision == 0:
                velocity = 1.0 if beat_in_bar in (0, 2) else 0.82
            elif subdivision == 2:
                velocity = 0.58
            else:
                velocity = 0.42

            sample = sample * velocity
            end = min(position + len(sample), len(composition))
            composition[position:end] += sample[:end - position]
            # Add a quiet, pitched-down layer on strong beats.
            if subdivision == 0 and beat_in_bar in (0, 2):
                low_layer = librosa.effects.pitch_shift(
                    sample, sr=sample_rate, n_steps=-12
                )

                low_layer = low_layer * 0.25

                low_end = min(position + len(low_layer), len(composition))
                composition[position:low_end] += low_layer[:low_end - position]

        transformed_audio = composition

    elif instrument == "bass":
        # Extract the sustained, harmonic body of the recording.
        harmonic = librosa.effects.harmonic(audio, margin=3.0)

        # Shift the harmonic material down one octave.
        bass = librosa.effects.pitch_shift(
            harmonic, sr=sample_rate, n_steps=-12
        )

        # Add warmth and control the peaks.
        bass = np.tanh(bass * 1.5)

        # Preserve a little of the original material texture.
        original = librosa.util.fix_length(audio, size=len(bass))
        transformed_audio = bass + (0.15 * original)

    elif instrument == "melody":
        # Detect pitches in the uploaded recording
        pitches, voiced_flags, voiced_probs = librosa.pyin(
            audio,
            fmin=librosa.note_to_hz("C2"),
            fmax=librosa.note_to_hz("C6"),
            sr=sample_rate
        )

        # Keep only pitches that Librosa considers reliable
        stable_pitches = pitches[
            voiced_flags & (voiced_probs > 0.7)
        ]

        # Use the median detected pitch as the root note
        if len(stable_pitches) > 0:
            base_frequency = float(np.median(stable_pitches))
        else:
            # Fallback if the recording has no identifiable pitch
            base_frequency = librosa.note_to_hz("A3")

        bpm = np.clip(float(bpm), 60, 160)
        note_length = int(sample_rate * (60 / bpm) / 2)

        # Build a melody using intervals from the detected root note
        notes = [0, 3, 5, 7, 10, 7, 5, 3]

        melody_parts = []

        number_of_notes = max(
            8, int(np.ceil(len(audio) / note_length))
        )

        for i in range(number_of_notes):
            semitones = notes[i % len(notes)]

            frequency = base_frequency * (
                2 ** (semitones / 12)
            )

            t = np.arange(note_length) / sample_rate

            note = (
                0.65 * np.sin(2 * np.pi * frequency * t)
                + 0.23 * np.sin(2 * np.pi * frequency * 2 * t)
                + 0.12 * np.sin(2 * np.pi * frequency * 3 * t)
            )

            # Smooth the beginning and end of each note
            envelope = np.ones(note_length)
            attack_length = int(sample_rate * 0.02)
            release_length = int(sample_rate * 0.08)

            envelope[:attack_length] = np.linspace(
                0, 1, attack_length
            )
            envelope[-release_length:] = np.linspace(
                1, 0, release_length
            )

            note *= envelope

            # Add a quiet layer of the original recording
            start = (i * note_length) % len(audio)
            texture = audio[start:start + note_length]
            texture = librosa.util.fix_length(
                texture, size=note_length
            )

            note += 0.08 * texture
            melody_parts.append(note)

        transformed_audio = np.concatenate(melody_parts)

    elif instrument == "atmosphere":
        #extract tonal elements
        atmosphere = librosa.effects.harmonic(audio, margin=3.0)

        #stretch sound
        atmosphere = librosa.effects.time_stretch(
            atmosphere, rate=0.85
        )

        #preserve original texture
        original = librosa.util.fix_length(
            audio, size=len(atmosphere)
        )

        transformed_audio = (0.75 * atmosphere) + (0.25 * original)

    else:
        transformed_audio = audio

    return transformed_audio


def apply_genre(audio, sample_rate, genre):
    """Apply genre-specific sound processing."""

    if genre == "ambient":
        # add space and slower atmospheric vibe
        audio = librosa.effects.time_stretch(audio, rate=0.9)

        delay_samples = int(sample_rate * 0.3)
        delayed = np.zeros_like(audio)
        delayed[delay_samples:] = audio[:-delay_samples]

        audio = audio + (0.35 * delayed)

    elif genre == "lofi":
        # reduce high frequencies and create warmer texture.
        audio = librosa.effects.preemphasis(audio, coef=0.5)

        levels = 64
        audio = np.round(audio * levels) / levels

    elif genre == "electronic":
        # add saturdation and a short rhythmic echo.
        audio = np.tanh(audio * 2)

        delay_samples = int(sample_rate * 0.15)
        delayed = np.zeros_like(audio)
        delayed[delay_samples:] = audio[:-delay_samples]

        audio = audio + (0.3 * delayed)

    elif genre == "experimental":
        # blend original sound with reversed version
        audio = (0.7 * audio) + (0.3 * audio[::-1])

    peak = np.max(np.abs(audio))

    if peak > 0:
        audio = audio / peak * 0.95

    return audio


def save_transformed_audio(database, sound_id, audio, sample_rate):
    """Save transformed audio to MongoDB using GridFS."""

    fs = gridfs.GridFS(database)

    audio_buffer = io.BytesIO()

    sf.write(audio_buffer, audio, sample_rate, format="WAV")

    audio_buffer.seek(0)

    file_id = fs.put(
        audio_buffer, filename=f"{sound_id}_transformed.wav", content_type="audio/wav"
    )

    database.sounds.update_one(
        {"_id": sound_id}, {"$set": {"transformed_audio_file_id": file_id}}
    )

    return file_id


def get_audio_analysis(database, sound_id):
    """Retrieve audio analysis from MongoDB."""
    sound = database.sounds.find_one({"_id": sound_id}, {"analysis": 1})

    if sound:
        return sound.get("analysis")

    return None


def process_sound(database, fs, sound):
    """Analyze and transform one uploaded sound."""
    audio_file_id = sound.get("audio_file_id")

    if not audio_file_id:
        print("No audio file associated with this sound.")
        return

    audio_file = fs.get(audio_file_id)
    audio_data = audio_file.read()

    with tempfile.NamedTemporaryFile(suffix=".m4a") as temp_audio:
        temp_audio.write(audio_data)
        temp_audio.flush()

        audio, sample_rate = librosa.load(temp_audio.name, sr=None, mono=True)

    features = analyze_audio(audio, sample_rate)

    transient_times = detect_transients(audio, sample_rate)

    features["transient_count"] = len(transient_times)
    features["transient_times"] = transient_times
    instrument = sound.get("instrument", "atmosphere")
    transformed_audio = transform_audio(
        audio,
        sample_rate,
        instrument,
        transient_times,
        bpm=features["tempo"],
    )

    genre = sound.get("genre", "ambient")
    transformed_audio = apply_genre(transformed_audio, sample_rate, genre)

    transformed_file_id = save_transformed_audio(
        database, sound["_id"], transformed_audio, sample_rate
    )

    database.sounds.update_one({"_id": sound["_id"]}, {"$set": {"analysis": features}})

    print("Transformed audio saved:", transformed_file_id)
    print("Audio analysis saved to MongoDB.")

def process_composition(database, fs, composition):
    """Combine transformed sounds into one composition."""

    audio_tracks = []

    for sound_id in composition["sound_ids"]:
        sound = database.sounds.find_one({
            "_id": sound_id,
            "user_id": composition["user_id"]
        })

        if not sound or not sound.get("transformed_audio_file_id"):
            raise ValueError("A selected sound has not been transformed.")

        audio_file = fs.get(sound["transformed_audio_file_id"])

        audio, sample_rate = librosa.load(
            io.BytesIO(audio_file.read()),
            sr=22050,
            mono=True
        )

        audio_tracks.append(audio)

    # Make all tracks the same length
    max_length = max(len(track) for track in audio_tracks)
    composition_audio = np.zeros(max_length)

    # Mix the tracks together
    for track in audio_tracks:
        composition_audio[:len(track)] += track / len(audio_tracks)

    # Prevent clipping
    peak = np.max(np.abs(composition_audio))
    if peak > 0:
        composition_audio = composition_audio / peak * 0.95

    # Save the composition as a WAV file
    audio_buffer = io.BytesIO()
    sf.write(audio_buffer, composition_audio, 22050, format="WAV")
    audio_buffer.seek(0)

    file_id = fs.put(
        audio_buffer,
        filename=f"{composition['_id']}_composition.wav",
        content_type="audio/wav"
    )

    database.compositions.update_one(
        {"_id": composition["_id"]},
        {"$set": {
            "composition_audio_file_id": file_id,
            "processing_status": "completed"
        }}
    )


def main():
    """Continuously check MongoDB for sounds waiting to be processed."""
    client, database = connect_to_database()
    fs = gridfs.GridFS(database)

    try:
        while True:
            sounds = database.sounds.find({
                "audio_file_id": {"$exists": True},
                "processing_status": "pending"
            })

            for sound in sounds:
                print(f"Found pending sound: {sound['name']}")

                database.sounds.update_one(
                    {"_id": sound["_id"]},
                    {"$set": {"processing_status": "processing"}}
                )

                try:
                    process_sound(database, fs, sound)

                    database.sounds.update_one(
                        {"_id": sound["_id"]},
                        {"$set": {"processing_status": "completed"}}
                    )
                except Exception as error:
                    print(f"Error processing {sound['name']}: {error}")

                    database.sounds.update_one(
                        {"_id": sound["_id"]},
                        {"$set": {"processing_status": "failed"}}
                    )

            compositions = database.compositions.find({
                "processing_status": "pending"
            })

            for composition in compositions:
                print(f"Processing composition: {composition['name']}")

                database.compositions.update_one(
                    {"_id": composition["_id"]},
                    {"$set": {"processing_status": "processing"}}
                )

                try:
                    process_composition(database, fs, composition)

                except Exception as error:
                    print(f"Error processing composition: {error}")

                    database.compositions.update_one(
                        {"_id": composition["_id"]},
                        {"$set": {"processing_status": "failed"}}
                    )
            time.sleep(5)

    except KeyboardInterrupt:
        print("ML client shutting down.")

    finally:
        client.close()

if __name__ == "__main__":
    main()
