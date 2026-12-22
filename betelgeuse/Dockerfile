# Immagine per Betelgeuse (https://github.com/Betelgeuse-AI/Betelgeuse)
# Richiede: Linux x86-64, GPU NVIDIA SM86 (RTX 3060 ok), driver 580+.
# Usa l'installer ufficiale con backend scelto a mano: il runner di build
# non ha GPU, quindi il rilevamento automatico non può funzionare.
FROM nvidia/cuda:13.0.1-runtime-ubuntu24.04

ARG BEL_VERSION
ENV DEBIAN_FRONTEND=noninteractive

LABEL org.opencontainers.image.title="Betelgeuse" \
      org.opencontainers.image.version="${BEL_VERSION}" \
      org.opencontainers.image.description="Betelgeuse inference engine, installata con install.sh ufficiale"

RUN apt-get update \
 && apt-get install -y --no-install-recommends curl ca-certificates tar xz-utils libgomp1 python3 \
 && rm -rf /var/lib/apt/lists/*

RUN set -eux; \
    test -n "${BEL_VERSION}"; \
    curl -fL --retry 3 -o /tmp/install.sh \
      "https://github.com/Betelgeuse-AI/Betelgeuse/releases/download/v${BEL_VERSION}/install.sh"; \
    sh /tmp/install.sh --version "${BEL_VERSION}" --backend cuda13 --install-dir /opt/betelgeuse; \
    rm /tmp/install.sh; \
    test -x /opt/betelgeuse/bin/betelgeuse; \
    echo "${BEL_VERSION}" > /opt/betelgeuse/IMAGE_VERSION

ENV PATH="/opt/betelgeuse/bin:${PATH}"

# Modelli e configurazione stanno nel volume, fuori dall'immagine
ENV HOME=/data
VOLUME /data
EXPOSE 8080

ENTRYPOINT ["betelgeuse"]
CMD ["doctor"]
