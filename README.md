# Above the Puddle

Dress-up / DIY GameDistribution game (Game 39 of the factory queue).
Defold 1.14.0, HTML5 (`wasm-web`), 1136x640.

A rumor is going around a Kazakhstan steppe power-plant town: the
plant director is coming for a family photo. Four family members,
four garments on a rack, and a bus timer that will not wait. Tap a
garment, then tap who wears it; swaps are free. Each garment can be
cut only once (1 to 3 units, irreversible) and the offcut becomes
fabric. Sew fabric strips onto a garment to make its hem longer
(+1 to +3 units total per garment, costing fabric). Every hem must
land in that person's window: long enough to cover against the
steppe wind, short enough to clear the puddles on the walk. SEND
for the photo before the bus timer runs out. 12 levels plus endless
waves (3 fails end the run), 6 rotating missions, stars, saved
progress, pause and mute.

Keys: P or Esc pause, M mute, Z undo, R reset, Enter send. A cut
is irreversible, so undo never restores a cut garment.

## Layout

- `main/` - game code (controller, view, model, levels, GD ads
  wrapper, sound wrapper)
- `art/` - original PIL code-drawn art; no AI-generated assets
- `sounds/` - synthesized music and sound effects
- `tools/make_thumbnails.py` - GD thumbnails from
  `verify/11-thumb-source.png`
- `tools/pack_gd_upload.py` - GD listing copy plus upload zip
- `verify/` - verification screenshots and state checks; the game
  exposes state through document.title (placeholder format
  `ATP|screen=|level=|...`, to be finalized by the coordinator)
- `gamedistribution/` - vendored gd-defold SDK extension
- Progress is kept in a local save file.

## Build

```bash
cd ~/workspace/defold/projects/above-the-puddle
~/workspace/defold/run-bob.sh --platform wasm-web --variant release \
  --archive --bundle-output dist/html5 resolve build bundle
python3 tools/make_thumbnails.py
python3 tools/pack_gd_upload.py
```

The pack script writes copy into `dist/gd-upload/` and zips the
bundle directory containing `index.html` under `dist/html5` as
`dist/gd-upload/AboveThePuddle-gd-upload.zip` with `index.html` at
the zip root. If no bundle exists yet it writes and checks the copy,
then reports the missing bundle instead of failing with a traceback.

`game_id` is PLACEHOLDER until the portal entry exists. The portal
session is expired and owner sign-in is pending; see
`docs/gamedistribution.md`.
