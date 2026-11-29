"""TACTILE machine learning client for retrieving and analyzing audio."""

import os
import io
import tempfile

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


def transform_audio(audio, sample_rate, instrument="atmosphere"):
    """Transform everyday sounds into musical instrument sounds."""

    if instrument == "percussion":
        # emphasize sharp attacks and rhythmic details.
        transformed_audio = librosa.effects.percussive(audio, margin=3.0)

    elif instrument == "bass":
        # lower the sound by one octave.
        transformed_audio = librosa.effects.pitch_shift(
            audio, sr=sample_rate, n_steps=-12
        )

    elif instrument == "melody":
        # raise the sound to create a pitched melodic texture.
        transformed_audio = librosa.effects.pitch_shift(
            audio, sr=sample_rate, n_steps=5
        )

    else:
        # create slower atmospheric texture
        transformed_audio = librosa.effects.time_stretch(audio, rate=0.85)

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
    instrument = sound.get("instrument", "atmosphere")
    transformed_audio = transform_audio(audio, sample_rate, instrument)

    genre = sound.get("genre", "ambient")
    transformed_audio = apply_genre(transformed_audio, sample_rate, genre)

    transformed_file_id = save_transformed_audio(
        database, sound["_id"], transformed_audio, sample_rate
    )

    database.sounds.update_one({"_id": sound["_id"]}, {"$set": {"analysis": features}})

    print("Transformed audio saved:", transformed_file_id)
    print("Audio analysis saved to MongoDB.")


def main():
    """Retrieve uploaded audio files from MongoDB."""
    client, database = connect_to_database()
    sound = database.sounds.find_one({"name": "paper-crinkle-test"})

    if sound:
        analysis = get_audio_analysis(database, sound["_id"])
        print("Retrieved analysis:", analysis)

    fs = gridfs.GridFS(database)
    sounds = database.sounds.find()

    for sound in sounds:
        print(f"Found sound: {sound['name']}")
        process_sound(database, fs, sound)

    print(f"Connected to MongoDB database: {database.name}")
    client.close()


if __name__ == "__main__":
    main()
