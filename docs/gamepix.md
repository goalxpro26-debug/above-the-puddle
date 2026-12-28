# Above the Puddle - GamePix conversion notes

GamePix build: `dist/html5/Above the Puddle/` + upload pack
`dist/gpx-upload/` (zip 5,066,016 bytes, cover 1360x850, icon
256x256, description/instructions/tags). GamePix SDK v3, manual
lifecycle. Above the Puddle has NO GameDistribution portal
entry yet (game_id was PLACEHOLDER; the GD pack in
`dist/gd-upload/` is ready but unlisted and was NOT touched in
this conversion, md5-verified before/after), so the GD lane
for this game is just the local pack. Converted Dec 27, 2026
(owner standing authorization Dec 27: submit every future
factory game automatically; this conversion covers
verify/pack/push, dashboard submission is the parent step).
Repo goalxpro26-debug/above-the-puddle already existed public
with the v1.0.0 factory commit; conversion committed on top.

## What the conversion changed (GamePix SDK v3, no native extension)

- `main/gpx.lua` + `tools/inject_gamepix.py`: copied verbatim
  from Crank Before Rain (includes the Player sound toggle
  handlers below). Pure-Lua bridge over `html5.run`
  (`pcall(require, "html5")`, so the game runs fully without
  the SDK). `loaded()` (once: `lifecycle.loading(100)` +
  `loaded()`, sets `window.__gpx_loaded_called=1`),
  `game_start()` (once, sets `window.__gpx_started=1`),
  `show_interstitial()` (fire-and-forget
  `GamePix.ads.interstitial()`), `happy_moment(kind)` /
  `sad_moment(kind)`, `poll_paused()` (true when
  `__gpx_paused` or `__gpx_hidden` is 1), `poll_sound_off()`,
  `sdk_present()`. All calls guarded.
- `main/game.script`: GD listener block (`gd.init` with the
  SDK_GAME_PAUSE / SDK_GAME_START callbacks) removed; new
  `update()` polls `gpx.poll_paused()` and
  `gpx.poll_sound_off()` once per frame and applies
  transitions, posting `ad_pause` / `ad_resume` /
  `set_player_mute` to the GUI; `gpx.show_interstitial()` for
  the pre-roll on first Play (or first Endless) tap and on
  Next Level / endless NEXT; `gpx.loaded()` in `show_title`
  (once-only guard inside); `gpx.game_start()` in
  `start_level`; `happy_moment("level_complete")` on
  `ui_level_won`; `sad_moment("game_over")` (endless) /
  `"level_failed"` (normal) on `ui_level_lost`. Audio mute
  is centralised in `apply_mute(self)`: saved mute OR ad
  pause OR user pause OR Player sound toggle; the player
  toggle never overwrites the saved preference and is not
  persisted.
- `main/gui.gui_script`: `ad_pause` / `ad_resume` handlers
  already existed (ad pause sets `self.paused` without the
  pause overlay, ad resume restores `user_paused`);
  `set_player_mute` handler added; the verify title string
  now carries `pmuted=`; `player_muted` initialised in
  `init`. Banner: the mission banner backing box was already
  tracked (`self.banner_node`) and deleted directly on timer
  expiry before the paused return; the banner text node is
  now tracked too (`self.banner_text` / `self.banner_bg`)
  and both are deleted directly on timer expiry, paused or
  not, so a pre-roll ad cannot leave a banner up (shot 03
  confirms no banner).
- `main/gd_ads.lua`: deleted (nothing references it after the
  game.script edit).
- `game.project`: `gamedistribution` removed from
  `[library] include_dirs` (now `audio,tweener,ludobits`) and
  the `[gamedistribution] game_id = PLACEHOLDER` section
  removed.
- `gamedistribution/` folder moved OUT of the project to
  sibling backup
  `~/workspace/defold/projects/above-the-puddle-gd-extension/`
  (Defold discovers extensions by scanning for
  `ext.manifest`; removing the game.project lines alone does
  NOT stop bob from using it). The backup holds the extension
  contents at its top level (`api/`, `ext.manifest`,
  `include/`, `lib/`, `manifests/`, `src/`).
- `tools/inject_gamepix.py`: post-processes the built
  `index.html`: inserts
  `window.GamePixConfig = { lifecycle: 'manual' }` + the SDK
  script (`https://integration.gamepix.com/sdk/v3/gamepix.sdk.js`)
  + glue JS as the first scripts in `<head>`; glue registers
  pause/resume handlers setting `window.__gpx_paused`, tracks
  visibility in `window.__gpx_hidden`, declares the soundOff /
  soundOn handlers (below), calls `lifecycle.loading(0)`;
  adds `body{touch-action:none}`; verifies SDK present and NO
  GameDistribution residue; idempotent. Run after every
  rebuild.
