# Docker Taskboard

A small 3-tier task tracker that I am using to learn the full DevOps path step by step: **Docker, Docker Compose, Kubernetes, Jenkins CI/CD and monitoring (Prometheus, Loki, Grafana)**.

Current status: the Docker and Compose part is complete. Kubernetes, Jenkins and monitoring are in progress (see [Roadmap](#roadmap)).

## Architecture

```
Browser --> frontend (nginx :8080) --> backend (Flask + gunicorn :5000) --> db (PostgreSQL)
                                                                       --> redis (visit counter)
```

| Service | Image | Purpose |
|---------|-------|---------|
| frontend | custom (nginx alpine) | Serves the static page and proxies `/api/` to the backend |
| backend | custom (python slim, multi-stage) | REST API for tasks, talks to Postgres and Redis |
| db | `postgres:16-alpine` | Stores tasks permanently (named volume) |
| redis | `redis:7-alpine` | Visit counter |

Only the frontend port is published to the host. Backend, database and Redis are reachable only inside the Compose network.

## Project structure

```
.
├── backend/
│   ├── app.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── frontend/
│   ├── index.html
│   ├── nginx.conf
│   ├── Dockerfile
│   └── .dockerignore
├── compose.yml
├── .env.example
├── .gitignore
└── README.md
```

Planned folders (not created yet): `k8s/`, `jenkins/`, `monitoring/`.

## Run with Docker Compose

```bash
cp .env.example .env        # set your own password
docker compose up -d --build
docker compose ps           # wait until services are healthy
```

Open http://localhost:8080, add a few tasks and check the visit counter.

Useful commands:

```bash
docker compose logs -f backend                 # live logs of one service
docker compose exec db psql -U app -d tasks    # open the database
docker compose down                            # remove containers (data stays)
docker compose down -v                         # also delete the volume (data is lost)
```

## What I implemented

### Dockerfile
- [x] Backend: dependency layer caching (`requirements.txt` copied before the code)
- [x] Backend: multi-stage build, dependencies installed in a builder stage (virtualenv), only `/opt/venv` copied to the final stage
- [x] Slim base image with a pinned version (`python:3.12-slim`)
- [x] Non-root user in the backend image
- [x] Frontend: nginx config and static page copied into the image
- [x] `.dockerignore` for both services, so `.env` never enters an image

### Docker Compose
- [x] 4 services: two built from my own Dockerfiles (`build:`), two pulled as ready images (`image:`)
- [x] Named volume `pgdata`, database data survives `docker compose down`
- [x] Secrets in `.env` (git-ignored) via `env_file`, service hosts set via `environment`
- [x] Health checks for db (`pg_isready`), redis (`redis-cli ping`) and backend (Python `urllib`)
- [x] `depends_on` with `condition: service_healthy`
- [x] Custom bridge network, service names used as DNS names
- [x] `restart: unless-stopped`
- [x] Only the frontend publishes a port

## Image size

| Image | Size | Notes |
|-------|------|-------|
| backend (naive, `python:3.12`) | ___ MB | full base image, single stage |
| backend (final) | ___ MB | slim + multi-stage + non-root |

Measured with `docker images`.

## Things I learned (and bugs I hit)

- `depends_on` alone only controls start order. A health check with `condition: service_healthy` makes a service wait until its dependency is really ready.
- A health check runs inside the container, so the tool it uses must exist in the image. My backend went `unhealthy` because `curl` is missing in `python:3.12-slim`. I fixed it by using Python itself. The frontend never started because it was waiting for the unhealthy backend.
- `EXPOSE` in a Dockerfile is documentation only. A port reaches the host only when Compose `ports:` (or `docker run -p`) publishes it.
- Stopping a container keeps its data, removing it does not. A named volume survives removal.
- `docker exec` needs a running container name, while `docker compose exec` takes the service name.
- A named volume must be declared twice: used inside the service and declared in the top-level `volumes:` section.
- The `environment` key wins over `env_file` when both define the same variable.

## Roadmap

### 1. Docker polish
- [ ] Scan images with Trivy and compare naive vs final
- [ ] Lint Dockerfiles with hadolint
- [ ] Switch frontend to `nginx-unprivileged` (non-root)
- [ ] Compose hardening: `read_only`, `cap_drop: [ALL]`, `no-new-privileges`, resource limits
- [ ] Separate `frontend` and `data` networks, `internal: true` for the data network

### 2. Kubernetes (kind cluster)
- [ ] Push images to a registry (Docker Hub or GHCR)
- [ ] Deployment + Service for backend and frontend
- [ ] StatefulSet + PVC for PostgreSQL
- [ ] Deployment + Service for Redis
- [ ] ConfigMap for hosts, Secret for the password
- [ ] Liveness and readiness probes (from the Compose health checks)
- [ ] Ingress to expose the frontend
- [ ] Resource requests and limits
- [ ] Break and fix: CrashLoopBackOff, ImagePullBackOff, Pending pod

### 3. Jenkins CI/CD
- [ ] Jenkins running in Docker
- [ ] `Jenkinsfile`: checkout, build image, Trivy scan, push to registry, deploy to Kubernetes
- [ ] Registry and cluster credentials stored in the Jenkins credentials store
- [ ] Fail the pipeline on CRITICAL vulnerabilities
- [ ] Image tags from the git commit SHA (no `latest`)

### 4. Monitoring and logging
- [ ] Prometheus for metrics (via `kube-prometheus-stack` Helm chart)
- [ ] Loki for logs, with a log collector agent (Grafana Alloy; Promtail is deprecated, check the Grafana docs)
- [ ] Grafana dashboards for logs and metrics
- [ ] Backend: structured JSON logs
- [ ] Backend: `/metrics` endpoint for Prometheus
- [ ] One alert (for example, a rise in backend 5xx errors)

## Tech stack

Docker, Docker Compose, Python (Flask, gunicorn), PostgreSQL, Redis, nginx.
Planned: Kubernetes (kind), Helm, Jenkins, Trivy, Prometheus, Loki, Grafana.
