# Channel artwork research brief (one batch)

IMPORTANT EXECUTION RULES: run every command in the foreground and wait for its output (no
background jobs, no `&`, no async tasks). Do NOT end your turn with a progress update. You are
finished only when `ROOT/results/NN.json` exists, contains one entry per input brand, and passes
`python3 -m json.tool`. Write partial results to that file as you go (rewrite it after every few
brands) so work is never lost. Do not delegate or spawn agents.

Root: the directory containing this BRIEF (call it ROOT). Work ONLY inside ROOT.
Never read/write `~/dev/Plozz` or any `~/dev/git/wt/Plozz/*` path. Never ssh anywhere. No installs.

Goal: for every brand in `ROOT/batches/NN.json`, find the real TV channel it is and a high-quality
logo for it. These are IPTV provider rows for Canada (CA) and the USA (US) that
currently show no artwork. Your logo will be served from our local iptv-org EPG guide as the
channel `<icon>`. Be exhaustive: try several sources before giving up.

## Inputs per brand
- `rowNames`: the provider's raw row names (prefixes like `CA:`, `US|`, `CA EN:`, suffixes like
  `HD`, `4K`, `ᴿᴬᵂ`, `(c)` are noise). `country` is the provider's region; note `CA| CALIFORNIA`
  groups are US, and US rows can carry Canadian channels.
- `providerGroups`, `providerHints` (`epg:<id>` = provider EPG id; iptv-org ids).
- `guideStationCandidates`: stations already in our guide (`ROOT/ref/guide-channels.json`,
  4281 stations: id -> display names + icon). `iptvOrgCandidates`: iptv-org database entries
  (`ROOT/ref/api_channels.json`, `api_logos.json`, `api_feeds.json`). These are fuzzy hints;
  grep those files yourself for better matches (call signs, alt names, parent network).

## Logo sources, in preference order
1. Wikimedia Commons original file (SVG preferred), via Wikidata P154 (logo image) or the
   Wikipedia infobox. Resolve to the original `https://upload.wikimedia.org/wikipedia/commons/...`
   URL (not `/thumb/`). APIs: `https://www.wikidata.org/w/api.php?action=wbsearchentities&search=...&language=en&format=json`,
   `https://www.wikidata.org/wiki/Special:EntityData/Q123.json`,
   `https://en.wikipedia.org/w/api.php?action=query&prop=pageimages|images&titles=...&format=json`,
   `https://commons.wikimedia.org/w/api.php?action=query&titles=File:X.svg&prop=imageinfo&iiprop=url|size&format=json`.
   French Wikipedia (fr.wikipedia.org) for Québec channels.
2. English/French Wikipedia local (non-free) logo files: `https://upload.wikimedia.org/wikipedia/en/...`.
3. iptv-org `api_logos.json` entries that are SVG or PNG with max(width,height) >= 512.
4. The channel's official website / press kit (direct SVG or large transparent PNG).
Use `curl -fsSL -A 'ChannelArtworkAudit/1.0 (https://github.com/moofone/database)'` and
`sleep 1` between Wikimedia requests. On HTTP 429 wait 30 s and retry.

## Rules
- The logo must be the CURRENT logo of that exact channel. A regional/time-zone feed
  (`DISNEY JR WEST`, `SPORTSNET ONTARIO`, `HBO 2 EAST`) uses its own feed logo if one exists, else the
  channel's main logo. A local affiliate (`FOX 22 HATTIESBURG MS`, `MY 13 LOS ANGELES (KCOP)`) uses
  that station's own logo if one exists (Wikipedia article of the call sign), else record the
  network logo with `confidence: "medium"` and say so in notes.
- Team channels (`WNBA LAS VEGAS ACES`, `TEXAS STARS`) are linear team-pass channels: use the team logo.
- Provider-made loops with no real channel brand (`24/7 BRUCE LEE MOVIES`, `24/7 CRIME MOVIES`,
  numbered `CINEMANIA ... 23`, show names) => verdict `not_a_linear_channel` with a reason.
  Event rows (`US (Flo 778) | [Hockey|...]`, `CFL 00ⓧ: A vs B`) => the carrying service/league
  brand (FloSports/FloHockey, CFL) with verdict `found`.
- Transparent background required for PNG (RGBA or tRNS). Avoid screenshots, JPEGs, logos on
  solid boxes unless that box IS the official logo.
