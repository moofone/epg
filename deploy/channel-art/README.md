# Channel artwork pipeline (self-hosted guide)

This directory holds the tooling and research data that fill in missing CA/US
channel logos for the self-hosted guide at `/opt/epg`. The guide is served from
`http://<host>:3000/`. Logo PNGs are **not** committed. They live only on the
server, in `public/channel-art/<sha256>.png`, and are regenerated locally from
`results/` into the ignored `assets/` directory.

## Server layout (`/opt/epg`)

| File | Role |
|---|---|
| `epg-icons.json` | Maps a station ID to a channel-art PNG; overrides the guide icon |
| `aliases.tsv` | Extra display names (`station<TAB>alias`), applied by `add-aliases.js` |
| `epg-artwork-stations.json` | Artwork-only stations (`<Name>.<cc>@Art`) with names and PNG, no programmes |
| `/usr/local/lib/epg-merge.py` | Publish step; this copy (`epg-merge.py`) also injects the artwork-only stations |

`epg-grab.timer` runs `epg-refresh-paced`. That script grabs, runs
`add-aliases.js`, then runs `epg-merge.py --publish`. Publish only while
`epg-grab.service` is inactive.

## Flow

1. `inventory.py` lists the CA/US provider rows that are still missing art. It
   reads them from the Plozz offline replay, and `batch.py` groups them into
   brands and `batches/NN.json`.
2. Research agents follow `BRIEF.md` (prepare tasks with `mktasks.py`) and write
   one entry per brand to `results/NN.json`. A result is either a logo URL plus
   a staged file, or a documented verdict (`not_a_linear_channel`,
   `no_logo_found` or `unidentifiable`). `retry.py` builds `R*` batches for
   rejected finds. `tools/` holds the helpers for manual research
   (`look.py`, `grab.py`, `pass2.py`, `patch.py`, `build.py`).
3. `process.py` validates and rasterises each result and builds
   `deploy-plan.json`, applying these rules:
   - **Crisp:** at least 702 px wide or 248 px tall, with transparency.
   - **Safe SVG:** no scripts, embedded images, entities or external hrefs.
   - **Shared logo:** a PNG that 3 or more brands would declare is dropped,
     because the app treats it as a placeholder.
   - **Opaque stems:** a reused network or market icon gets an `Art<sha12>`
     stem, so the station does not declare that brand.
   - **California affiliates:** skipped.
   - **Exclusions:** brands listed in `exclude.json` are skipped.
4. `cycle.sh` runs four steps in a loop: process, `simulate.py`, the replay, and
   `regress.py`. When the regression fails, `autofix.py` excludes brands whose
   PNG became a placeholder. It stops at `CLEAN`, which means no existing pick
   was lost.
   - The sim drops every live `@Art` station before applying the plan, because
     `deploy.py` replaces `epg-artwork-stations.json` wholesale.
5. `deploy.py --publish` backs up the server files as `*.bak-exhaust-<ts>`. It
   then uploads the new PNGs, merges the icons and aliases, writes the artwork
   stations and republishes.
6. `refresh-corpus.py` refreshes the replay corpus from the live guide into
   `ref/guide-channels.live.json`.
   - It never overwrites `ref/guide-channels.json`. That file is the
     pre-exhaust guide that `process.py` plans from; if it held the live guide,
     the artwork stations would be dropped.
7. `residual.py` classifies every row that is still missing (see
   `residual-report.txt`).

## Prerequisites

- `rsvg-convert` and `sips` (macOS).
- SSH access to the guide host.
- The replay harness (see "Replay harness" below), built into the ignored `ref/harness`.
- `ref/providers.json` (ignored) names the provider corpora of the replay harness (see `providers.py`).
- `ref/` (ignored) also holds the iptv-org API dumps (`api_channels.json`,
  `api_feeds.json`, `api_logos.json`), `gazetteer.json` and the guide snapshots.

## Result (Dec 2026)

Covered rows out of all rows, compared with the starting baseline:

| Provider | Country | Baseline | After |
|---|---|---|---|
| A | CA | 571/671 | 629/671 |
| A | US | 3048/4224 | 3342/4224 |
| B | CA | 520/670 | 638/670 |
| B | US | 2771/3337 | 2908/3337 |

That is 607 rows fixed. The 598 US show-loop rows were excluded by design.

## Round 2 (US only)

`mks.py` writes `batches/S00-S15.json` for brands that round 1 left as
`no_logo_found`, `unidentifiable` or gate-failed `invalid`. Each item carries a
`round2` object with the earlier verdict and answers; `BRIEF.md` has the
round-2 instructions. `process.py` treats `S*` results like `R*` retries (an
unsuccessful retry keeps an earlier found result) and ignores non-US `S*` rows.
`tools/spec-round2.json` holds the verdicts researched by hand
(`tools/build.py` turns it into `results/`). Result: 30 brands found, 63 no
usable logo, 4 unidentifiable, 1 not a linear channel.

## Replay harness

`simulate.py` and `regress.py` replay the app's own guide-artwork matcher
(`LiveTVGuideMatcher.channelIcons`, FeatureLiveTVCore) on the live guide and on
the live guide with `deploy-plan.json` applied. `cycle.sh` is CLEAN when no row
loses its guide icon. Build it once:

1. `mkdir -p ref/harness && cd <Plozz checkout> && git archive <ref> Sources/CoreModels Sources/CoreNetworking Sources/MetadataKit Sources/FeatureLiveTVCore | tar -x -C <this dir>/ref/harness`
2. Copy `harness/buildlibs.sh`, `harness/replay.swift` into `ref/harness`, `harness/BundleModule.swift` into `ref/harness/shim/`, and `Sources/FeatureLiveTVCore/Resources/*.json` into `ref/harness/res.bundle/`.
3. `ref/harness/buildlibs.sh`, then compile `replay.swift` against `mod/*.a` (`swiftc ... -I mod replay.swift mod/lib*.a -o replay`). A cold build takes 15-60 min.
4. Put `a-rows.json` (`[[id, name, [groups]]]` for the provider lineup), `guide-live.json`
   (`{"names":{station:[names]},"icons":{station:url}}`) and `sizes.json` (PNG sizes) in `ref/harness/data`.

This measures guide-icon matching only. It does not model the app's other logo
sources (bundled iptv-org logos, curated brands, TMDB, Wikidata), so it shows
that no row loses a guide icon, not total coverage.
