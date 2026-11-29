"""TACTILE machine learning client for retrieving and analyzing audio."""

import os

import gridfs
import pymongo


def connect_to_database():
    """Connect to the TACTILE MongoDB database."""
    mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    database_name = os.getenv("MONGO_DBNAME", "tactile")

    client = pymongo.MongoClient(mongo_uri)
    client.admin.command("ping")

    database = client[database_name]

    return client, database


def main():
    """Retrieve uploaded audio files from MongoDB."""
    client, database = connect_to_database()
    fs = gridfs.GridFS(database)
    sounds = database.sounds.find()

    for sound in sounds:
        print(f"Found sound: {sound['name']}")

        audio_file_id = sound.get("audio_file_id")

        if audio_file_id:
            audio_file = fs.get(audio_file_id)
            audio_data = audio_file.read()

            print(f"Retrieved file: {audio_file.filename}")
            print(f"Audio size: {len(audio_data)} bytes")
        else:
            print("No audio file associated with this sound.")

    print(f"Connected to MongoDB database: {database.name}")
    client.close()


if __name__ == "__main__":
    main()
