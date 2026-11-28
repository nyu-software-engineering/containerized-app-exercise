machine learning client

this cheeky client uses a pre-trained yolo-world model to spot ingredients in a fridge photo. it saves the original photo and its predictions to mongodb.

some somewhat important steps

1. from the machine-learning-client directory, build the image.
    ```docker build -t machine-learning-client .```
2. start the client with connection string for your running mongodb server. if mongodb runs in separate container, add --network with shared network name and use mongodb service name in connection string.
    ```docker run --rm -p 5001:5001 -e MONGO_URI="yourMongoDBConnectionString" machine-learning-client```
3. in a separate terminal window, try a photo fromt from the test suite (note request may be multi-part and has 10mb limit).
    ```curl -F "image=@tests/images/015011cc-fruit_109.jpg" http://localhost:5001/detect```
4. run tests.
    ```docker run --rm machine-learning-client python -m pytest```

the default run uses mocked database. for the mongodb integration tests, set TEST_MONGO_URI in test container to a reachable mongodb server (tests create and remove their own db).

what gets saved

once mongodb saves the scan, /detect returns id and detections. each detection has an ingredient name and confidence score. for example:

{
  "scan_id": "665112233445566778899aab",
  "detections": [{"name": "apple", "confidence": 0.87}]
}

note: an empty list means model found no ingredients. missing or invalid image returns 400, oversized request returns 413, and failed save returns 503.

each upload creates a document in fridge.scans. aforementioned scan_id is string form of _id. another example: 

{
  _id: ObjectId("665112233445566778899aab"),
  image: BinData(0, "..."),
  detections: [{name: "apple", confidence: 0.87}]
}

the image field holds original upload for web app.

groceries.json groups the search labels by category. this can be expanded if desired but required rebuilding!!