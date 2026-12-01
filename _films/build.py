#!/usr/bin/env python3
"""Build customer film pages from template.html + customers/<slug>/config*.json.

  python3 _films/build.py acteon            # -> <site root>/acteon/index.html (+ logo)
  python3 _films/build.py --all            # every folder in customers/
  python3 _films/build.py --new loreal     # scaffold customers/loreal/ from the generic demo
  python3 _films/build.py --new loreal --from acteon
  python3 _films/build.py acteon --out /tmp/preview

A folder may hold extra languages as config.<lang>.json next to config.json. They are all embedded in
<slug>/index.html, which gets a language switch; <slug>/<lang>/ redirects to <slug>/?lang=<lang>.

No dependencies (stdlib only). The site root is the folder that contains _films/.
"""
import argparse, html, json, re, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CUSTOMERS = HERE / "customers"
SITE_ROOT = HERE.parent
NBSP = " "

# Fixed-size lists: the film's layout has exactly this many slots.
COUNTS = {
    ("map", "teams"): 9,
    ("map", "people"): 15,
    ("map", "topics"): 11,
    ("meaning", "clusters"): 7,
    ("meaning", "phrases"): 3,
    ("sources",): 10,
    ("ask", "snippets"): 4,
    ("ask", "citations"): 4,
    ("ask", "thinking"): 5,
    ("etl", "headers"): 3,
}
DEFAULT_BASE = "demo"  # what --new copies: the generic demo
SCENES = ["intro", "extract", "transform", "load", "map", "meaning", "twin", "ask"]
RAW_KEYS = {"href", "file", "slug", "lang", "system", "name", "code", "cal"}  # no typography on these


def get(cfg, path):
    for k in path:
        cfg = cfg[k]
    return cfg


def has(cfg, path):
    """True when the key exists and is not empty/null/false."""
    try:
        return bool(get(cfg, path))
    except (KeyError, IndexError, TypeError):
        return False


def validate(cfg):
    errs = []
    for k in ["slug", "lang", "company", "twin", "pageTitle", "logo", "headline", "endHeadline", "cta", "ui",
              "systems", "sources", "etl", "map", "meaning", "scenes", "ask"]:
        if k not in cfg:
            errs.append(f"missing key: {k}")
    if errs:
        return errs
    for path, n in COUNTS.items():
        try:
            got = len(get(cfg, path))
        except KeyError:
            errs.append(f"missing key: {'.'.join(path)}")
            continue
        if got != n:
            errs.append(f"{'.'.join(path)} needs exactly {n} items (has {got})")
    for s in SCENES:
        if s not in cfg["scenes"]:
            errs.append(f"scenes.{s} is missing")
    names = {s["name"] for s in cfg["systems"]}
    if not 2 <= len(names) <= 9:
        errs.append("systems should have 2–9 entries")
    for i, src in enumerate(cfg["sources"]):
        if src.get("system") not in names:
            errs.append(f"sources[{i}].system '{src.get('system')}' is not one of systems[].name")
    for n in range(1, 5):
        if f"[{n}]" not in cfg["ask"]["answer"]:
            errs.append(f"ask.answer should cite [{n}]")
    for k in ["play", "filmLabel", "rewind", "pause", "resume", "skip", "replay"]:
        if k not in cfg["ui"]:
            errs.append(f"ui.{k} is missing")
    if cfg["logo"] is not None:
        for k in ["file", "alt", "width", "height"]:
            if k not in cfg["logo"]:
                errs.append(f"logo.{k} is missing (or set \"logo\": null for no client logo)")
    if cfg["cta"].get("cal"):
        b = cfg.get("booking") or {}
        for k in ["intro", "title", "sub", "points", "foot", "pick", "close", "loading", "open"]:
            if k not in b:
                errs.append(f"booking.{k} is missing (needed because cta.cal is set)")
    return errs


def typeset(text, lang):
    """Non-breaking spaces so numbers/units and French punctuation never wrap apart."""
    text = re.sub(r"(\d) (?=[^\s\[])", r"\1" + NBSP, text)  # not before a [n] citation
    if lang.startswith("fr"):
        text = re.sub(r" ([?:!;»])", NBSP + r"\1", text)
        text = re.sub(r"« ", "«" + NBSP, text)
    return text


def walk(obj, lang, key=None):
    if isinstance(obj, dict):
        return {k: walk(v, lang, k) for k, v in obj.items() if not k.startswith("_")}
    if isinstance(obj, list):
        return [walk(v, lang, key) for v in obj]
    if isinstance(obj, str) and key not in RAW_KEYS:
        return typeset(obj, lang)
    return obj


def configs(slug):
    """[(lang, Path)] for a customer folder: config.json first (the default page), then config.<lang>.json."""
    cdir = CUSTOMERS / slug
    main = cdir / "config.json"
    if not main.exists():
        sys.exit(f"{main} not found")
    out = [(json.loads(main.read_text(encoding="utf-8"))["lang"], main)]
    for f in sorted(cdir.glob("config.*.json")):
        out.append((f.name.split(".")[1], f))
    return out


