FROM docker.io/coredns/coredns:1.14.0@sha256:1e330af1de9cc3daa1386f0495e226a0c41e0dcaa837de846cf0986fef69df75 AS upstream
FROM docker.io/library/python:3.13-slim-bookworm@sha256:2250ab58be81eeb3fc8bf1aed26c0cf3f3067a82646d2d769e032613e7432d7f AS strip-capability
COPY --from=upstream /coredns /tmp/upstream-coredns
# A fresh inode drops the upstream executable's file capabilities. Docker's
# network namespace permits unprivileged port 53, so no capability is needed.
RUN cp /tmp/upstream-coredns /coredns && chmod 0755 /coredns
FROM scratch
COPY --from=strip-capability /coredns /coredns
COPY Corefile /Corefile
USER 65532:65532
ENTRYPOINT ["/coredns", "-conf", "/Corefile"]