- SIZE IS A HARD GATE: a PNG must be at least 702 px wide OR at least 248 px tall, otherwise it
  is useless (never drawn). Prefer SVG (any size). For Commons PNGs you may download a larger
  rendition only if the original is that large (never upscale). If no file that large exists,
  verdict `no_logo_found` with the best URL in notes.
- DISTINCT FEEDS: sister feeds (`BALLY SPORTS OHIO` vs `BALLY SPORTS CINCINNATI`, `ABC NEWS 2`)
  must not all reuse one generic network logo: find the feed's own logo (e.g. FanDuel Sports
  Network Ohio vs Cincinnati regional lockups on Commons/Wikipedia). If only the generic parent
  logo exists, still return it but set `confidence: "low"` and say `parent logo` in notes.
- Download the chosen file to `ROOT/staging/<brandID>.svg` or `.png`. Verify: `file` says SVG or
  PNG; for PNG `sips -g pixelWidth -g pixelHeight -g hasAlpha`; SVG must not contain `<script`,
  `<image`, `<foreignObject` or external hrefs. If it fails, pick another source.
- Do not invent URLs. Every `logoURL` must be the URL you actually downloaded.

## Output
Write `ROOT/results/NN.json` (same NN as the batch): a JSON array with one object per input brand,
in input order:
```json
{"brandID":"B0102","verdict":"found|not_a_linear_channel|no_logo_found|unidentifiable",
 "channelName":"Frissons TV","country":"CA","wikidataQID":"Q...|null",
 "guideStationID":"FrissonsTV.ca@SD|null","iptvOrgID":"FrissonsTV.ca|null",
 "logoURL":"https://upload.wikimedia.org/...svg|null","logoPage":"https://... evidence page|null",
 "stagedFile":"staging/B0102.svg|null","format":"SVG|PNG|null","width":0,"height":0,
 "confidence":"high|medium|low","notes":"short reason / sources tried"}
```
`guideStationID` only if a station in `ref/guide-channels.json` is exactly this channel/feed
(else null). Validate the file with `python3 -m json.tool ROOT/results/NN.json` before finishing.
Final answer: one line `NN found=X not_channel=Y no_logo=Z unidentifiable=W`.

## Retry batches (`R..`)
Items carry a `retry` object: the previous answer failed a gate (`not crisp WxH` = too small,
`unsafe svg` = contains embedded raster/script, `shared-logo` = same image used for 3+ different
channel names). Find a different, better file for the same channel: an SVG (Commons, Wikipedia
`File:` pages of older/newer versions, the official site's header SVG, brand press kit) or a PNG
>= 702 px wide or >= 248 px tall. For `shared-logo` find the feed-specific lockup. If nothing
qualifying exists after a real search, verdict `no_logo_found` and list what you checked in notes.

## Round 2 batches (`S..`)
Items carry a `round2` object: an earlier researcher already tried this brand and ended with
`status` (`no_logo_found`, `unidentifiable`, or `invalid` = their file failed a gate; `gateReason`
says which, e.g. `not crisp 95x90`, `unsafe svg`, `no transparency`). `previousAnswers` lists what
they returned. Do NOT just repeat their search; go deeper:
- Identify the channel properly first (call signs, owner, parent network, provider group, iptv-org
  `api_channels.json` alt names, `ref/guide-channels.json`). For `unidentifiable`, explain what
  the row most likely is; if it is a provider-made loop/event/show, use `not_a_linear_channel`.
- Search Wikimedia Commons directly (`list=search&srnamespace=6`, category pages of the network,
  older/newer logo versions), Wikidata P154 of the channel AND of its owner/parent where the
  channel uses the parent's lockup, en/fr/es Wikipedia infobox files, the official website's
  header/footer SVG (look in the HTML for `.svg` URLs and inline `<svg>`; an inline SVG copied
  into a file is fine), press/media kits, app-store/social pages only if they give a transparent
  PNG >= 702 px wide or >= 248 px tall.
- A gate failure is never fixed by upscaling or by adding transparency yourself. A clean
  wordmark SVG of the CURRENT logo from any reputable source is the best outcome.
- Spend real effort (aim for 5+ distinct sources per brand) before `no_logo_found`; list the
  sources you checked in `notes`.
