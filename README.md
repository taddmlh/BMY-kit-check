# BMY Kit Check

Tests drum SoundFonts (`.sf2`) for BMY Drummer, in the browser.

**Use it:** https://taddmlh.github.io/BMY-kit-check/ (on iPad or iPhone: Share › Add to Home Screen)

- **Patterns and fills**, with round robin on or off, and percussion played alongside the drums
- **Room, tone and punch**: a trial of simple effects for the built-in kits (room size, dry level, wet level, tone, punch)
- **Pads** for each variation, or cycle through them
- **Velocity curve** against BMY's target, `36 × log10(velocity / 127)` dB
- **Checks** against the BMY kit standard: note map, curve, matched variations, hat choke, tails

SoundFonts you open stay on your device. Nothing is uploaded.

## Files
- `index.html`: the app
- `sf2.js`: SoundFont reader, loudness maths and player
- `sw.js`: offline support
- `kit/crocell-3/`: the built-in kit (11 sounds, 32 notes, 192 recorded hits), one `.sf2` cut into 4 MB pieces. `cat kit/crocell-3/*.bin > crocell.sf2` joins them

There is no build step. For each release, raise the version in **both** `version.json` and `index.html` (`VERSION`), then push to `main`. GitHub Pages updates in a few minutes, and the app's Update button lights up.

## Credits
The Crocell drums are made from **CrocellKit by DrumGizmo** ([drumgizmo.org](https://drumgizmo.org)), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Modified: mixed, level-matched and trimmed.

`kit/standard-1/`, `kit/jazz-1/`, `kit/brush-1/`, `kit/tr-1/` (808/909) and `kit/percussion-4/` (61 General MIDI sounds) are made from **GeneralUser GS by S. Christian Collins**. Modified: level-matched and trimmed, with crafted variations.

`kit/trap-5/` (trap drums and trap percussion) is original: computed from sine waves, square waves and noise by `tools/trap.py`.

`kit/studio-2/` (Studio, an acoustic-style kit) is original: calculated by the physical simulations in `tools/studio/` (drum heads, shells, snare wires, cymbal plates). No recordings are used. Its tone balance was set against measurements of real kits (`targets.pkl`: numbers, not audio).

`kit/drs-4/` is made from **DRSKit by DrumGizmo and DRSDrums**, and `kit/muldjord-2/` from **MuldjordKit3 by Lars Muldjord / DrumGizmo** (with a side stick from DRSKit), both licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Modified: mixed, level-matched and trimmed, some variations crafted, and rimshots made from the snare and rim recordings.

## Shared level
Every kit plays the same rock beat at the same perceived loudness, 8 dB under GeneralUser GS Standard 1, so nothing needs limiting. Percussion sits 8 dB under GeneralUser's percussion. An app adds +8 dB once, for all of them. `tools/level.py` and `tools/loud.py` set the levels. Older `kit/` folders stay for people still on an older version.
