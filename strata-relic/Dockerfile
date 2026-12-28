# Builder CUDA "slim": solo ciò che serve a compilare l'engine di Strata.
#
# Perché esiste: il workflow precedente usava nvidia/cuda:13.x-devel-ubuntu24.04 come stage di build.
# Quell'immagine pesa ~4 GB compressa e contiene /opt/nvidia/nsight-compute/... con libQt6WebEngineCore.so.6,
# cioè esattamente il file che ha mandato in "no space left on device" il disco del runner GitHub.
# Qui installiamo da repository apt NVIDIA solo nvcc + cudart dev + cublas dev (i unici target che
# engine/cmake/backends/cuda.cmake richiede: CUDA::cudart, CUDA::cublas, CUDA::cublasLt), senza nsight.
#
# Build (dal workflow, mai pushata): docker build -t strata-relic-builder:slim -f builder.Dockerfile .
#
# ARG CUDA_MINOR: versione minor dei pacchetti (13-0 ... 13-5 esistono nel repo NVIDIA per ubuntu2404).
# Il progetto Relic è stato testato su Linux con CUDA 13.5, quindi il default è 13-5.
ARG BASE_IMAGE=ubuntu:24.04
FROM ${BASE_IMAGE}

ARG CUDA_MINOR=13-5
ARG CUDA_REPO_ARCH=x86_64
ARG UBUNTU_RELEASE=ubuntu2404

ENV DEBIAN_FRONTEND=noninteractive

RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates wget gnupg; \
    wget -q "https://developer.download.nvidia.com/compute/cuda/repos/${UBUNTU_RELEASE}/${CUDA_REPO_ARCH}/cuda-keyring_1.1-1_all.deb" \
         -O /tmp/cuda-keyring.deb; \
    dpkg -i /tmp/cuda-keyring.deb; \
    rm -f /tmp/cuda-keyring.deb; \
    apt-get update; \
    # Toolchain minima per compilare: nvcc (compilatore CUDA), cudart dev (runtime + header),
    # cublas dev (cublas e cublasLt). Le dipendenze (libnvvm, cuda-crt, cccl, driver-dev) arrivano da sole.
    apt-get install -y --no-install-recommends \
        cuda-nvcc-${CUDA_MINOR} \
        cuda-cudart-dev-${CUDA_MINOR} \
        libcublas-dev-${CUDA_MINOR}; \
    # Strumenti di build e packaging (cmake e ninja li installa il venv pip di Dockerfile.src, non qui).
    apt-get install -y --no-install-recommends \
        build-essential git ca-certificates python3 python3-pip python3-venv unzip \
        libgomp1 libatomic1; \
    rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*

# I pacchetti NVIDIA installano in /usr/local/cuda-<minor>: crea il symlink che CMake (find_package(CUDAToolkit))
# e tools/packaging/collect_libs.py (--search /usr/local/cuda/lib64) si aspettano.
RUN set -eux; \
    d="$(ls -d /usr/local/cuda-${CUDA_MINOR} 2>/dev/null | head -1)"; \
    test -n "$d"; \
    ln -sfn "$d" /usr/local/cuda; \
    test -x /usr/local/cuda/bin/nvcc; \
    nvcc --version

ENV CUDA_HOME=/usr/local/cuda \
    PATH=/usr/local/cuda/bin:$PATH \
    LD_LIBRARY_PATH=/usr/local/cuda/lib64

# Controllo che manchi davvero nsight-compute: è lui che ha riempito il disco del runner.
RUN set -eux; \
    if [ -d /opt/nvidia/nsight-compute ]; then echo "ERRORE: nsight-compute presente, il builder non è slim"; exit 1; fi; \
    echo "builder slim ok: $(du -sh /usr/local/cuda 2>/dev/null | cut -f1) in /usr/local/cuda"
