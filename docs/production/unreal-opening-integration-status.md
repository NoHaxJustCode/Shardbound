# Opening integration and quality gate — 2027-01-01

Status: **rebased source staged, not runtime-verified**. Main base `e38c0d78d78370364540ff791dc3ac17e354ea25` includes PR 61, the wild world and gear work. D045 opening order; D046 Unreal-only. Two choices remain a preview, not a change to the eight-protagonist rule. No new canon accepted.

## Deliverables
- Optional original MP4 prologue and chosen-hero clip, existing camera/caption fallback and explicit 1/2 identity choice. The scene cannot move/attack until the chosen hero reveal finishes, fails, or is skipped. Game music starts after hero reveal so it does not obscure the narrator.
- Distinct exploratory greybox arrival south of the tutorial village, open entry arch, walkable plaza, bounded streets. The previous eastern footprint overlapped the new wild hills, woods and skyline. The new pad is centred at (0, -14500, 0) cm; reserve/flatten only for opening launch mode; do not change normal sandbox.
- Existing main gear, bag/menu gating, trial walking AI smoke fix and camera aspect constraint fix preserved. Vault/Lunge same-frame direction work is deferred to a separate combat branch because current hero/gear code changed. No changes to gear or loot contracts.
- Explicit packaging allowlist for three loose Non-UFS MP4s; missing clips still permit fallback. Staging utility validates container shape and hashes, without replacing files.
- New owner feedback: cinematic 30 fps, native 1080p minimum/1440p preferred, original stylized art with realistic material quality. Separate art, cinematic and renderer tasks; the arrival geometry is a provisional layout, not a final city or art target.

## Verification executed
- All 26 merge baseline files matched GitHub blob IDs. Full build project source materialized against same commit; all 50 fetched source/config/project files matched their GitHub blob IDs before overlay.
- Two isolated C++ translation units compiled against installed UE5.9 (Media and MediaTests; MSVC 14.44.35207, existing response/PCH). Direct compilation is not UBT/UHT/link or runtime. Remaining rebased integration requires latest generated headers and full build. An isolated UE5.9 Build.bat attempt waited on an existing build; only our waiting process was cancelled, without a compile or link result.
- 17 Python tests passed (media stage 7, opening-log verifier 10), using synthetic MP4 box fixtures, not playable movies.
- Standard opening smoke verifier now requires physical arrival, walk through arch into plaza, and same-frame backward dodge after arrival (16 checks per hero). Older 13-check placeholder logs fail. Strict media mode separately requires at least 1080p texture submission and natural end for exact prologue and selected hero, rejects missing/fallback/skipped/other hero/duplicate evidence.
- Required next: full UE5.9 build/automation; default 68-check sandbox smoke; both opening routes with skip/watch, with and without optional clips; strict media check in actual Windows build; confirm 30 fps CFR file metadata with ffprobe; manual synchronized voice/captions, pause/retry, visible frame timing, native resolution and arrival screenshot checks. Compare staged and packaged movie hashes. Final narrative/art/playfeel approval remains owner-only.

No claim of complete cinematic or final city until actual assets, playback, and runtime evidence exist. Keep Godot archived.
