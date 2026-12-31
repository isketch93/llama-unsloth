#!/usr/bin/env python3
"""Costruisce la configurazione di avvio di Strata con il motore Relic.

Parte dalla configurazione che Strata ha gia' preparato per il modello (pack,
tokenizer, profilo esperti, drafter), sostituisce il motore con il binario di
Relic e applica le impostazioni del profilo Relic per la RTX 3060 (512K).

Uso (dentro il container):
  python3 /opt/relic/relic-config.py \
      --base /data/state/strata/launch/docker.json \
      --out  /data/relic/relic.json

Poi:
  strata serve --profile /data/relic/relic.json --host 0.0.0.0 --port 8080

Solo libreria standard.
"""
import argparse
import glob
import json
import os
import re
import sys

# Funzioni che nel profilo Relic funzionano solo su Windows
WINDOWS_ONLY_ENV = {
    "STRATA_RANKED_RAM",
    "STRATA_PROMOTION_SHADOW",
    "STRATA_RESIDENT_SHADOW_MB",
    "STRATA_SERVE_TIMER",
}
PLACEHOLDER = re.compile(r"^<[A-Z0-9_]+>$")


def flag_value(args, flag):
    for i, item in enumerate(args):
        if item == flag and i + 1 < len(args):
            return args[i + 1]
    return None


