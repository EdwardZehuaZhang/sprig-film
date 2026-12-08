<!-- ez-banner:start -->
<p align="center">
  <a href="https://edwardzehuazhang.com"><img src=".github/assets/banner.png" alt="Sprig Film, by Edward Zhang" width="100%"></a>
</p>
<!-- ez-banner:end -->

# Sprig: the 3 minute film

A HyperFrames project for the ID3108 Signs of Life presentation. Edward narrates live over it;
the film runs 2:43 and leaves room for a live opener. His lines and timecodes are in
`PRESENTER-SCRIPT.md`.

## What's in it

- **Captions:** his lines along the bottom so he can read along (the default `final` build).
  `SPRIG_MODE=live` drops them; `SPRIG_MODE=voiced` brings back the ElevenLabs voiceover.
- **Music:** a 30 s Lyria loop in `assets/music/bed.mp3`, repeated quietly under the film.
- **App shots** (S05 to S12): real recordings of the Sprig app in `assets/rec/`, made by the
  recording rig in `capture/`, which runs the app's own code offscreen on a staged desktop.
- **Generated shots** (Seedance 2.5, 480p, in `assets/gen/`): S01, S02 (with her real pinboard),
  the webcam reply in S09, the lid closing in S12 and her afternoon out in S13, made from photos
  of her real objects. The match day photo in S10 is generated too.
- **Graphics:** S03 (her six values and the Singapore figures), S04 (2056), S05 (her objects into
  every version of Sprig), S14 (her values filled back in, the one-line idea, the question) and
  S15 (the concept format end card).

## Change it

Edit `build.py` (timings, voice lines, captions, shot text) and run `python3 build.py`, then `npx hyperframes check` and `npx hyperframes render -o renders/sprig-final.mp4`.

Re-record an app shot:

```bash
cd capture && ../../sprig-desktop-pet/node_modules/.bin/electron record.cjs timer ../assets/rec/timer.mp4 75 1 11
```

Arguments: scenario (`desk`, `timer`, `done`, `camera`), output, maximum seconds, zoom (above 1 hides the desktop for a close-up), random seed.

<!-- ez-footer:start -->
---

<p align="center">
  <a href="https://edwardzehuazhang.com"><img src=".github/assets/footer.png" alt="Edward Zhang, built in Singapore" width="100%"></a>
</p>

<p align="center">
  <a href="https://edwardzehuazhang.com">Website</a> &nbsp;&middot;&nbsp;
  <a href="https://github.com/EdwardZehuaZhang">GitHub</a> &nbsp;&middot;&nbsp;
  <a href="https://www.kelin.studio">Kelin Studio</a>
</p>

<p align="center">
  <sub>Built by <a href="https://edwardzehuazhang.com">Edward Zhang</a> in Singapore.</sub>
</p>
<!-- ez-footer:end -->
