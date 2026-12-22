# Immagine per Betelgeuse (https://github.com/Betelgeuse-AI/Betelgeuse)
# Richiede: Linux x86-64, GPU NVIDIA SM86 (RTX 3060 ok), driver 580+.
# Usa l'installer ufficiale, con versione fissata dal workflow.
FROM nvidia/cuda:13.0.1-runtime-ubuntu24.04

ARG BEL_VERSION

LABEL org.opencontainers.image.title="Betelgeuse" \
      org.opencontainers.image.version="${BEL_VERSION}" \
      org.opencontainers.image.description="Betelgeuse inference engine, installata con install.sh ufficiale"

RUN apt-get update \
 && apt-get install -y --no-install-recommends curl ca-certificates tar xz-utils libgomp1 python3 \
 && rm -rf /var/lib/apt/lists/*

# L'installer scrive in $HOME/.local/opt/betelgeuse: in build usiamo HOME=/opt/bel
ENV HOME=/opt/bel
RUN set -eux; \
    test -n "${BEL_VERSION}"; \
    mkdir -p /opt/bel; \
    curl -fL --retry 3 -o /tmp/install.sh \
      "https://github.com/Betelgeuse-AI/Betelgeuse/releases/download/v${BEL_VERSION}/install.sh"; \
    sh /tmp/install.sh --version "${BEL_VERSION}"; \
    rm /tmp/install.sh; \
    test -x /opt/bel/.local/opt/betelgeuse/bin/betelgeuse; \
    echo "${BEL_VERSION}" > /opt/bel/BEL_VERSION

ENV PATH="/opt/bel/.local/opt/betelgeuse/bin:${PATH}"

# A runtime HOME punta al volume: modelli e configurazione restano fuori dall'immagine
ENV HOME=/data
VOLUME /data
EXPOSE 8080

ENTRYPOINT ["betelgeuse"]
CMD ["doctor"]
