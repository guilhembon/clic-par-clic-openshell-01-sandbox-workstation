# Workshop image: the OpenCode agent and the project's tools
FROM ghcr.io/anomalyco/opencode:1.19.6
RUN apk add --no-cache bash curl git python3 py3-pip \
 && adduser -D -u 1000 -s /bin/bash dev
USER dev
WORKDIR /sandbox
