# Linux amd64. Keep each release and its published SHA-256 together.
FROM scratch AS downloads
ADD --checksum=sha256:f1ba7ef3a640126cfdffd328e2ddbc3d634aa251189889f10b2242a481d413ca \
    https://github.com/pingdotgg/t3code/releases/download/v0.1.16/t3-0.1.16-linux-x64.tar.gz /t3.tar.gz
ADD --checksum=sha256:adddda54e486a41e38b700771d4bb0da1a1d51cc77a2b57dbd0ebfb08f06abf3 \
    https://github.com/openai/codex/releases/download/rust-v0.177.1/codex-package-x86_64-unknown-linux-musl.tar.gz /codex.tar.gz
ADD --checksum=sha256:09e70fd99387e52be0194131aafbac111d3404970ccc0a936f77654bba5f691e \
    https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_linux_amd64.tar.gz /gh.tar.gz
ADD --checksum=sha256:2eda46e7945b2cd046012e51077884f9f70d769ffc11caba5b29b408c2e2a1c0 \
    https://github.com/Fission-AI/OpenSpec/releases/download/v2.4.1/openspec-linux-x64.tar.gz /openspec.tar.gz
ADD --checksum=sha256:82ed42072d958476ee5da1619366bcc6bff06cc567eb1403e83be3b03a21dd03 \
    https://github.com/go-task/task/releases/download/v3.55.0/task_linux_amd64.tar.gz /task.tar.gz
ADD --checksum=sha256:a443b12107331f67836a64cb6efe1dd92d2765e15568eb4567dccb409a8cd2a0 \
    https://deb.debian.org/debian/pool/main/t/tini/tini_0.19.0-3+b8_amd64.deb /tini.deb

FROM node:24.24.0-trixie-slim@sha256:dba4ec110a0d6a2f5c030319586a231e634325e344b80577e25f9cbf303aa6f7 AS node
FROM ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f AS uv

# The full Python image includes Git, OpenSSH and the native build toolchain.
FROM python:3.14.11-trixie@sha256:40c1ebb9cd00eeb3d5d741f460f7dadeda104d878ea6ee80d3168273e37096f5
LABEL org.opencontainers.image.source="https://github.com/edgard/home-ops"
COPY --from=node /usr/local/ /usr/local/
COPY --from=uv /uv /uvx /usr/local/bin/

RUN --mount=from=downloads,target=/downloads set -eu; \
    test "$(dpkg --print-architecture)" = amd64; \
    dpkg -i /downloads/tini.deb; \
    mkdir -p /opt/t3 /opt/codex /opt/openspec; \
    tar -xzf /downloads/t3.tar.gz -C /opt/t3 --strip-components=1 --no-same-owner; \
    tar -xzf /downloads/codex.tar.gz -C /opt/codex --no-same-owner; \
    tar -xzf /downloads/openspec.tar.gz -C /opt/openspec --no-same-owner; \
    tar -xzf /downloads/gh.tar.gz -C /usr/local --strip-components=1 --no-same-owner; \
    tar -xzf /downloads/task.tar.gz -C /usr/local/bin --no-same-owner task; \
    ln -s /opt/t3/t3 /usr/local/bin/t3; \
    ln -s /opt/openspec/openspec /usr/local/bin/openspec; \
    ln -s /opt/codex/bin/codex /usr/local/bin/codex; \
    ln -s /opt/codex/codex-resources/bwrap /usr/local/bin/bwrap; \
    ln -s /opt/codex/codex-path/rg /usr/local/bin/rg; \
    git config --system credential.https://github.com.helper '!gh auth git-credential'; \
    groupadd --gid 1000 node; \
    useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash node

COPY requirements.toml /etc/codex/requirements.toml
ENV HOME=/home/node \
    T3CODE_HOME=/home/node/.t3 \
    CODEX_HOME=/home/node/.codex \
    XDG_CACHE_HOME=/home/node/.cache \
    npm_config_cache=/home/node/.cache/npm
USER 1000:1000
WORKDIR /home/node
EXPOSE 3773

# T3 reports interruption (130) on a clean SIGTERM. Its foreground server
# prints a token and QR code to stdout. Only capture stderr and pair via CLI.
ENTRYPOINT ["/usr/bin/tini", "-e", "130", "--"]
CMD ["sh", "-ec", "umask 077; mkdir -p \"$T3CODE_HOME\" \"$CODEX_HOME\" \"$HOME/projects\"; exec t3 serve --mode web --lan --port 3773 >/dev/null"]
