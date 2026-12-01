# Immagine runtime per i prebuilt Linux CUDA di PrismML-Eng/llama.cpp
# Base CUDA 12.8: compatibile con il driver del server (CUDA 13.0).
FROM nvidia/cuda:12.8.1-runtime-ubuntu24.04

ARG RELEASE_TAG
# Archivio: llama-<tag>-bin-<VARIANT>.tar.gz
# Alternative: linux-cuda-12.4-x64 / linux-cuda-13.3-x64
ARG VARIANT=linux-cuda-12.8-x64

LABEL org.opencontainers.image.title="llama.cpp (PrismML prebuilt)" \
      org.opencontainers.image.version="${RELEASE_TAG}" \
      org.opencontainers.image.description="Prebuilt da https://github.com/PrismML-Eng/llama.cpp"

RUN apt-get update \
 && apt-get install -y --no-install-recommends curl ca-certificates libgomp1 \
 && rm -rf /var/lib/apt/lists/*

RUN set -eux; \
    test -n "${RELEASE_TAG}"; \
    mkdir -p /opt/llama; \
    curl -fL --retry 3 -o /tmp/app.tar.gz \
      "https://github.com/PrismML-Eng/llama.cpp/releases/download/${RELEASE_TAG}/llama-${RELEASE_TAG}-bin-${VARIANT}.tar.gz"; \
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
    echo "${RELEASE_TAG}" > /opt/llama/RELEASE_TAG

ENV LLAMA_ARG_HOST=0.0.0.0 \
    LLAMA_ARG_PORT=8080

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=120s \
  CMD curl -fs http://localhost:8080/health || exit 1

ENTRYPOINT ["llama-server"]
