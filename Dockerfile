# Immagine runtime per i prebuilt Linux CUDA di unslothai/llama.cpp
# Base CUDA 12.8: il driver del server (CUDA 13.0) la supporta, mentre le
# immagini cuda13 recenti richiedono un driver più nuovo (cuda>=13.x).
FROM nvidia/cuda:12.8.1-runtime-ubuntu24.04

ARG RELEASE_TAG
# Variante dell'archivio: <os>-<arch>-<backend>-<variante>
# Alternative: linux-x64-cuda12-newer / -older / -legacy (vedi BUILD_INFO.txt)
ARG VARIANT=linux-x64-cuda12-portable

LABEL org.opencontainers.image.title="llama.cpp (Unsloth prebuilt)" \
      org.opencontainers.image.version="${RELEASE_TAG}" \
      org.opencontainers.image.description="Prebuilt da https://github.com/unslothai/llama.cpp"

RUN apt-get update \
 && apt-get install -y --no-install-recommends curl ca-certificates libgomp1 \
 && rm -rf /var/lib/apt/lists/*

RUN set -eux; \
    test -n "${RELEASE_TAG}"; \
    mkdir -p /opt/llama; \
    curl -fL --retry 3 -o /tmp/app.tar.gz \
      "https://github.com/unslothai/llama.cpp/releases/download/${RELEASE_TAG}/app-${RELEASE_TAG}-${VARIANT}.tar.gz"; \
    tar -xzf /tmp/app.tar.gz -C /opt/llama; \
    rm /tmp/app.tar.gz; \
    # collega tutti gli eseguibili llama-* nel PATH
    find /opt/llama -type f -name 'llama-*' -perm -u+x -exec ln -sf {} /usr/local/bin/ \; ; \
    test -x /usr/local/bin/llama-server; \
    # registra le cartelle con le librerie .so del pacchetto
    find /opt/llama -name '*.so*' -printf '%h\n' | sort -u > /etc/ld.so.conf.d/llama.conf; \
    ldconfig; \
    # fallisce se manca qualche libreria (libcuda arriva dal driver a runtime)
    if ldd /usr/local/bin/llama-server | grep 'not found' | grep -v 'libcuda.so'; then exit 1; fi; \
    find /opt/llama -name BUILD_INFO.txt -exec cat {} \; || true; \
    echo "${RELEASE_TAG}" > /opt/llama/RELEASE_TAG

ENV LLAMA_ARG_HOST=0.0.0.0 \
    LLAMA_ARG_PORT=8080

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=120s \
  CMD curl -fs http://localhost:8080/health || exit 1

ENTRYPOINT ["llama-server"]
