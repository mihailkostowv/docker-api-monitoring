# docker-api-monitoring

A small notes API (FastAPI + SQLite) that runs in Docker, with Prometheus and Grafana for monitoring. I made it to learn Docker Compose and monitoring.

## Run

You need Docker Desktop.

```
docker compose up -d --build
```

- API: http://localhost:8000/docs
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (admin / change-me), dashboard "Notes API"

To make some traffic:

```
for i in $(seq 1 50); do curl -s -X POST localhost:8000/notes -H "Content-Type: application/json" -d "{\"text\":\"note $i\"}"; done
```

If you stop the API (`docker compose stop api`), the ApiDown alert shows up in Prometheus after about a minute.

## How it works

- The API exposes `/metrics`, and Prometheus collects them every 15 seconds
- Grafana reads from Prometheus and shows requests per second, latency and if the API is up
- There are 2 alerts in `prometheus/alerts.yml`: API down and too many errors
- Notes are saved in a Docker volume so they don't get lost when the container restarts
- The container runs as a normal user, not root

## Tests

```
pip install -r requirements-dev.txt
pytest
```

GitHub Actions runs ruff and pytest, then builds the Docker image and checks that the container works.
