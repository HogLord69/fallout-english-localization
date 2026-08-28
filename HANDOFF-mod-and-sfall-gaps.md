# Handoff: two gap classes the ports missed, audited across all five games

Written after fixing a bug report against the shipped **Sonora English** build
(`Fallout-Sonora-English.zip`, unpacked to
`C:\Users\adamn\Downloads\Fallout-Sonora-English\Fallout-Sonora-English`).

Reported symptoms: *"the book vendor mod dialog is broken — it just says Error"*,
*"when a limb is broken the text box also says error"*, and *"the karma messages
are in Russian"*.

All three were real. None was a dialogue-revision problem. They came from **two
blind spots in the pipeline**, and I have now audited every game for both.

---

## Blind spot 1 — text that resolves only under `text\russian\`

`install.py` patches `.msg` files the game already has in English. Nothing
notices a file that exists **only** in Russian.

An sfall mod ships its own text. Sonora's `fs_bookseller.dat` ships
`text\russian\dialog\BookAsh.msg` and nothing else. The build runs
`language=english`, so the engine looks for `text\english\dialog\BookAsh.msg`,
finds nothing, and **every line that mod's script asks for renders as "Error"**.

Be precise about the symptom — it is the fastest way to classify a report:

| on screen | meaning |
|---|---|
| Russian text | the string resolved; it was never translated |
| **`Error`** | the string **did not resolve** — wrong path, or missing id |

A loose English file **replaces the whole file**. It does not merge per id. So a
5-line `data\text\english\game\intrface.msg` completely hides the 6-line Russian
one a mod produced, and the sixth id becomes "Error".

## Blind spot 2 — `sfall\translations.ini`

**Not a `.msg` file, so nothing in the pipeline ever looked at it.** sfall's
script mods read their user-facing strings from it. In the shipped Sonora build
it was still entirely Russian — that is where the reported karma messages came
from:

```
KarmaGain=Вы получаете %d ед. славы.
```

It also carries the quick-save prompt, poison damage, "you picked up X", the
party HUD labels (`Lvl:` / `AC:` / `Addicted`), companion attack barks, critical
hit messages, the character-screen "HP per level" / "SP per level" stat names,
all fourteen **unarmed attack names shown in the player's inventory** (Punch,
Haymaker, Hook Kick …), and the party-control toggles. 56 keys.

### A bug in the Russian original, inherited

Sonora's `[Combat]` keys were spelled with a **Cyrillic `С` (U+0421)**, not a
Latin `C`:

```
СriticalMsg0=...      <-- Cyrillic С
```

sfall looks for `CriticalMsg0`, so those four keys never matched and the option
silently did nothing. Resurrection's English file already uses the Latin
spelling. Do not "preserve" the Cyrillic key. Olympus's are already Latin.

---

## Audit results — all five games

Run `python tools\audit_gaps.py "<game dir>"` (added by this handoff). It
resolves every `.msg` through the engine's real load order and reports all three
conditions. Figures below are after my Sonora fixes.

| game | russian-only text → "Error" | english file short of ids | english files still russian | `translations.ini` |
|---|---|---|---|---|
| **Sonora — shipped release** | 0 *(was 4)* | 0 *(was 1)* | **1 file, 263 strings** | english *(was 56 keys russian)* |
| **Sonora — dev install** `C:\Fallout Sonora (Extended Release)` | **4** | **1** | **3 files** | **55 russian values** |
| Nevada | 0 | 0 | 0 | english |
| **Resurrection** | 0 | 0 | **778 files** (see below) | english |
| **Olympus 2207** | 0 | 0 | 0 | **55 russian values** |
| SotJ | 0 | 0 | 0 | english |

### Sonora dev install is behind the release

`C:\Fallout Sonora (Extended Release)` still has every bug I fixed in the
release, plus more: `misc.msg` 69 russian strings, `p_party_orders.msg` 29,
`pipboy.msg` 518. Re-run the installer against it, then apply this handoff's
fixes.

### Resurrection — 778 files, but only 7 matter

