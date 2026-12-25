# Above the Puddle - spec

Game 39, Dress-up category, DIY theme. Setting: a Kazakhstan
steppe power-plant town. Rumor: the plant director is coming for a
family photo, so four family members must be dressed right before
the bus leaves.

## Core rules

- Four family members, four garments on a rack. Tap a garment,
  then tap a person to dress them. Sorting garments to wearers
  and swapping them around is free.
- Each garment can be CUT only once. A cut removes 1 to 3 units
  of hem length, is irreversible, and the offcut becomes fabric.
  Undo (Z) never restores a cut garment.
- Sew fabric strips onto a garment to make its hem longer:
  +1 to +3 units total per garment, costing fabric.
- Win condition on SEND: every hem length lands in that person's
  window, long enough to cover against the steppe wind and short
  enough to clear the puddles on the walk. SEND for the photo
  before the bus timer runs out.
- 12 levels plus endless waves. In endless mode, 3 fails end
  the run.
- 6 rotating missions: no cuts, no sewing, fabric left, few
  alterations, exact hems, small offcuts.
- Stars per level and saved progress in a local save file.
- Keys: P or Esc pause, M mute, Z undo, R reset, Enter send.
  Mouse and touch also work.
- Art: original PIL code-drawn art. Audio: synthesized music and
  sound. No AI-generated assets, no external links, English only.
- Engine: Defold 1.14.0, HTML5 `wasm-web`, 1136x640.
- Verification state is exposed through document.title.
  Placeholder format: `ATP|screen=|level=|...` (the coordinator
  will finalize the exact fields).

## GameDistribution

- gd-defold SDK vendored in `gamedistribution/`;
  `[gamedistribution] game_id = PLACEHOLDER` until the portal
  entry exists. Portal session expired; owner sign-in pending.
  Replace with the HEX Game ID from the portal Upload tab, never
  the numeric entry number, then rebuild and re-verify.
- Ads: pre-roll on the first Play tap, interstitial on Next.
  SDK_GAME_PAUSE pauses and mutes the game; SDK_GAME_START and
  CONTENT_RESUME_REQUESTED resume it. SDK_ERROR, AD_ERROR and
  AD_SDK_CANCELED resume the game if an ad paused it.
- Genre Dress-up, Sub Type Javascript, Language English, all
  five Age Groups, Intended Target Audience Male and Female,
  HTTPS Ready checked. Weekly submission limit is 2.
- Pack: `tools/pack_gd_upload.py` writes listing copy and
  `AboveThePuddle-gd-upload.zip` (index.html at zip root,
  testzip clean) into `dist/gd-upload/`;
  `tools/make_thumbnails.py` builds the five thumbnails from
  `verify/11-thumb-source.png`. Zero em dashes and zero en
  dashes in all copy and docs, scan-asserted by the pack script.