- Ads: pre-roll interstitial on first Play tap, interstitial
  on Next Level / endless NEXT (level complete). Pause during
  ads is automatic (SDK calls our pause handler before the
  ad, resume after); the game also mutes audio while paused.
  No rewarded ads (no reward flow in the game).

## Player sound toggle (soundOff / soundOn)

Same implementation as Crank Before Rain / Flue Season /
Inkweather (first shipped Dec 16, proven in the real Player):
the injected glue declares all three SDK v3 forms
(`GamePix.events.on('soundOff'/'soundOn', fn)`,
`GamePix.soundOff = fn` / `GamePix.soundOn = fn`,
`GamePix.on.soundOff` / `GamePix.on.soundOn`), handlers only
set `window.__gpx_sound_off` (1/0). Lua polls it via
`gpx.poll_sound_off()` in `update()` and applies it as a
player mute on top of the game's own mute (`apply_mute`): it
does not flip the game's SOUND label and is not persisted.
Verified headless both ways (pmuted 0->1->0, own mute
unchanged), no "not declared" warning, still declared after
reload (waited up to 30s).

## Vendored addons (kept intact, all pure Lua)

- `audio/` (insality/defold-audio): folder MUST stay named
  `audio/`; game sounds live in `sounds/`. Grouped music/SFX,
  fades: exercised in verify (mute toggles flip state in
  play; audio not auditioned headless, standing gap).
- `tweener/` (insality/defold-tweener): UI animations in
  the GUI: exercised by every level in verify/sweep.
- `ludobits/` (britzl): util in the GUI; folder untouched,
  still in `include_dirs`.

## Audits: save path, banner, colon functions

- Save: ALREADY correct before this conversion (newer game):
  `SAVE_FILE = sys.get_save_file("above-the-puddle",
  "above-the-puddle.save")` with `pcall(sys.load/sys.save)`.
  Proven across an actual page reload in verify: muted forced
  to 1, 5s IDBFS sync wait, IndexedDB keys `["/data/.Defold",
  "/data/.above-the-puddle",
  "/data/.above-the-puddle/above-the-puddle.save"]`, reload
  reads muted=1 and unlocked=12. No save fix was needed.
- Banner: backing box already tracked and deleted directly
  on timer expiry, paused or not; banner text now tracked
  and deleted with it (see gui.gui_script above).
- Colon-defined functions: NONE in `main/`
  (`grep 'function [A-Za-z_]*:' main/` empty).

## Build (canonical, proven Nov 24, 2026)

From the project dir:

```
~/workspace/defold/run-bob.sh --platform wasm-web --variant release --archive --bundle-output dist/html5 resolve build bundle
python3 tools/inject_gamepix.py "dist/html5/Above the Puddle"
```

No `--build-server` needed (no native extensions in the
GamePix build; the three vendored addons are pure Lua). The
`resolve build bundle` verbs are REQUIRED. Bundle dir is
`dist/html5/Above the Puddle/` (title with spaces); engine
name for manual load: `AbovethePuddle`.

## Verify: Chrome LNA lesson (Nov 24, 2026)

Headless Chrome blocks navigation to ANY loopback http origin
with `ERR_BLOCKED_BY_LOCAL_NETWORK_ACCESS_CHECKS`. The working
route is **file://**: load
`file:///.../dist/html5/Above%20the%20Puddle/index.html`
directly and call `EngineLoader.load("canvas",
"AbovethePuddle")` manually. The GamePix SDK script loads
from file:// (https CDN via the local CONNECT forwarder on
127.0.0.1:3129 started by the harness, injecting
Proxy-Authorization from env: the Rice at Closing proxy fix).
Harness: `verify/verify_gpx.js` (adapted from the GD
`verify.js` flow plus the GamePix checks: SDK load/API,
soundOff/soundOn declaration + toggle both ways,
loaded()/gameStart() flags, pre-roll on first PLAY,
level-complete and endless NEXT interstitials observed with
sawPause, no GD residue, save/load across reload with
IndexedDB key check). Screenshots + results in
`verify/gpx/`. Full 12-level sweep: `verify/sweep_levels.js`
(localhost server route, error filter updated to GamePix
noise, CONNECT forwarder started).