771 come from the `F2_scipts_dialog.dat` mod, which drops stock *Fallout 2*
dialogue (Arroyo, Klamath …) into `text\english\` in Russian. 773 of the flagged
files exist **only** via that mod — Resurrection does not use Arroyo content, so
they are mostly dead weight. **No file was regressed**: I checked every flagged
name against `master.dat`/`critter.dat` and the base copy is Russian in all 5
cases where one exists.

The 7 that are **loose, and therefore reachable**, are real:

| file | russian strings | covered by `data\crossfill\engine_en.json`? |
|---|---|---|
| `dialog\containr.msg` | 111 | **yes, all 111** |
| `game\misc.msg` | 120 | **yes, all 120** |
| `game\p_party_orders.msg` | 29 | **yes, all 29** |
| `dialog\ecdogmet.msg` | 15 | **yes, all 15** |
| `dialog\ecbandit.msg` | 14 | **yes, all 14** |
| `dialog\tshelter.msg` | 7 | no |
| `dialog\raiders2.msg` | 2 | no |

**289 of 298 are already sitting in the repo's crossfill data and were simply
never applied to this install.** `containr.msg` alone is every container's "You
see a…" description; `misc.msg` includes "Are you sure you want to quit?". Run
the crossfill step against Resurrection and check why it did not take.

### Olympus 2207

`sfall\translations.ini` is 55 of 56 values Russian — the same bug Sonora had,
including the karma messages (`KarmaGain=Вы получаете %d ед. кармы.`). Its file
is **line-for-line structurally identical** to Resurrection's English one, so the
fix is a single file copy. Its `CriticalMsg` keys are already Latin. I did not
touch it, since Olympus has its own project at `C:\olympus-2207-english`.

### SotJ

Clean on all counts. Its `translations.ini` lives at
`sFall\configs\translations.ini` (pointed to by `TranslationsINI=` in
`ddraw.ini`), and its **values are already English** — only its comments are
Russian, which is cosmetic. An earlier version of my audit false-positived on
this; `audit_gaps.py` now checks values only.

---

## How to audit properly

Do not chase one symptom. Resolve every `.msg` the way the engine does and
compare id sets. One pass found every Sonora problem at once.

Load order, **lowest priority first** (from `ddraw.ini`'s own header):

```
master.dat  <  critter.dat  <  sfall.dat  <  mods\  <  loose data\
```

Within `mods\`, `MODS_ORDER.INI` lists mods top-to-bottom and **later lines
win**; anything present but unlisted is autoloaded in *reverse* alphabetical
priority. Three traps, all of which cost me a pass:

- **Mods can be folders, not just `.dat` files.** Sonora ships `Glasses.dat`,
  `InventoryFilter.dat` and `KeysHelp.dat` as *directories*. My first pass read
  only real archives and missed `InventoryFilter.dat\text\russian\game\inventory_filter.msg`
  entirely — a fifth bug I only found after handling folder-mods. Walk both.
- **`sfall\` at the game root is not a mod folder**, but holds `translations.ini`
  and the global scripts.
- **`cyr()` on a whole file is too blunt for `.ini`** — it flags Russian
  comments. Check values only.

Then for every resolved `text/russian/<path>`:

1. does `text/english/<path>` exist at all? → if not, "Error" everywhere
2. is the English id set a **superset**? → if not, "Error" on the gap
3. does the English file still hold cp1251 Cyrillic? → untranslated, not broken

### Per-game checklist

- [ ] `sfall\translations.ini` — values Russian? (**Olympus and the Sonora dev install: yes**)
- [ ] every `mods\*` entry, **including folder-mods** — `text\russian\` with no English twin?
- [ ] mod resources beyond `.msg`: `InvenFilter.ini`'s `Language=` and its
      `pcx\InvFilterArt\<lang>\` art folder (see below)
- [ ] loose English `.msg` shorter than the Russian it shadows (`intrface.msg`)
- [ ] non-`.msg` player-facing text: `premade\*.BIO` / `*.GCD` names,
      `text\english\credits.txt`, `quotes.txt`, `cuts\*.txt` death narration

---

## What I changed in the Sonora release build

All under `C:\Users\adamn\Downloads\Fallout-Sonora-English\Fallout-Sonora-English`.
`.orig` backups sit beside every modified file; the new files had no prior
existence, so deleting them reverts cleanly.

| path | change |
|---|---|
| `data\text\english\dialog\BookAsh.msg` | **new** — 44 strings, translated |
| `data\text\english\dialog\BookDog.msg` | **new** — 3 strings, translated |
| `data\text\english\game\SCRNSET.MSG` | **new** — copied from the SotJ port; the Russian source is byte-identical between the two games |
| `data\text\english\game\intrface.msg` | added `{105}{}{CRIPPLED}` |
| `data\text\english\game\misc.msg` | translated ids `9102`, `9103` |
| `sfall\translations.ini` | replaced with Resurrection's English copy — structurally identical, all 56 keys, Latin `CriticalMsg` |
| `mods\InventoryFilter.dat\text\english\game\inventory_filter.msg` | **new** — copied from Nevada's English copy of the same mod (identical 16 ids) |
| `mods\InventoryFilter.dat\pcx\InvFilterArt\eng\` | **new** — English button art, copied from Nevada |
| `mods\InventoryFilter.dat\InvenFilter.ini` | `Language=russian` → `english`; `ToolGroupPids` and `UseBackImage` left at Sonora's values |

Sonora was the only install shipping the **Russian** build of InventoryFilter —
Nevada, Resurrection, Olympus and SotJ all already have `eng` art and an English
`inventory_filter.msg`. Worth folding that into `install.py` as a mod-resource
step rather than a one-off.

Both new `.msg` files were produced by substituting only the third `{}` field of
the mod's own Russian file, so every other byte — ids, blank lines, CRLF — is
unchanged. Each was read back off disk and compared before I called it done.

Ashley's wall quotations (`BookAsh.msg` 402-407) are real quotations rendered
into Russian, so they were restored to their published English wording rather
than translated back out of Russian: La Rochefoucauld, Saint-Exupéry, Chesterton,
Maugham, Dante, the Dhammapada. Her dog `Чудовище` is **Beast**. Skill names in
the book-learning messages follow this build's own `skill.msg` ("First aid",
"Traps", "Sneak", "Outdoorsman").

---

## Still outstanding — not fixed

`data\text\english\game\pipboy.msg` in Sonora holds **263 Russian strings**
(~1,600 words): 11 holodisk titles and 252 body lines. This is the in-game
holodisk library — Survival Rules, the Founder's Records, the Vault 27 Diary, the
Expedition Report, Sergeant McBain's recording. Body text groups by holodisk at
ids 2000/3000/4000/5000/6000/7000/8000/9000/10000/11000, the largest being 3000
with 102 lines.

It displays as Russian, **not** "Error" — untranslated, not broken. I checked
`crossfill\engine_en.json`: its `pipboy.msg` has 1,069 entries but **covers none
of these ids** (different game's id range), so there is nothing to port. This is
a genuine translation job, which is why I left it.
