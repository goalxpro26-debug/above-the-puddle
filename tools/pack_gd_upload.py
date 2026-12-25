#!/usr/bin/env python3
"""Above the Puddle (Game 39) - GameDistribution pack.

Writes listing copy into dist/gd-upload/ and zips the HTML5
bundle as dist/gd-upload/AboveThePuddle-gd-upload.zip (index.html
at zip root, verified with testzip). Thumbnails come from
tools/make_thumbnails.py. Zero em dashes and zero en dashes in
all listing copy: asserted by scanning every file. If the HTML5
bundle has not been built yet, the copy is still written and
checked, then the missing bundle is reported without a traceback.
Usage: python3 tools/pack_gd_upload.py"""
import os
import sys
import zipfile

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(PROJ, "dist", "gd-upload")
ZIP_OUT = os.path.join(OUT_DIR, "AboveThePuddle-gd-upload.zip")

# Portal-verified predefined tags only; exactly five are used.
ALLOWED_TAGS = {
    "bubble", "arcade", "matching", "logic", "relaxing", "escape",
    "thinking", "roomescape", "point-and-click", "tiles", "jewels",
    "platform", "physics",
}
TAGS = ["matching", "logic", "thinking", "relaxing", "point-and-click"]

DESCRIPTION = (
    "Word is going around a Kazakhstan steppe power-plant town: "
    "the plant director is coming for a family photo, and four "
    "relatives must be ready before the bus leaves. Sort four "
    "garments to four wearers, cut a hem shorter only once, and "
    "sew the offcut onto another hem. Every length must cover "
    "against the steppe wind yet clear the puddles on the walk. "
    "12 levels plus endless waves."
)

DESCRIPTION_LONG = """Above the Puddle is a dress-up tailoring puzzle set in a Kazakhstan steppe power-plant town. A rumor is going around town: the plant director is coming for a family photo. Four family members, four garments on the rack, and one bus that will not wait. Get everyone dressed right and send them out for the photo before the bus timer runs out.

Tap a garment, then tap the person who should wear it. Sorting garments to wearers is free, and swaps cost nothing, so try every combination. The catch is the hems. Steppe wind demands coverage, but the walk to the photo crosses puddles, so a hem that hangs too low comes home soaked. Every garment length has to land inside its wearer window: long enough for the wind, short enough to clear the water.

Too long? Cut it. Each garment can be cut only once, by 1 to 3 units, and the cut cannot be undone, so measure twice. The offcut is not wasted: it becomes fabric. Too short? Sew fabric strips onto a garment to make its hem longer, up to 3 units in total per garment, paid for from your fabric. One family member's spare length is another one's rescue, and every unit you cut from one hem is a unit you might need on the next.

Twelve levels raise the stakes, with tighter windows and less room for a careless cut. Six rotating missions change how you play: make no cuts, do no sewing, finish with fabric left, keep alterations few, land exact hems, or keep offcuts small. Earn stars on every level, keep your saved progress, and when the family is ready, endless waves keep the photo days coming. Three fails end the run.

Features:
- 12 levels plus endless waves, with 3 fails ending a run
- Four family members and four garments to sort each round
- One irreversible cut per garment; the offcut becomes fabric
- Sew fabric strips to lengthen hems, up to 3 units per garment
- Every hem must beat the steppe wind and clear the puddles
- 6 rotating missions, star ratings and saved progress
- Original code-drawn art and synthesized music and sound
- Mouse, touch and keyboard controls

Cut once. Sew smart. Stay above the puddle."""

INSTRUCTIONS = (
    "Tap a garment, then tap who wears it; swaps are free. Each "
    "garment can be cut only once, by 1 to 3 units, and the "
    "offcut becomes fabric. Sew fabric strips to lengthen a hem "
    "by up to 3 units in total. Land every hem in its window: "
    "long enough for the steppe wind, short enough to clear the "
    "puddles. SEND for the photo before the bus timer ends. "
    "Keys: Z undo, R reset, Enter send, P pause, M mute."
)

