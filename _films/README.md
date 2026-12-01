# Customer films

One template, one config per prospect. Each build produces `mellizoai.com/<slug>/`.

```
_films/
  template.html                      the film (animation, layout, styles, booking widget), shared by every page
  build.py                           fills the template from a config (Python 3, no dependencies)
  customers/demo/config.json         the generic Mellizo demo (English): the master every new customer starts from
  customers/demo/config.es.json      … the same demo in Spanish  (same page, /demo/?lang=es)
  customers/demo/config.fr.json      … and in French             (same page, /demo/?lang=fr)
  customers/<slug>/config.json       everything specific to one customer
  customers/<slug>/<logo>.png        their logo (light-on-dark, ~28px tall when shown)
```

The folder starts with `_`, so GitHub Pages (Jekyll) does not publish it. Configs and the template stay private; only the built `<slug>/` folders go live.

## How changes spread

- **The film itself** (animation, layout, styles, booking dialog) lives only in `template.html`. Change it once and every page changes: `/demo/`, `/acteon/`, every customer.
- **The words** live in each `config*.json`. A customer's config only replaces text, so it can't drift from the template.
- **Pushing to `main` rebuilds everything.** The `Build customer films` GitHub Action runs `build.py --all` whenever anything in `_films/` changes on `main`, commits the rebuilt pages and redeploys the site. You can still build locally to preview before pushing.

Changing the generic demo's *text* (`customers/demo/`) does not change existing customers: they each have their own copy of the words. Only new customers made with `--new` start from it.

## New customer

```bash
python3 _films/build.py --new loreal                 # copies the generic demo (all its languages)
python3 _films/build.py --new loreal --from acteon   # or start from another customer
# delete the config.<lang>.json files you don't need, add a logo, edit config.json
python3 _films/build.py loreal                       # writes loreal/index.html (+ loreal/<lang>/) + logo
```

Rebuild every page after a template change: `python3 _films/build.py --all`. Preview without touching the site: `--out /tmp/preview`.

## Languages

All languages of a customer live in one page, `/<slug>/`. `config.json` is the default language; each `config.<lang>.json` next to it adds one, and the page gets a FR · EN style switch in the top-right corner that changes language without restarting the film. `?lang=es` opens a given language, and `/<slug>/es/` is a short link that redirects there. Set `"detectLanguage": true` in `config.json` to open the page in the visitor's browser language when it is one of yours (the generic demo does this).

Each file is a complete config, and its `"lang"` must match its file name. The animation layout comes from `config.json`, so every language must list the same `systems` in the same order, with each source pointing at the same system. A folder with only `config.json` gets no switch.

## What goes in config.json

| Key | What it is |
|---|---|
| `company`, `twin`, `pageTitle`, `lang` | Name of the prospect, name of their twin, tab title, page language |
| `description` | Optional. Text for link previews (WhatsApp, LinkedIn, e-mail) |
| `logo` | `{file, alt, width, height}`, or `null` for no client logo (only Mellizo shows) |
| `headline`, `endHeadline`, `cta` | Title card, end card, booking button (`label` + `href`) |
| `cta.cal` | Optional. A Cal.com event such as `"tomas-ploquin-ebghp6/20min"`: the button then opens the same booking dialog as the landing page. Needs `booking` |
| `booking` | Text of the booking dialog: `intro`, `title`, `sub`, `points` (3), `foot`, `pick`, `close`, `loading`, `open` |
| `ui` | Button labels / aria labels. `ui.hint` is optional (small line under the play button); `ui.language` names the language switch |
| `detectLanguage` | Optional, in `config.json` only. Open in the visitor's browser language |
| `systems` | 2–9 tools they use, shown in the Extract scene. `weight` = how much data flows from it |
| `sources` | **10** floating snippets in the opening scene. `system` must match a `systems[].name` |
| `etl` | 3 step headers, the prism caption, private-server name + its tags (any number). `etl.cube` optional: the label on the server cube, if different from the server name |
| `map` | The company map: **9** `teams`, **15** `people` (initials style, e.g. "Claire M."), **11** `topics`. Person *j* sits in team `[0,1,1,2,2,3,3,4,4,5,5,6,7,8,8][j]`. The "hot path" that lights up is topic 0 → person 3 → topics 1 → 2 → 3, so make those the story of the demo question |
| `meaning` | **7** topic clusters, **3** same-idea phrases in 3 languages, the merged label |
| `scenes` | Kicker / line / sub-line for the 8 scenes: intro, extract, transform, load, map, meaning, twin, ask |
| `ask` | The demo question, **5** thinking steps, **4** source snippets, the answer citing `[1]`–`[4]`, **4** citation chips, meta line |

Counts in **bold** are fixed by the layout; the build refuses a config with the wrong count or a source pointing at an unknown system. Keys starting with `_` are notes and are ignored.

You don't need to type non-breaking spaces: the build keeps numbers with their unit (`20 déc.`, `48 min`) and, for `lang: "fr"`, puts them before `? : ! ; »` and after `«`.

## Changing the film itself

Edit `template.html`, then `build.py --all` (or just push to `main`). Text in it is either `{{key}}` (filled at build time) or read from `C.…` in the script. Blocks wrapped in `<!--@if key-->…<!--@endif-->` only appear when the config sets that key. Don't put customer copy directly in the template.
