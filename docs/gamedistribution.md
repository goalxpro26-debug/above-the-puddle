# Above the Puddle - GameDistribution notes

- Category/Genre: Dress-up. Sub Type: Javascript. Language:
  English. Age Group: all five Age Groups (select every age
  group). Intended Target Audience: Male and Female. HTTPS
  Ready: checked.
- `[gamedistribution] game_id = PLACEHOLDER` - no portal entry
  yet. The portal session is expired and owner sign-in is
  pending. Replace with the HEX Game ID from the portal Upload
  tab, rebuild, and re-verify before upload. Never use the
  numeric entry number.
- SDK: vendored gd-defold extension in `gamedistribution/`.
  Pre-roll on the first Play tap (immediate user input),
  interstitial on Next. SDK_GAME_PAUSE pauses and mutes the
  game; SDK_GAME_START and CONTENT_RESUME_REQUESTED resume it;
  SDK_ERROR, AD_ERROR and AD_SDK_CANCELED resume the game if an
  ad paused it.
- Engine/build: Defold 1.14.0, HTML5 `wasm-web`, 1136x640.
  Original PIL code-drawn art and synthesized audio; no
  AI-generated assets. Progress is kept in a local save file.
  Verification state goes through document.title, placeholder
  format `ATP|screen=|level=|...` (coordinator to finalize).
- Pack: `tools/pack_gd_upload.py` writes `dist/gd-upload/` with
  description.txt (378 chars), description-long.txt,
  instructions.txt (395 chars), tags.txt (matching, logic,
  thinking, relaxing, point-and-click; exactly 5, all from the
  portal-verified predefined list), activation.txt (Change Log
  v1.0.0 included) and AboveThePuddle-gd-upload.zip (index.html
  at zip root, testzip clean). It finds the bundle directory
  containing index.html under `dist/html5`; with no bundle yet
  it still writes and checks the copy, then reports the missing
  bundle. Zero em dashes and zero en dashes in all copy,
  asserted by scanning in the pack script.
- Thumbnails: `tools/make_thumbnails.py` builds thumb-512x384,
  thumb-512x512, thumb-1280x720 (bold outlined ABOVE THE PUDDLE
  title), thumb-1280x550 (no title) and thumb-200x120 (gameplay
  crop only, no text, logo or buttons) as JPGs in
  `dist/gd-upload/`, from `verify/11-thumb-source.png`, with
  exact-aspect crops and no squeezing.
- Activation order: SAVE on the Edit page before navigating to
  Assets; check HTTPS Ready; watch a complete ad in the portal
  iframe player; re-read Age Group and Intended Target Audience
  from the saved edit page (the portal silently drops them);
  then Request Activation. Weekly limit is 2 submissions; on
  refusal keep the game ready and retry after the reset.
- Still owed (owner/portal): sign-in, entry creation, real HEX
  game_id, rebuild, upload, iframe preview, full ad watch,
  Request Activation.
