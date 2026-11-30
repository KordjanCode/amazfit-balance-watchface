# Ember Hybrid – a watchface for Amazfit Balance

A hybrid analog/digital Zepp OS watchface for the Amazfit Balance (480×480).
Black AMOLED background with a single orange accent.

| Normal | Always-on display |
| :---: | :---: |
| ![Watchface preview](preview.png) | ![Always-on preview](preview_aod.png) |

## Features

- Classic faceted hands with sharp lance tips
- Second hand that sweeps smoothly, like an automatic movement
- Arabic numerals at 12, 3, 6 and 9
- Digital time, weekday and date
- Current weather icon and temperature
- Calories burned, with a progress ring towards the daily goal
- Battery level, with a progress ring
- A separate low-power layout for the always-on display (about 4% lit pixels)

Weekday abbreviations are in Polish (PON, WT, ŚR, CZW, PT, SOB, NDZ). To change
them, edit the `names` list in `tools/generate_assets.py` and regenerate.

> The previews above are composed from the same images and positions the
> watchface code uses. The watchface has not been verified in the Zepp OS
> simulator.

## Install on the watch

Requires Node.js. Install the dependencies first:

```bash
npm install
```

1. In the Zepp app, enable Developer Mode: **Profile → Settings → About**, then
   tap the Zepp logo 7 times.
2. Log in with your Zepp account and generate a QR code:

   ```bash
   npx zeus login
   npx zeus preview
   ```

3. In the Zepp app, open **Profile → Amazfit Balance → Developer Mode → Scan**
   and scan the QR code from the terminal. The watchface installs on the watch.

## Customise

Every image and every element position comes from a single script (requires
Python 3 and Pillow):

```bash
python3 tools/generate_assets.py
```

Colours, sizes and layout are set at the top of `tools/generate_assets.py`.
The script writes the images to `assets/balance/images`, the positions to
`watchface/layout.js`, and the previews to `preview.png` and `preview_aod.png`.
Then rebuild with `npx zeus build`; the package lands in `dist/`.

The second hand is redrawn 20 times per second while the watchface is visible.
To trade smoothness for battery life, change `SWEEP_INTERVAL_MS` at the top of
`watchface/index.js`.

## Project structure

- `app.json` – app configuration and the Balance device identifiers
- `watchface/index.js` – the watchface widgets
- `watchface/layout.js` – element positions (generated, do not edit by hand)
- `tools/generate_assets.py` – image, layout and preview generator
- `tools/fonts` – the Barlow Semi Condensed font

## Licence

The code and generated images are released under the [MIT License](LICENSE).

The Barlow Semi Condensed font in `tools/fonts` is © The Barlow Project Authors
and licensed under the SIL Open Font License 1.1; see
[`tools/fonts/OFL.txt`](tools/fonts/OFL.txt).
