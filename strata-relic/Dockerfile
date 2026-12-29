# Strata + motore Relic (https://github.com/KyokoTanaami/strata-relic)
# Fase 1: compila il motore Relic seguendo patches/LINUX.md (Strata v0.2.37 + patch).
# Fase 2: parte dall'immagine ufficiale di Strata (API, interfaccia, pack) e
#         aggiunge il binario di Relic in /opt/relic/, senza sovrascrivere nulla.

ARG BASE_IMAGE=ghcr.io/niko1221/strata:latest-cuda13

FROM nvidia/cuda:13.0.1-devel-ubuntu24.04 AS build
ARG RELIC_REF=main
ARG UPSTREAM_COMMIT=7c98495a367b22cd968bb46f0a474058dbaf377b
ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates build-essential python3 python3-pip \
 && pip3 install --break-system-packages cmake ninja \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /src
RUN git clone https://github.com/KyokoTanaami/strata-relic.git relic \
 && git -C relic checkout "${RELIC_REF}" \
 && git clone https://github.com/Niko1221/Strata.git upstream \
 && git -C upstream checkout "${UPSTREAM_COMMIT}" \
 && git -C upstream apply \
      /src/relic/patches/custom-strata-vs-v0.2.37.patch \
      /src/relic/patches/linux-gcc-build-fix.patch

# Opzioni prese da patches/LINUX.md (arch 86 = RTX 3060)
RUN cmake -S upstream/engine -B build -G Ninja \
      -DCMAKE_BUILD_TYPE=Release -DCMAKE_CUDA_ARCHITECTURES=86 \
      -DSTRATA_ENABLE_CUDA=ON -DSTRATA_PORTABLE=ON -DSTRATA_GEOMETRY=q4_lite \
      -DSTRATA_WINDOW_MAX_T=64 -DSTRATA_BUILD_TESTS=OFF -DSTRATA_Q4S=ON \
      -DSTRATA_Q6K_EXPERTS=ON -DSTRATA_NATIVE_EXPERTS=ON \
      -DSTRATA_OWN_CPU_QUANT=ON -DSTRATA_WERROR=OFF \
 && cmake --build build --target strata --parallel 2

RUN set -eux; \
    mkdir -p /out; \
    BIN="$(find build -maxdepth 3 -type f -name strata -perm -u+x | head -1)"; \
    test -n "$BIN"; \
    cp "$BIN" /out/strata-relic; \
    cp -r relic/configs /out/configs; \
    git -C relic rev-parse HEAD > /out/RELIC_COMMIT

FROM ${BASE_IMAGE}
LABEL org.opencontainers.image.title="Strata + Relic engine" \
      org.opencontainers.image.description="Immagine ufficiale di Strata con il motore Relic compilato per Linux"
COPY --from=build /out/ /opt/relic/
COPY relic-config.py /opt/relic/relic-config.py
RUN chmod 0755 /opt/relic/strata-relic /opt/relic/relic-config.py

# Il motore ufficiale porta con se' le librerie CUDA in /opt/strata/components/engine/<pacchetto>/.
# Il controllo le cerca li' (libcuda arriva dal driver a runtime).
RUN set -e; \
    LIBS="$(ls -d /opt/strata/components/engine/*/ | tr '\n' ':')"; \
    missing="$(LD_LIBRARY_PATH="$LIBS" ldd /opt/relic/strata-relic | grep 'not found' | grep -v 'libcuda.so' || true)"; \
    if [ -n "$missing" ]; then echo "Librerie mancanti:"; echo "$missing"; exit 1; fi
