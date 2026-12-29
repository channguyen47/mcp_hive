# The development server's image: Serena and the .NET 10 SDK (images/serena), with Python, Node.js,
# Flutter, a headless browser and a SQL Server client. Only official sources, each pinned.
FROM docker.io/library/node:24-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202 AS node
FROM mcr.microsoft.com/playwright:v1.66.1-noble@sha256:6e51ecafc37cbc4a35e851b5610767561f89e7f0de7d2e91032b74a24f854199 AS playwright

FROM mcr.microsoft.com/dotnet/sdk:10.0-noble@sha256:cfc63bfc6fbaab90db58e073df75f84b89b19fae78dcd685e4f4ab60a2de1e17 AS downloads
ENV CI=true
ARG FLUTTER=3.50.4 FLUTTER_SHA256=42e2c5ae1fb14b1653570b17d5f7b30d11cc3fb412d03e695ef8150bb8abf468
ARG SQLCMD=1.11.0 SQLCMD_SHA256=2e41111d2e00782d50b9f8887bf603890af1e85e308708703e4ce27dc3c410e7
RUN apt-get update --snapshot 20261220T000000Z && apt-get install --snapshot 20261220T000000Z --yes --no-install-recommends unzip bzip2 xz-utils
RUN curl -fsSL --retry 3 -o /tmp/sqlcmd.tar.bz2 "https://github.com/microsoft/go-sqlcmd/releases/download/v$SQLCMD/sqlcmd-linux-amd64.tar.bz2" && \
    echo "$SQLCMD_SHA256  /tmp/sqlcmd.tar.bz2" | sha256sum --check && \
    mkdir /opt/sqlcmd && tar -xjf /tmp/sqlcmd.tar.bz2 -C /opt/sqlcmd && rm /tmp/sqlcmd.tar.bz2
RUN curl -fsSL --retry 3 -o /tmp/flutter.tar.xz "https://storage.googleapis.com/flutter_infra_release/releases/stable/linux/flutter_linux_$FLUTTER-stable.tar.xz" && \
    echo "$FLUTTER_SHA256  /tmp/flutter.tar.xz" | sha256sum --check && \
    tar -xJf /tmp/flutter.tar.xz -C /opt && rm /tmp/flutter.tar.xz && \
    git config --global --add safe.directory /opt/flutter && \
    /opt/flutter/bin/flutter precache --web --no-android --no-ios --no-linux --no-windows --no-macos --no-fuchsia

FROM ylan-mcp/serena-dotnet:2.1.0
USER root
# What the headless browser needs (Playwright's list for Ubuntu 24.04), and unzip for Flutter.
RUN apt-get update --snapshot 20261220T000000Z && \
    apt-get install --snapshot 20261220T000000Z --yes --no-install-recommends unzip fonts-liberation fonts-noto-core \
        libasound2t64 libatk-bridge2.0-0t64 libatk1.0-0t64 libatspi2.0-0t64 libcairo2 libcups2t64 libdbus-1-3 libdrm2 libgbm1 \
        libglib2.0-0t64 libnspr4 libnss3 libpango-1.0-0 libx11-6 libxcb1 libxcomposite1 libxdamage1 libxext6 libxfixes3 \
        libxkbcommon0 libxrandr2 && rm -rf /var/lib/apt/lists/*
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx
COPY --from=playwright /ms-playwright /tmp/ms-playwright
RUN mkdir /ms-playwright && mv /tmp/ms-playwright/chromium_headless_shell-* /ms-playwright/ && rm -rf /tmp/ms-playwright
COPY --from=downloads /opt/sqlcmd/sqlcmd /usr/local/bin/sqlcmd
COPY --from=downloads --chown=20001:20001 /opt/flutter /opt/flutter
# The project's Python, apart from Serena's own: the agent may install packages into it.
COPY --chown=20001:20001 requirements.lock /opt/project-python/requirements.lock
RUN chown 20001:20001 /opt/project-python
ENV PATH=/opt/agent/bin:/opt/project-python/bin:/opt/flutter/bin:$PATH \
    NUGET_PACKAGES=/cache/nuget PUB_CACHE=/cache/pub npm_config_cache=/cache/npm PIP_CACHE_DIR=/cache/pip \
    npm_config_update_notifier=false npm_config_fund=false npm_config_audit=false PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 \
    CI=true FLUTTER_SUPPRESS_ANALYTICS=true MSBUILDDISABLENODEREUSE=1 UseSharedCompilation=false
# Serena's TypeScript server, and Flutter's own Dart in place of the older one Serena downloads.
RUN SERENA_HOME=/opt/serena-dependencies serena download-ls-dependencies typescript && \
    mkdir -p /opt/serena-dependencies/language_servers/static/DartLanguageServer && \
    ln -s /opt/flutter/bin/cache/dart-sdk /opt/serena-dependencies/language_servers/static/DartLanguageServer/dart-sdk && \
    chown -R 20001:20001 /opt/serena-dependencies && rm -rf /cache /root/.npm
USER 20001:20001
RUN /usr/local/bin/python3 -m venv /opt/project-python && \
    PIP_NO_CACHE_DIR=1 /opt/project-python/bin/pip install --quiet --require-hashes -r /opt/project-python/requirements.lock && \
    export HOME=/tmp/home && flutter --version && node --version && sqlcmd --version && dart --version && rm -rf /tmp/home
USER root
# An init process, to pass on the stop signal and clear up after commands that were killed.
RUN apt-get update --snapshot 20261220T000000Z && \
    apt-get install --snapshot 20261220T000000Z --yes --no-install-recommends tini && rm -rf /var/lib/apt/lists/*
COPY --chmod=0755 bin/ /opt/agent/bin/
COPY --chmod=0755 start /opt/agent/start
COPY --chmod=0644 dev.yml /etc/serena/dev.yml
USER 20001:20001
ENTRYPOINT ["/usr/bin/tini", "--", "/opt/agent/start"]