ACTIVATION = """GameDistribution activation checklist for Above the Puddle
Title: Above the Puddle
Category: Dress-up
Genre: Dress-up
Sub Type: Javascript
Language: English
Age Group: all five Age Groups (select every age group)
Intended Target Audience: Male and Female
HTTPS Ready: checked
game_id: PLACEHOLDER in game.project [gamedistribution] - replace
  with the HEX Game ID from the portal Upload tab before upload,
  rebuild, and re-verify. Do NOT use the numeric entry number.
Description: see description.txt (200-500 chars)
Instructions: see instructions.txt (200-500 chars)
Tags (predefined only, verify each in the portal picker):
  matching, logic, thinking, relaxing, point-and-click
Thumbnails: thumb-512x384.jpg, thumb-512x512.jpg, thumb-200x120.jpg
  (plus thumb-1280x720.jpg and thumb-1280x550.jpg in same folder)
Upload: AboveThePuddle-gd-upload.zip (index.html at zip root)
Change Log v1.0.0: First release. 12 levels plus endless waves,
  garment sorting, one-time cuts, fabric sewing, 6 rotating
  missions, stars and saved progress.
Before Request Activation:
  1. SAVE on the Edit page before navigating to Assets.
  2. Check HTTPS Ready before the iframe preview.
  3. Watch a complete ad in the portal iframe player.
  4. Re-read Age Group and Intended Target Audience from the
     saved edit page (the portal silently drops them).
  5. Request Activation (Automatic review). Weekly limit is
     2 submissions; on refusal keep the game ready and retry
     after the reset.
"""


def copy_files():
    return {
        "description.txt": DESCRIPTION + "\n",
        "description-long.txt": DESCRIPTION_LONG + "\n",
        "instructions.txt": INSTRUCTIONS + "\n",
        "tags.txt": "\n".join(TAGS) + "\n",
        "activation.txt": ACTIVATION,
    }


def check_copy(files=None):
    """Assert copy rules; returns (description, instructions) lengths."""
    if files is None:
        files = copy_files()
    for name, text in files.items():
        assert "\u2014" not in text, "em dash in " + name
        assert "\u2013" not in text, "en dash in " + name
    assert 200 <= len(DESCRIPTION) <= 500, len(DESCRIPTION)
    assert 200 <= len(INSTRUCTIONS) <= 500, len(INSTRUCTIONS)
    assert len(TAGS) == 5, TAGS
    assert len(set(TAGS)) == 5, TAGS
    assert set(TAGS) <= ALLOWED_TAGS, TAGS
    return len(DESCRIPTION), len(INSTRUCTIONS)


def find_bundle_dir():
    """Shallowest directory under dist/html5 holding index.html."""
    base = os.path.join(PROJ, "dist", "html5")
    if not os.path.isdir(base):
        return None
    if os.path.isfile(os.path.join(base, "index.html")):
        return base
    found = []
    for root, dirs, names in os.walk(base):
        dirs.sort()
        if "index.html" in names:
            depth = os.path.relpath(root, base).count(os.sep)
            found.append((depth, root))
    if not found:
        return None
    found.sort()
    return found[0][1]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    files = copy_files()
    desc_len, inst_len = check_copy(files)
    for name, text in files.items():
        path = os.path.join(OUT_DIR, name)
        with open(path, "w") as f:
            f.write(text)
        print(name, len(text.strip()), "chars,",
              os.path.getsize(path), "bytes")
    print("description", desc_len, "chars; instructions", inst_len,
          "chars; tags", len(TAGS), TAGS)
    print("dash scan clean: zero em dashes, zero en dashes")

    bundle = find_bundle_dir()
    if bundle is None:
        print("no HTML5 bundle under dist/html5 yet; build first, "
              "then re-run to zip " + os.path.basename(ZIP_OUT),
              file=sys.stderr)
        return 1
    entries = []
    for root, _dirs, names in os.walk(bundle):
        for name in sorted(names):
            full = os.path.join(root, name)
            rel = os.path.relpath(full, bundle)
            entries.append((full, rel))
    entries.sort(key=lambda e: e[1])
    with zipfile.ZipFile(ZIP_OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for full, rel in entries:
            z.write(full, rel)
    with zipfile.ZipFile(ZIP_OUT) as z:
        bad = z.testzip()
        infos = z.infolist()
        names = z.namelist()
    assert bad is None, "zip corrupt at " + str(bad)
    assert "index.html" in names, "index.html not at zip root"
    print("bundle", bundle)
    print("zip", ZIP_OUT, os.path.getsize(ZIP_OUT), "bytes,",
          len(names), "entries, testzip clean, index.html at root")
    for info in infos:
        print("  ", info.filename, info.file_size, "bytes,",
              info.compress_size, "compressed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
