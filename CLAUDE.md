# Sprig film (HyperFrames)

## Generated files

`index.html` and the scenes in `compositions/` are written by `build.py`. Edit timings, lines and captions
there and re-run `python3 build.py`; hand edits to the generated HTML are lost on the next build.

## Skills

Load the `hyperframes` skill before writing or changing compositions. Before changing how footage or images
look or reveal, read `media-use` and its `references/media-treatments.md`; use its treatments rather than
improvised CSS or SVG filters.

## Preview

Use `npx hyperframes preview --background` for a Studio preview, check it with `preview --status`, and stop
it with `preview --stop` after review. A backgrounded `npm run dev` dies with the session and leaves the
browser at `ERR_CONNECTION_TIMED_OUT`.

If the project was opened in the HyperFrames desktop app, run `npx hyperframes catch-up` before the next change:
it lists what was asked there and which files changed.

## CLI pin

The scripts pin an exact `hyperframes` version so old renders stay identical. To move up, run
`npx hyperframes@latest upgrade --project . --check`, then without `--check`. Run the upgrade unpinned.

## Docs

Use `npx hyperframes docs <topic>` offline. For the full docs, start from
https://hyperframes.heygen.com/llms.txt rather than guessing URLs.

## Verify

After changing a composition, run `npm run check` and fix the errors. Then look at the edited moments with
`npx hyperframes snapshot --at <seconds>`: a passing check does not show how it looks.

## Framework rules

1. Every timed element needs `data-start` and a duration. `data-track-index` is only a Studio lane.
2. Give timed visual elements `class="clip"`; the shared `.clip` CSS gives a scene its full-frame box.
3. Register one paused root timeline per composition on `window.__timelines["<id>"]`. Child scene timelines
   added to it must not be paused, or they do not advance when the root is seeked.
4. A video with sound keeps it on the `<video>` (`data-has-audio="true"`, no `muted`). Music, voiceover and
   detached audio go in a separate `<audio>`. Silent footage is `muted`.
5. Sub-compositions use `data-composition-src="compositions/file.html"`.
6. Logic must be deterministic: no `Date.now()`, `Math.random()` or network fetches.
