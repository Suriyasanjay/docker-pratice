RAISE SMART - DOCKER SETUP

Expected project root:
  core/
  placement/
  static/
  templates/
  tests/
  manage.py
  requirements.txt
  db.sqlite3 (optional, local SQLite database)

1. Copy Dockerfile, .dockerignore and compose.yaml into the same folder as manage.py.
2. Copy .github/workflows/docker-publish.yml into:
   .github/workflows/docker-publish.yml

LOCAL BUILD AND RUN
  docker compose build
  docker compose up -d
  docker compose logs -f
  docker compose down

Open:
  http://localhost:8000

Check the container:
  docker ps
  docker exec -it raise-smart sh

IMPORTANT SQLITE NOTE
The compose file mounts ./db.sqlite3 to /app/db.sqlite3. This assumes your
Django DATABASES setting points to BASE_DIR / "db.sqlite3" and that WORKDIR
is /app. Keep a separate backup of db.sqlite3 before running migrations.
If db.sqlite3 does not exist in the project root, stop and check your
DATABASES setting before starting Compose.

GITHUB ACTIONS -> DOCKER HUB
1. Create a Docker Hub access token.
2. In GitHub, open your repository:
   Settings -> Secrets and variables -> Actions -> New repository secret
3. Add:
   DOCKERHUB_USERNAME = your Docker Hub username
   DOCKERHUB_TOKEN = your Docker Hub access token
4. Commit and push the files to the main branch.
5. Open the repository Actions tab and inspect the workflow.

The image will be published as:
  YOUR_DOCKERHUB_USERNAME/raise-smart:latest
  YOUR_DOCKERHUB_USERNAME/raise-smart:sha-COMMIT

IMPORTANT
- This setup starts Django's development server. It is suitable for local
  learning/testing, not production deployment.
- Before production, use a production WSGI/ASGI server, configure
  ALLOWED_HOSTS and SECRET_KEY securely, and plan persistent database
  storage and static-file serving.
- Confirm requirements.txt includes all dependencies used by the project.
