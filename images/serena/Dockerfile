FROM docker.io/library/python:3.13-slim-bookworm@sha256:2250ab58be81eeb3fc8bf1aed26c0cf3f3067a82646d2d769e032613e7432d7f AS python-base

FROM python-base AS python
COPY requirements.lock build-requirements.lock /tmp/
RUN python -m venv /opt/serena && \
    /opt/serena/bin/pip install --no-cache-dir --require-hashes -r /tmp/build-requirements.lock && \
    /opt/serena/bin/pip install --no-cache-dir --require-hashes --no-build-isolation -r /tmp/requirements.lock && \
    rm /tmp/requirements.lock /tmp/build-requirements.lock
# The command time limit (shell.py says why). A new Serena version stops the build here.
COPY shell.py /tmp/shell.py
RUN target=/opt/serena/lib/python3.13/site-packages/serena/util/shell.py && \
    echo "2969f68c486b39120b34ff136af4bcde8bfbedc792e2e5dd0925f97f4eb31ef8  $target" | sha256sum --check && \
    cp /tmp/shell.py "$target" && rm /tmp/shell.py
ENV PATH=/opt/serena/bin:$PATH PYRIGHT_PYTHON_IGNORE_WARNINGS=1 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 SERENA_USAGE_REPORTING=false
ENV HOME=/serena-home SERENA_HOME=/serena-home
COPY serena_config.yml read.yml build.yml /etc/serena/
COPY --chmod=0755 entrypoint.sh /usr/local/bin/serena-entrypoint
USER 20001:20001
ENTRYPOINT ["/usr/local/bin/serena-entrypoint"]

FROM mcr.microsoft.com/dotnet/sdk:10.0-noble@sha256:cfc63bfc6fbaab90db58e073df75f84b89b19fae78dcd685e4f4ab60a2de1e17 AS dotnet-deps
# Copy the official CPython installation from Debian bookworm (older glibc).
COPY --from=python-base /usr/local/ /usr/local/
# Reuse native SDK libraries where available. Copy only missing CPython
# dependencies from the same pinned Python base, avoiding a glibc override.
RUN --mount=type=bind,from=python-base,source=/usr/lib/x86_64-linux-gnu,target=/python-deps \
    set -eu; ldconfig; for lib in $(ldd /usr/local/bin/python3.13 /usr/local/lib/python3.13/lib-dynload/*.so | awk '/not found/ && $1 !~ /^lib(tcl|tk)/ {print $1}' | sort -u); do \
        cp -L "/python-deps/$lib" /usr/local/lib/; \
    done && ldconfig && python -c 'import ssl, sqlite3, ctypes, bz2, lzma' 
COPY --from=python /opt/serena /opt/serena
ENV PATH=/opt/serena/bin:$PATH PYRIGHT_PYTHON_IGNORE_WARNINGS=1 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 SERENA_USAGE_REPORTING=false
ENV DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1 DOTNET_NOLOGO=1 NUGET_PACKAGES=/opt/nuget
ENV SERENA_HOME=/opt/serena-dependencies
COPY --from=sample / /opt/sample/
RUN mkdir -p /opt/nuget && dotnet restore /opt/sample/Sample.slnx --locked-mode && chmod -R a+rX /opt/nuget

FROM scratch AS nuget-locks
COPY --from=dotnet-deps /opt/sample/Sample.Core/packages.lock.json /Sample.Core/packages.lock.json
COPY --from=dotnet-deps /opt/sample/Sample.App/packages.lock.json /Sample.App/packages.lock.json
COPY --from=dotnet-deps /opt/sample/Sample.Tests/packages.lock.json /Sample.Tests/packages.lock.json

FROM dotnet-deps AS dotnet
RUN dotnet restore /opt/sample/Sample.slnx --locked-mode && rm -rf /opt/sample && \
    mkdir -p /opt/serena-dependencies && serena download-ls-dependencies csharp && chmod -R a+rX /opt/serena-dependencies && \
    chown -R 20001:20001 /opt/nuget
COPY serena_config.yml read.yml build.yml /etc/serena/
COPY --chmod=0755 entrypoint.sh /usr/local/bin/serena-entrypoint
ENV HOME=/serena-home SERENA_HOME=/serena-home DOTNET_CLI_HOME=/serena-home
USER 20001:20001
ENTRYPOINT ["/usr/local/bin/serena-entrypoint"]
