# Fallout English Localization

English localization for three *Fallout 2* total conversions:
**Resurrection**, **Nevada (Expansion Version)**, and **Sonora (Extended Release)**.

Download a game, double-click, play. No install step, no configuration, no
hunting for patches.

Grab a ready-to-play archive from **[Releases](../../releases)**, or apply the
patch to an install you already have with `install.py`.

Everything here is free, and free to pass on. See [CREDITS.md](CREDITS.md) --
this work sits on top of years of other people's, and they are why it exists.

---

## What it covers

| Area | Scope |
|---|---|
| **Dialogue** | 885 revised strings across 196 `.msg` files |
| **Premade characters** | 10 rewritten bios, 7 transliterated names |
| **Character sheet** | Appearance-mod UI — Nevada and Resurrection, 102 strings |
| **Outfit port** | 317 skull-jumpsuit sprites for Nevada *(see the note below)* |

## Install

Requires Python 3.8+. Nothing else.

```bash
python install.py --list
```

```bash
python install.py --all --dry-run
```

```bash
python install.py --all
```

Target one game, or one step at a time:

```bash
python install.py --game nevada --steps dialogue,premade
```

If your installs are somewhere other than `C:\`, pass `--path`:

```bash
python install.py --game sonora --path "D:\Games\Fallout Sonora"
```

## Build a ready-to-play folder

`bundle.py` assembles your own installs into a single self-contained folder --
games copied in, patch already applied, one launcher per game:

```bash
python bundle.py --out "C:\FalloutTrilogy-English"
```

```
FalloutTrilogy-English/
  START HERE.txt
  Play Resurrection.bat
  Play Nevada.bat
  Play Sonora.bat
  games/
```

About 4.8 GB and under a minute on an SSD. The bundle is **not** committed here
and cannot be: GitHub caps files at 100 MB and each `master.dat` is roughly
double that. The script ships; the bundle is something you build.

`release.py` then turns a bundle into one archive per game for distribution,
since GitHub Releases caps a single asset at 2 GB:

```bash
python release.py --bundle "C:\FalloutTrilogy-English" --out "C:\fallout-release"
```

## Uninstall

The installer records every path it touched in `.falloutloc-manifest.json` in
the install root. `revert.py` reads it, restores replaced files from their
`.orig` backup, and deletes the files that were created outright — most
dialogue overrides and every ported sprite have no previous version to restore.

```bash
python revert.py --all
```

Verified round trip: install then revert against a copy of a Resurrection
install returns every file to a byte-identical state.

## How it installs

Dialogue and premade characters are written as **loose files** under the game's
`data/` folder, which the engine loads ahead of `master.dat`. No large archive
is ever rebuilt — full recompression of a 198 MB archive is impractically slow.

The appearance-mod archives are small, and have no loose-file override path, so
those are **repacked surgically**: the changed `.msg` is recompressed and every
other entry keeps its original stored bytes, leaving the rebuild identical apart
from the replaced files and the shifted offsets.

Re-running the installer is safe. It always patches from the `.orig` backup when
one exists, so edits never stack.

## Verified state

Two checks, and both must pass before anything ships.

`verify.py` counts Russian left in the text the engine will read:

```
Nevada         888 files   53,592 strings       0 Russian
Resurrection   538 files   56,329 strings       9 Russian
Sonora         888 files   57,570 strings       0 Russian
```

`tools/audit_gaps.py` catches the classes `verify.py` cannot see — text that
resolves only under `text\russian\` -- which renders in game as
**`Error`**, not as Russian -- English files shorter than the Russian they
shadow, and `sfall\translations.ini`, which is not a `.msg` at all and so no earlier
step ever looked at it:

```
                 "Error"   short   russian files   translations.ini