def set_flag(args, flag, value):
    for i, item in enumerate(args):
        if item == flag and i + 1 < len(args):
            args[i + 1] = str(value)
            return
    args += [flag, str(value)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True, help="configurazione di avvio preparata da Strata (JSON)")
    ap.add_argument("--template", default="/opt/relic/configs/rtx3060-12gb-512k.json")
    ap.add_argument("--out", required=True)
    ap.add_argument("--exe", default="/opt/relic/strata-relic")
    ap.add_argument("--components", default="/opt/strata/components")
    ap.add_argument("--context", type=int, help="sovrascrive --max-context")
    ap.add_argument("--kv-resident", type=int, help="sovrascrive --kv-resident")
    ap.add_argument("--ple-ram-heads", default="0", help="su Linux solo 0 e' accettato")
    # percorsi: se omessi si prendono dalla configurazione base
    ap.add_argument("--pack")
    ap.add_argument("--native", help="GGUF del modello (primo file)")
    ap.add_argument("--engram", help="file engram Q5_1")
    ap.add_argument("--expert-profile")
    ap.add_argument("--drafter", help="pack del drafter DFlash2")
    ap.add_argument("--draft-vocab")
    ap.add_argument("--mmproj", help="file mmproj per le immagini (lettore di immagini ufficiale)")
    ap.add_argument("--log")
    opts = ap.parse_args()

    with open(opts.base, encoding="utf-8-sig") as fh:
        base = json.load(fh)
    with open(opts.template, encoding="utf-8-sig") as fh:
        tpl = json.load(fh)

    base_args = [str(x) for x in base.get("args", [])]

    # Il drafter DFlash2 di Strata sta nella configurazione ("draft_model" o "dflash2": {"pack"}), non negli argomenti;
    # il vocabolario del drafter e' un file fornito con l'immagine.
    def base_drafter():
        v = flag_value(base_args, "--draft-model") or base.get("draft_model")
        if not v and isinstance(base.get("dflash2"), dict):
            v = base["dflash2"].get("pack")
        return v

    def base_vocab():
        v = flag_value(base_args, "--mtp-draft-vocab") or flag_value(base_args, "--draft-vocab")
        if v:
            return v
        sub = str(base.get("qwen4_draft_vocab") or "latin")
        for cand in (f"/opt/strata/terminal/data/draft_vocab_{sub}.bin", "/opt/strata/terminal/data/draft_vocab_latin.bin",
                     "/opt/strata/terminal/data/draft_vocab.bin"):
            if os.path.isfile(cand):
                return cand
        return None
    values = {
        "<MODEL_PACK_DIR>": opts.pack or flag_value(base_args, "--pack"),
        "<MODEL_GGUF>": opts.native or flag_value(base_args, "--native"),
        "<ENGRAM_Q5_1>": opts.engram or flag_value(base_args, "--ple-gguf"),
        "<EXPERT_PROFILE>": opts.expert_profile or flag_value(base_args, "--expert-profile"),
        "<DRAFTER_PACK>": opts.drafter or base_drafter(),
        "<DRAFT_VOCAB>": opts.draft_vocab or base_vocab(),
    }

    args = []
    for item in tpl["args"]:
        if item == "--serve":          # lo aggiunge il server di Strata
            continue
        args.append(str(item))
    args = [values[a] if (a in values and values[a] is not None) else a for a in args]

    missing = sorted({a for a in args if PLACEHOLDER.match(a)})
    if missing:
        sys.exit("Mancano questi percorsi (passali con le opzioni indicate): " + ", ".join(missing) +
                 "\n  <MODEL_PACK_DIR>=--pack  <MODEL_GGUF>=--native  <ENGRAM_Q5_1>=--engram"
                 "\n  <EXPERT_PROFILE>=--expert-profile  <DRAFTER_PACK>=--drafter  <DRAFT_VOCAB>=--draft-vocab")

    # tokenizzatore e GGUF denso: stesso file del modello
    if str(opts.ple_ram_heads) != "0":
        print("Attenzione: su Linux --ple-ram-heads > 0 viene rifiutato dal motore.", file=sys.stderr)
    set_flag(args, "--ple-ram-heads", opts.ple_ram_heads)
    if opts.context:
        set_flag(args, "--max-context", opts.context)
    if opts.kv_resident:
        set_flag(args, "--kv-resident", opts.kv_resident)

    env = {}
    for key, value in (base.get("env") or {}).items():
        env[key] = str(value)
    for key, value in tpl.get("env", {}).items():
        if key in WINDOWS_ONLY_ENV:
            continue
        if PLACEHOLDER.match(str(value)):
            value = opts.components if key == "STRATA_COMPONENTS_DIR" else None
        if value is not None:
            env[key] = str(value)

    # librerie CUDA: quelle del pacchetto motore ufficiale
    lib_dirs = list(base.get("lib_dirs") or [])
    for pkg in sorted(glob.glob(os.path.join(opts.components, "engine", "*"))):
        if os.path.isdir(pkg) and pkg not in lib_dirs:
            lib_dirs.append(pkg)

    out = dict(base)
    out["exe"] = opts.exe
    out["args"] = args
    out["env"] = env
    out["lib_dirs"] = lib_dirs
    out["model_name"] = (base.get("model_name") or "qwen4-35b-a3b") + "-relic"
    # Immagini: le legge un programma separato di Strata (config "vision"), il motore riceve solo --vision.
    vision = dict(base.get("vision") or {})
    if opts.mmproj and not vision:
        sys.exit("La configurazione base non ha il lettore di immagini: avvia la preparazione con VISION=cpu, poi riprova.")
    if vision:
        if opts.mmproj:
            vision["mmproj"] = opts.mmproj
        out["vision"] = vision
        if "--vision" in base_args and "--vision" not in args:
            args.append("--vision")
    else:
        out.pop("vision", None)
    if opts.log:
        out["log"] = opts.log

    os.makedirs(os.path.dirname(os.path.abspath(opts.out)), exist_ok=True)
    with open(opts.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    print(f"Scritto {opts.out}")
    print(f"  motore : {out['exe']}")
    print(f"  immagini: {'si' if out.get('vision') else 'no'}")
    print(f"  context: {flag_value(args, '--max-context')}  kv-resident: {flag_value(args, '--kv-resident')}  ram-heads: {flag_value(args, '--ple-ram-heads')}")


if __name__ == "__main__":
    main()