def lang_switch(langs, label):
    """Buttons that switch the page language in place (only when there are 2+ languages)."""
    if len(langs) < 2:
        return ""
    btns = "".join(f'<button type="button" data-l="{l}" lang="{l}">{l.upper()}</button>' for l in langs)
    return f'<div class="lang" role="group" aria-label="{html.escape(label, quote=True)}" id="lang">{btns}</div>'


REDIRECT = """<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="robots" content="noindex">
<title>{title}</title>
<link rel="canonical" href="../?lang={lang}">
<meta http-equiv="refresh" content="0; url=../?lang={lang}">
<script>location.replace("../?lang={lang}" + location.hash);</script>
</head><body><a href="../?lang={lang}">{title}</a></body></html>
"""


def load(slug, lang, path, ref=None):
    cfg = json.loads(path.read_text(encoding="utf-8"))
    errs = validate(cfg)
    if cfg.get("lang") != lang:
        errs.append(f'{path.name} says "lang": "{cfg.get("lang")}" but its file name says {lang}')
    if ref is not None and not errs:
        # the scene layout comes from the default language: same systems, same source→system links
        if len(cfg["systems"]) != len(ref["systems"]):
            errs.append(f"systems must have the same {len(ref['systems'])} entries, in the same order, as config.json")
        else:
            rn = {s["name"]: i for i, s in enumerate(ref["systems"])}
            mine = {s["name"]: i for i, s in enumerate(cfg["systems"])}
            for i, (a, b) in enumerate(zip(cfg["sources"], ref["sources"])):
                if mine[a["system"]] != rn[b["system"]]:
                    errs.append(f"sources[{i}] belongs to a different system than in config.json")
    if errs:
        sys.exit(f"[{slug}/{path.name}] config errors:\n  - " + "\n  - ".join(errs))
    return walk(cfg, cfg["lang"])


def render(slug, out_root):
    cdir = CUSTOMERS / slug
    variants = configs(slug)
    langs = [l for l, _ in variants]
    cfgs = {}
    for lang, path in variants:
        cfgs[lang] = load(slug, lang, path, ref=cfgs.get(langs[0]))
    cfg = cfgs[langs[0]]  # the default language fills the static HTML; the script swaps in the others

    page = (HERE / "template.html").read_text(encoding="utf-8")
    # <!--@if key--> … <!--@endif--> keeps its content only when the config has that key set
    page = re.sub(r"<!--@if ([\w.]+)-->(.*?)<!--@endif-->",
                  lambda m: m.group(2) if has(cfg, m.group(1).split(".")) else "", page, flags=re.S)
    assert page.count("<!--@LANGS@-->") == 1
    page = page.replace("<!--@LANGS@-->", lang_switch(langs, cfg["ui"].get("language", "Language")))

    def sub(m):
        val = get(cfg, m.group(1).split("."))
        return html.escape(str(val), quote=True)
    page = re.sub(r"\{\{([\w.]+)\}\}", sub, page)

    data = {"default": langs[0], "detect": bool(cfg.get("detectLanguage")), "langs": cfgs}
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    assert page.count("/*@CONFIG@*/null") == 1
    page = page.replace("/*@CONFIG@*/null", blob)

    out = out_root / cfg["slug"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    if cfg["logo"]:
        logo = cdir / cfg["logo"]["file"]
        if not logo.exists():
            sys.exit(f"[{slug}] logo not found: {logo}")
        shutil.copy2(logo, out / logo.name)
    print(f"built {out / 'index.html'} ({', '.join(langs)})")
    for lang in langs[1:]:  # short links such as /demo/es/
        (out / lang).mkdir(exist_ok=True)
        (out / lang / "index.html").write_text(
            REDIRECT.format(lang=lang, title=html.escape(cfgs[lang]["pageTitle"])), encoding="utf-8")


def scaffold(slug, base=DEFAULT_BASE):
    dst = CUSTOMERS / slug
    if dst.exists():
        sys.exit(f"{dst} already exists")
    if not (CUSTOMERS / base / "config.json").exists():
        sys.exit(f"no customer folder called {base}")
    dst.mkdir(parents=True)
    made = []
    for _, src in configs(base):
        cfg = json.loads(src.read_text(encoding="utf-8"))
        cfg["slug"] = slug
        (dst / src.name).write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        made.append(src.name)
    print(f"created {dst}/ with {', '.join(made)} (copied from {base}).")
    print("Delete the languages you don't need, add a logo (or keep \"logo\": null), edit every field, then build.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug", nargs="?")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--new", metavar="SLUG")
    ap.add_argument("--from", dest="base", default=DEFAULT_BASE, metavar="SLUG", help="folder --new copies (default: demo)")
    ap.add_argument("--out", type=Path, default=SITE_ROOT)
    a = ap.parse_args()
    if a.new:
        return scaffold(a.new, a.base)
    slugs = sorted(p.name for p in CUSTOMERS.iterdir() if (p / "config.json").exists()) if a.all else [a.slug]
    if not slugs or slugs == [None]:
        ap.error("give a customer slug, --all, or --new SLUG")
    for s in slugs:
        render(s, a.out)


if __name__ == "__main__":
    main()