Nevada                 0       0               0   english
Resurrection           0       0             773   english
Sonora                 0       0               0   english
```

Resurrection's 773 all come from `F2_scipts_dialog.dat`, a mod that drops stock
*Fallout 2* dialogue (Arroyo, Klamath) into the archive in Russian. None is
loose, none is reachable — Resurrection does not use that content. Every file
the game can actually load is English.

**884 of the 885 revisions apply.** The one exception is `cmbatai2.msg` string
`32021` (`"Aaaargh!"`), which does not exist in any of the three installs —
only Nevada ships `cmbatai2.msg` at all, and its copy has no id `32021`. The
entry is retained in the source dictionary but has no target.

Per-game totals are the count of revisions that actually match a string in that
game's copy. Eight files (`misc`, `pipboy`, `quests`, `p_party_orders`,
`containr`, `cmbatai2`, `ecbandit`, `ecdogmet`) exist in more than one game, so
the per-game figures sum to more than 885.

## Savegames are never redistributed

Two published archives went out carrying real playthroughs — **10,774 save
files in Nevada, 1,582 in Resurrection**, about 470 MB between them. The
builder copied the install wholesale and nothing excluded `data/savegame`.

`bundle.py` now excludes it and recreates the empty folder in staging, so the
game can still save and nothing personal ships. If you build from your own
install, this is the check worth repeating before you upload anything:

```bash
7z l <archive>.zip | grep -ci savegame
```

## Two gap classes the string counts miss

Counting Russian strings only finds text that is *present but untranslated*. It
cannot see text that never resolves at all, and it never looks outside `.msg`.
Both bit the shipped Sonora build, and `tools/audit_gaps.py` now checks for
them across every game.

**Text that exists only in Russian renders as `Error`, not as Russian.** An
sfall mod ships its own text: Sonora's `fs_bookseller.dat` carried only
`text\russian\dialog\BookAsh.msg`, so with `language=english` the engine found
nothing and every line of that vendor's dialogue printed `Error`. Tell the two
apart by the symptom -- Russian on screen means the string resolved and was
never translated; `Error` means it did not resolve at all.

**A loose English file replaces the whole archive file, it does not merge.** A
5-line `intrface.msg` completely hides the 6-line Russian one a mod produced,
and the sixth id becomes `Error`.

**`sfall\translations.ini` is not a `.msg`,** so nothing in the pipeline read
it. It holds the karma messages, the quick-save prompt, poison damage, the
party HUD labels, and all fourteen unarmed attack names. 56 keys. Sonora's and
Olympus's were entirely Russian in their first releases; both are English now.

Mods can be **folders** as well as `.dat` archives -- Sonora ships
`InventoryFilter.dat` as a directory -- so an audit that reads only real
archives misses them.

## A fixed mistranslation: Ranger Kuyuk, Flagstaff Ruins

Sonora's own English inverts the outcome of the persuasion that *succeeds*. On
the "your motives are driven by your past" branch, the Russian has Kuyuk
relenting and agreeing to return to base, and the player saying goodbye. The
English printed the player giving up and Kuyuk refusing, so winning the
argument read as losing it.

`fcranger.msg` 473-475 are restored from the Russian in `master.dat`. This is a
defect in the game's shipped English, not something this project introduced --
the rest of that file is byte-identical to what Sonora ships.

## The outfit port, and permission

`data/outfit/sprites.txt` is a manifest of 317 **filenames**. The sprites
themselves are **Nevada Mod (Extended)'s artwork, not ours** — the installer
copies them out of your own copy of that mod and into your own Nevada install.

The art is Nevada Mod (Extended)'s author's work and is credited as such in
[CREDITS.md](CREDITS.md). `install.py` sources it from your own copy of that
mod; the release archives have it already applied.

Known gaps, investigated and accepted:

- 10 animations have no skull counterpart and still show the blue jumpsuit:
  `hmjmpsbe`, `bh`, `bj`, `bk` (weapon poses) and `bn`, `na`, `re`, `rh`, `rj`,
  `rk` (the death set plus one special).
- The appearance mod's seven alternate models (~1,155 sprites) wear blue
  full-time. No skull art exists for them anywhere.

The skull suit is not a palette recolor — 47.3% of pixels differ, 105 of 115
palette indices map to more than one target, and 6 of 30 frames differ in
dimensions. It is separately drawn art, so no mechanical transform closes the
gap. Only hand pixel-art would.

## Layout

```
install.py               apply the patch to an install
tools/audit_gaps.py      the two gap classes string counts cannot see
revert.py                restore from .orig backups
bundle.py                build a self-contained ready-to-play folder
release.py               split a bundle into per-game distributable archives
falloutloc/
  msg.py                 .msg parse / patch / verify
  gcd.py                 premade character name field
  games.py               install discovery, per-game facts
  manifest.py            record of what an install touched, for exact revert
  dat2.py                DAT2 read / extract / build
  dat_replace.py         surgical repack (untouched entries keep their bytes)
  classify.py            mojibake / hand-translation classifier
  steps/                 dialogue, premade, appearance, outfit
data/
  dialogue/              master_revisions.py + the 26 source batches
  premade/               bios (text) + names.json — no .GCD binaries shipped
  appearance/            extracted English UI strings
  outfit/sprites.txt     317 filenames, no art
  reference/             per-game string classification, batch plan
docs/
  FORMATS.md             file formats and the traps in them
  NOTES.md               project history and decisions
```

## Caveats

- Sonora's per-model appearance English is stock *Fallout 2* filler
  ("Generic Default Dude"), not a translation. It is deliberately not touched.
- Resurrection's character-sheet button reads "Close" where Nevada reads
  "Done". Deliberate — only Nevada's was in scope.
- `data/reference/art_port_list_interface.txt` is 103 **interface** sprites.
  It is kept for provenance and is unrelated to the 317-file outfit manifest,
  despite what earlier notes claimed.
- `data/reference/authored_*.json` is raw classifier output and contains
  mojibake tails. `data/dialogue/master_revisions.py` is the clean source of
  truth.

## Licence and credit

The tooling and the English text here are MIT, see [LICENSE](LICENSE). Take it,
change it, pass it on.

The games, the engine and the ported art belong to the people who made them,
listed in [CREDITS.md](CREDITS.md). Credit them.
