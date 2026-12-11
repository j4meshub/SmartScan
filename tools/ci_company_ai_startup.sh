#!/usr/bin/env bash
# 仅在一次性 CI runner 内检查默认 CMD 与已经迁移的真实 PostgreSQL。
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true ]]
fixtures="${RUNNER_TEMP:?}/company-ai-test-fixtures.tar"
if [[ $# == 1 && $1 == fixtures ]]; then
    for service in postgres ops; do
        ref=$(jq -er --arg service "$service" '.unchanged_sources[$service]' deploy/releases/company-ai-trial-map.json)
        [[ "$ref" =~ ^ghcr\.io/j4meshub/smartscan-${service}@sha256:[0-9a-f]{64}$ ]]
        docker pull --platform linux/amd64 "$ref"
        docker tag "$ref" "local/company-ai-ci-$service:fixture"
    done
    docker save -o "$fixtures" local/company-ai-ci-postgres:fixture local/company-ai-ci-ops:fixture
    exit 0
fi
[[ $# == 2 && $1 == smoke ]]
image=$2
docker load -i "$fixtures"
docker network create --internal company-ai-ci
password=$(openssl rand -hex 20)
docker run -d --pull never --network company-ai-ci --name company-ai-ci-db \
    -e POSTGRES_DB=smartscan -e POSTGRES_USER=smartscan -e POSTGRES_PASSWORD="$password" \
    --tmpfs /var/lib/postgresql/data:rw,size=256m,uid=70,gid=70 \
    local/company-ai-ci-postgres:fixture
for _ in {1..30}; do
    if docker exec company-ai-ci-db pg_isready -h 127.0.0.1 -U smartscan -d smartscan >/dev/null; then break; fi
    sleep 1
done
export SMARTSCAN_DATABASE_URL="postgresql+psycopg://smartscan:$password@company-ai-ci-db:5432/smartscan"
common=(--pull never --network company-ai-ci --read-only --cap-drop ALL
        --security-opt no-new-privileges --tmpfs /tmp:rw,noexec,nosuid,nodev,size=16m
        --cpus 1 --memory 1g --pids-limit 256
        -e SMARTSCAN_DATABASE_URL -e SMARTSCAN_AUTO_MIGRATE=false -e SMARTSCAN_STORAGE_ROOT=/tmp/smartscan-data)
docker run --rm "${common[@]}" --entrypoint python local/company-ai-ci-ops:fixture \
    -m services.api.app.migrations upgrade
head=$(docker exec company-ai-ci-db psql -U smartscan -d smartscan -Atc 'SELECT version_num FROM alembic_version')
[[ "$head" == 20261022_0024 ]]

export SMARTSCAN_AI_PROVIDERS
SMARTSCAN_AI_PROVIDERS=$(jq -c '[. + {base_url:"https://example.invalid/v1",model:"ci-fixture"}]' deploy/compose/company-ai-provider.json.template)
docker run -d "${common[@]}" --name company-ai-ci-gateway \
    -e SMARTSCAN_ENV=production -e SMARTSCAN_SMS_MODE=disabled -e SMARTSCAN_OCR_ENABLED=true \
    -e SMARTSCAN_SECRET_KEY="$(openssl rand -hex 32)" -e SMARTSCAN_PHONE_PEPPER="$(openssl rand -hex 32)" \
    -e SMARTSCAN_SUPERADMIN_PASSWORD="$(openssl rand -hex 20)" \
    -e SMARTSCAN_PHONE_ENCRYPTION_KEYS="{\"phone-v1\":\"$(openssl rand -base64 32)\"}" \
    -e SMARTSCAN_AI_PROVIDERS -e COMPANY_VISION_API_KEY=synthetic-ci-only \
    -e SMARTSCAN_AI_PROVIDER_ID=company-uat-trial -e SMARTSCAN_AI_GATEWAY_URL=http://ai-gateway:8010 \
    -e SMARTSCAN_AI_INTERNAL_TOKEN="$(openssl rand -hex 32)" \
    -e SMARTSCAN_AI_INTERNAL_MEDIA_URL=http://api:8000/v1/internal/ai-media "$image"

docker exec -i company-ai-ci-gateway python - <<'PY'
import json
import time
import urllib.error
import urllib.request
from services.api.app.migrations import PROJECT_ROOT

assert (PROJECT_ROOT / "alembic.ini").is_file()
assert (PROJECT_ROOT / "migrations" / "versions").is_dir()
for _ in range(30):
    try:
        with urllib.request.urlopen("http://127.0.0.1:8010/health", timeout=2) as response:
            health = json.load(response)
        assert response.status == 200 and health["status"] == "ok"
        assert health["execution_mode"] == "provider"
        assert health["enabled_count"] == health["ready_count"] == 1
        print("default_cmd_health=200 provider_ready=1 database_revision=20261022_0024")
        break
    except (urllib.error.URLError, TimeoutError):
        time.sleep(1)
else:
    raise SystemExit("网关默认进程未就绪")
PY
