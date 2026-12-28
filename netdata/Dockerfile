FROM ghcr.io/netdata/netdata:v2.13.1@sha256:e3808ea80418044d58dfa579700b409bb70824043f0db90f2ae9463c352c281b

# hadolint ignore=DL3008
RUN apt-get update \
    && apt-get install -y --no-install-recommends nvme-cli smartmontools \
    && rm -rf /var/lib/apt/lists/*

# Netdata reads the host through the /host prefix. With host networking and host
# PIDs the container's own /proc and /sys already describe the host.
RUN rm -rf /var/lib/netdata /var/cache/netdata \
    && ln -s /data/lib /var/lib/netdata \
    && ln -s /data/cache /var/cache/netdata \
    && mkdir -p /host/etc \
    && ln -s /proc /host/proc \
    && ln -s /sys /host/sys

COPY rootfs /

ENTRYPOINT ["/usr/local/bin/start-netdata"]

LABEL \
    org.opencontainers.image.title="Home Assistant App: Netdata" \
    org.opencontainers.image.description="Real-time monitoring of your Home Assistant host, containers and processes" \
    org.opencontainers.image.source="https://github.com/elliot/home-assistant-netdata" \
    org.opencontainers.image.licenses="Apache-2.0 AND GPL-3.0-or-later"