Verify run 1 (Dec 27, 2026, final build): **74/74 PASS**, no
flakes: GamePix SDK loads, lifecycle/ads/events API,
soundOff/soundOn declared in all forms and toggling pmuted
0->1->0 with own mute unchanged and no "not declared"
warning, loaded()/gameStart() from Lua, pre-roll +
level-complete (L1->L2) + endless NEXT interstitials pause
then resume with sawPause=true, no GD residue, no errors;
gameplay: how-to overlay, PHOTO/CUT refusals, manual
select/dress/swap/take-back/cut-once/sew/undo/reset/Z mirror
exact, P pause + RESUME, M mute both ways, HUD pause/mute,
autoplay wins L1 (700) and L12 (675) at exact bot score,
3 stars, mission met, NEXT LEVEL, MENU, locked L12 refused,
bus timer lose, TRY AGAIN, U unlock-all, endless wave 1
autoplay exact proof (725), pause/mute in endless, NEXT
wave 2, 3 failed waves end the run, NEW RUN, Enter on title,
save/load across reload (muted 1->1, unlocked 12->12,
IndexedDB `/data/.above-the-puddle/above-the-puddle.save`).
See `verify/gpx/results.json` + `verify/gpx-run1.log`.

Sweep run 1 (Dec 27, final build): **12/12 levels won by
autoplay at EXACT bot score, alt and fabric, all 3 stars,
all missions met, 0 errors**: L1 700, L2 875, L3 850, L4 625,
L5 725, L6 850, L7 625, L8 750, L9 825, L10 600, L11 800,
L12 675 (scores match the GD sweep exactly). See
`verify/sweep-gpx-run1.log`.

## Assets (all from real GamePix-build gameplay, verify/gpx/)

- Cover 1360x850 (`dist/gpx-upload/cover_1360x850.jpg`,
  176,538 bytes): shot 11 (L1 family panels, garment rack
  right, puddles below). Crop (0,40,1024,640) excluding the
  HUD bar; title low at 0.88, scale 0.62.
- Icon 256x256 (`dist/gpx-upload/icon_256x256.jpg`, 20,086
  bytes): same shot, crop (430,60,970,600), Dana/Arman +
  rack, two-line title at 0.86.
- Built with `~/workspace/defold/projects/tools/make_gpx_assets.py
  above-the-puddle` (scoped run; the above-the-puddle job
  was appended to the tool in this conversion). Both visually
  checked, title not clipped.

## Listing (GamePix dashboard)

- Title: Above the Puddle (16 chars, no colon; check not
  taken globally at submission; fallback "Above the Puddle
  Photo").
- Description: `dist/gpx-upload/description.txt` (378 chars,
  no em-dashes): reused verbatim from the GD listing copy.
  Instructions: `dist/gpx-upload/instructions.txt` (395
  chars): also reused verbatim from GD. Tags:
  `dist/gpx-upload/tags.txt`: casual (main), dress-up,
  arcade, brain. All from the proven GamePix vocabulary
  (dress-up is proven only as an extra tag, never main).
  The GD tags (matching, logic, thinking, relaxing,
  point-and-click) do not all exist on GamePix and were
  dropped.
- Orientation: Landscape (1136x640). Engine: HTML5-JS. SDK
  integration: checked. Desktop + Mobile friendly: both
  checked.
- "Allow Distribution": ON.
- REVIEW LOCK: submit only the verified final build.
- Owed preview tests: NONE specific to this game: every
  click-through was verified headless, all three
  interstitials were observed pausing then resuming, and the
  soundOff/soundOn handler path was invoked both ways. The
  dashboard preview still gets its normal play-test,
  including toggling the Player sound button. Headless gaps
  (standing, all factory games): real-browser / real-device
  input, the live GamePix Player ad fill, and audio audition
  (exercised headless, not heard) are not proven by the local
  SDK simulation.

## Re-enable GameDistribution (GD lane, do NOT do this for GamePix)

1. Copy the contents of
   `~/workspace/defold/projects/above-the-puddle-gd-extension/`
   back into the project as `gamedistribution/` (api/,
   ext.manifest, include/, lib/, manifests/, src/).
2. Restore `game.project`: `[library] include_dirs =
   gamedistribution,audio,tweener,ludobits` +
   `[gamedistribution] game_id = PLACEHOLDER` (no GD portal
   entry exists yet: get the real HEX ID from the portal
   Upload tab when one is created).
3. Restore `main/gd_ads.lua` and the GD listener block in
   `main/game.script` from the GD-era code (the GamePix edit
   replaced the `gd.init` block with the `update()` poll and
   deleted gd_ads.lua; gd_ads.lua content is in the GD-era
   source / sibling games of the same batch). The
   `apply_mute` centralisation and `player_muted` flag are
   GamePix-only; GD pause can reuse `apply_mute` with
   `ad_paused`. The banner text tracking is lane-neutral,
   keep it.
4. Rebuild with the extender reverse proxy + `--build-server
   http://127.0.0.1:8080` (GD extension needs the extender),
   verbs `resolve build bundle`, then re-zip into
   `dist/gd-upload/`.
5. The GamePix files (`main/gpx.lua`, injector,
   verify_gpx.js) stay in the repo unused by the GD build.
