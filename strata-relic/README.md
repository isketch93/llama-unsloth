# strata-relic su Docker — build da sorgente per ZimaOS

Immagine GitHub Actions: **Strata v0.2.37 + patch Relic**, compilato da sorgente e impacchettato col
`tools/docker/Dockerfile.src` upstream, quindi con `engine-component.json` valido: è l'entrypoint lo trova
e ad avviarlo davvero.

## Cosa non andava prima (e perché il workflow è morto)

1. **Il disco del runner finiva.** Lo stage di build usava `nvidia/cuda:13.0.1-devel-ubuntu24.04`
   (~4 GB compressi) che contiene `/opt/nvidia/nsight-compute/.../libQt6WebEngineCore.so.6`: è esattamente
   il file del tuo errore. Il runner `ubuntu-latest` ha poco spazio e BuildKit deve estrarre i layer e fare
   gli snapshot: «no space left on device». Il job è morto dopo ~2,5 min, nello step *Build e push*.
   → ora c'è un **builder CUDA slim** (`builder.Dockerfile`): dai repo apt NVIDIA solo `cuda-nvcc`,
   `cuda-cudart-dev`, `libcublas-dev`, cioè i target che `engine/cmake/backends/cuda.cmake` richiede
   (`CUDA::cudart`, `CUDA::cublas`, `CUDA::cublasLt`), **nsight escluso**; più un passo che libera spazio
   prima della build. Ho tolto anche `docker/setup-buildx-action`: col driver a container il builder tiene
   i suoi snapshot a parte e raddoppia l'uso del disco — uso `docker build` diretto.

2. **Relic non sarebbe mai stato usato** (il problema più grave, e non si vedeva nel log).
   Il Dockerfile precedente compilava il binario e lo copiava in `/opt/relic/`, ma l'entrypoint cerca un
   pacchetto engine in `/opt/strata/components/engine/<pkg>/engine-component.json`, e `STRATA_BIN` è
   rispettato solo sul percorso hy4-flash. Quindi, anche con build riuscita, avrebbe avviato **Strata stock**.
   → ora Relic è compilato *dentro* il engine package upstream, cioè nel posto giusto.

3. **Mancavano i flag CMake di Relic.** Il `Dockerfile.src` upstream non passa
   `-DSTRATA_GEOMETRY=q4_lite`, `-DSTRATA_WINDOW_MAX_T=64`, `-DSTRATA_Q4S=ON`, `-DSTRATA_OWN_CPU_QUANT=ON`,
   `-DSTRATA_WERROR=OFF` (quelli di `patches/LINUX.md`). Senza `q4_lite` il motore non compila la forma
   Qwen4-35B-A3B: più lento o non funzionante. → `patches/relic-dockerfile-src-flags.patch` (una riga,
   verificata: si applica pulitamente su una clone fresca di v0.2.37).

## File da aggiungere alla tua repo

```
.github/workflows/build_strata_relic.yaml                # sostituisce quello attuale
strata-relic/builder.Dockerfile                          # nuovo
strata-relic/patches/relic-dockerfile-src-flags.patch    # nuovo
strata-relic/docker-compose.yaml                         # nuovo (per ZimaOS/CasaOS)
strata-relic/Dockerfile                                  # si può eliminare: non più usato
```

I due patch dell'engine (`custom-strata-vs-v0.2.37.patch`, `linux-gcc-build-fix.patch`) **non** vanno copiati
nella tua repo: il workflow li prende da `KyokoTanaami/strata-relic` allo stesso SHA che usa per taggare
l'immagine, così patch e binario corrispondono sempre.

## Comandi da eseguire (dalla root della clone della tua repo)

```bash
WS=<percorso del workspace>          # dove trovi la cartella strata-relic-docker
cp "$WS/strata-relic-docker/.github/workflows/build_strata_relic.yaml" .github/workflows/
mkdir -p strata-relic/patches
cp "$WS/strata-relic-docker/strata-relic/builder.Dockerfile"                  strata-relic/
cp "$WS/strata-relic-docker/strata-relic/patches/relic-dockerfile-src-flags.patch" strata-relic/patches/
cp "$WS/strata-relic-docker/strata-relic/docker-compose.yaml"                 strata-relic/
git rm -f strata-relic/Dockerfile                      # facoltativo: non più usato

git add .github/workflows/build_strata_relic.yaml strata-relic/
git commit -m "build(strata-relic): builder CUDA slim + Relic nel component package"
git push origin main
```

Poi **Actions → Build Strata Relic image → Run workflow** (`force` per ricostruire comunque). La prima build
compila l'engine CUDA: conta 30-60 minuti. Le successive vengono saltate se lo SHA di Relic non cambia
(passo «Già costruita?»), come nei tuoi altri workflow.

## Avvio su ZimaOS

Modifica `strata-relic/docker-compose.yaml`: il path dei **tuoi** file modello (montati in `/models`, sola
lettura), quello della cartella dati e **una tua API key** (`API_KEY`). Poi:

```bash
docker compose -f strata-relic/docker-compose.yaml up -d
docker logs -f strata-relic
```

API su `http://<server>:2564/v1` (compatibile OpenAI). La chiave la vedi con
`docker exec -it strata-relic strata launch --show-key --preset docker`.

**Dopo il primo push**: GHCR crea il pacchetto come *privato*. Vai su Packages → Package settings →
**Change visibility → Public**, oppure fai `docker login ghcr.io` sulla ZimaOS prima del pull.

## Limiti da sapere (Linux)

- Su Linux i **RAM heads** dell'Engram sono una funzione Windows: `--ple-ram-heads > 0` viene rifiutato, si
  usa `0` (`patches/LINUX.md`). Il default del motore è già 0, quindi non serve passarlo. Vale anche per
  `STRATA_RANKED_RAM`, `STRATA_PROMOTION_SHADOW`, `STRATA_RESIDENT_SHADOW_MB`: su Linux non fanno nulla.
- Quindi il riferimento realistico è il profilo **SSD-only** (~158 tok/s nei benchmark Linux), non il
  «tuned» da 163 misurato su Windows.
- `CUDA_ARCHITECTURES=86` = RTX 3060. Se cambi scheda cambia quel valore nel workflow (89 = RTX 40, 120 = RTX 50).
- CUDA 13 richiede driver NVIDIA **580+**; con driver 575-579 serve la variante CUDA 12 (in quel caso cambiano)
  `builder.Dockerfile` e il `CUDA_IMAGE`).

## Cosa NON ho potuto verificare da qui

Questo ambiente non ha demon Docker né GPU, quindi **non ho eseguito io la build**: ho verificato a priori
che i patch si applicano, che le opzioni CMake esistono in v0.2.37, che i nomi dei pacchetti CUDA esistono
nel repo apt NVIDIA e che YAML e shell dei step sono validi. La prova definitiva è il primo run del workflow:
se fallisce, mandami il log dello step che si rompe.