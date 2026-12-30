# Läuft mit "podman build" und "docker build". Voller Name, weil Podman bei Kurznamen nachfragt.
FROM docker.io/library/python:3.13-slim
RUN useradd --uid 1000 ni-recht && mkdir /daten && chown ni-recht /daten
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py ablage.py lesehtml.py aktualisieren.py ./
USER ni-recht
EXPOSE 8000
CMD ["python", "server.py"]
