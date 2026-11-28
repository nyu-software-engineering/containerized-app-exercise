ARG PYTHON_VERSION=3.14
FROM python:${PYTHON_VERSION}-slim

WORKDIR /app

# yolo uses opencv
# opencv needs libxcb
RUN apt-get update && apt-get install -y libxcb1

# opencv needs libgl
RUN apt-get install -y libgl1

# opencv needs glib
RUN apt-get install -y libglib2.0-0

# clip needs git
RUN apt-get install -y git

COPY requirements.txt ./
RUN pip3 install -r requirements.txt

COPY model.py ./
COPY groceries.json ./

# download yolo and set labels
RUN python3 -c "from model import prepare_model; prepare_model()"

ADD . .

CMD ["python3", "-m", "flask", "--app", "server:create_app", "run", "--host=0.0.0.0", "--port=5001"]
