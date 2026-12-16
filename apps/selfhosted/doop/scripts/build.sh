#!/bin/sh
set -eu

# Match the upstream Dockerfile's separate build and production installs.
# Only /app survives this init container. Build dependencies stay in /tmp.
export HOME=/tmp
work=$(mktemp -d)
cd "$work"
tar -xzf /app/source.tgz --strip-components=1
bun /etc/doop/privacy.mjs
bun install --frozen-lockfile
bun --bun run build
cp -R dist server shared package.json bun.lock /app/
cd /app
bun install --production --frozen-lockfile
mkdir -p data
