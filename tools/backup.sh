#!/usr/bin/env bash
# Saves the database and every uploaded or generated file to backups/<date>/. Run from anywhere with the stack up.
# The curriculum stores (Neo4j, ChromaDB) are not saved: they are rebuilt from data/ by the ingestion job.
set -euo pipefail
cd "$(dirname "$0")/.."
dir="backups/$(date +%F)"
mkdir -p "$dir"

docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB"' > "$dir/postgres.sql"

# service:folder inside it:name of the archive
for item in backend:/data/materials:material-files engine:/storage:lecture-audio engine:/app/lectures:lecture-records; do
  IFS=: read -r service folder name <<<"$item"
  docker compose exec -T "$service" tar -C "$folder" -czf - . > "$dir/$name.tgz"
done

echo "Saved to $dir"
