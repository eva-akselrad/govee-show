# Notes for coding agents

Music-synced light shows for three Govee H6008 bulbs over Bluetooth, plus full-screen visuals. Windows, Python 3.13. See `README.md` for setup and the Bluetooth protocol.

## Commands

Use the project's own Python: `.venv\Scripts\python`.

| Task | Command |
|---|---|
| Look at visuals, no bulbs | `screen.py intro`, `runaway` or `prayer`, then open `http://127.0.0.1:8119/?at=SECONDS` |
| Run part of a show quietly | `play.py --show intro --mute --start 25 --end 35` |
| Lights only | add `--no-screen` |
| Assign bulbs to positions | `calibrate.py`. It needs the user at the keyboard to say where each lit bulb is. |
| Put the bulbs back | `restore.py` |
| Rebuild `songs/intro.wav` | `mix_intro.py`, with a Python that has scipy and librosa |

There is no automated test suite. `play.py` prints how many changes each bulb confirmed, dropped connections and frame rate. Use that as the check.

## Before you run anything

- `play.py` changes real lights in someone's room and takes over their monitor. Tell the user first, and use `--mute` unless they want sound.
- Always leave the bulbs restored. If a run is killed, run `restore.py`.
- Only one program can hold the bulbs. Don't run two bulb scripts at once. The phone's Govee app must be closed.

## Rules that are easy to break

- **Bluetooth:** wait for the bulb's reply before the next write, and keep `MIN_GAP` at 0.15 s or more. Faster writes disconnect the bulbs. Go through `Link` in `link.py`.
- **Idle bulbs hang up** after about 9 s. Keep the 2 s keepalive.
- **Scan again before every reconnect.** Don't reuse an old device object.
- **`sounddevice` must be imported and used only on `audio_thread`** in `play.py`. Importing it on the main thread breaks Bluetooth callbacks on Windows.
- **Visuals depend only on song time.** Don't build up state between frames, or `?at=` and syncing break.
- **File paths** come from `Path(__file__).parent`, because the launchers are double-clicked.

## Show modules

`NAME_show.py` provides `SONG`, `T0` (time of beat 0), `PERIOD` (seconds per beat), `SECTIONS` as `[(beat, name)]`, `timeline()` returning sorted `[(seconds, bulb, (r, g, b))]`, and optionally `PAGE` (defaults to `screen.html`). `play.py` finds new shows by that filename.

For a song whose tempo drifts, also provide `BEATS` (seconds for each beat) and `when(beat)`, as `prayer_show.py` does. `END` optionally stops the show before the file does.

The bulbs fade between colors, so design with color, darkness and movement around the room, not strobing. Keep full-room flashing to about 2 a second.

If you change timing in `intro_show.py`, rebuild `songs/intro.wav`. `mix_intro.py` reads its timing from there, and some times in `intro.html` (`SLAM`, `GO`, and the beat numbers) must be changed by hand to match.

## Don't commit

- `bulbs.json`: the user's real bulb addresses. Use `bulbs.example.json` for examples.
- Home network addresses, API keys or `.env` files.
- Commercial music. `songs/runaway.wav` and `songs/prayer.wav` stay local. Any new audio needs a license that allows sharing, and a line in `CREDITS.md`.
