# govee-show

Music-synced light shows for Govee H6008 bulbs, written in Python. Three bulbs around your chair run over Bluetooth while your monitor plays full-screen visuals, all on the same clock as the song.

| | |
|---|---|
| ![Countdown](docs/countdown.jpg) | ![Liftoff](docs/liftoff.jpg) |
| ![Laser tunnel](docs/tunnel.jpg) | ![Laser show](docs/lasers.jpg) |

> **Flashing lights:** the shows use bright, fast-changing light on the bulbs and the screen. Don't run them around anyone with photosensitive epilepsy.

## The shows

| Show | Start it | Length | What it is |
|---|---|---|---|
| **Intro** | `RUN_INTRO.py` | 1:07 | A concert opener. Breakers slam on, NASA counts down, a rocket lifts off, and it drops into a laser show over the moon. The soundtrack is included. |
| **Runaway** | `RUN_SHOW.py` | 4:11 | A Vice City sunset show for "Run Away With Me" by Carly Rae Jepsen. The song isn't included, so [add your own copy](#adding-the-songs). |
| **Prayer** | `RUN_PRAYER.py` | 4:04 | An arena rock show for "Livin' On A Prayer" by Bon Jovi. It opens as a black-and-white film and bursts into color at the first chorus. The song isn't included, so [add your own copy](#adding-the-songs). |

## What you need

- Windows 10 or 11 with Bluetooth. It hasn't been tried on Mac or Linux.
- Python 3.13. That's the version it was built on.
- Three Govee **H6008** bulbs, placed left, right and behind you. Other models may use different Bluetooth commands.
- Chrome or Edge for the visuals. The lights and music work without them.

## Setup

1. Get the code and install the packages:

   ```powershell
   git clone https://github.com/eva-akselrad/govee-show.git
   cd govee-show
   py -3.13 -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

2. **Close the Govee app on your phone.** A bulb only talks to one device at a time.

3. Double-click `RUN_CALIBRATE.py`. It finds your bulbs and lights them one at a time. For each one, press **L**, **B** or **R** for left, behind or right, or **S** to skip a bulb that isn't part of the show. At the end it shows left in red, behind in green and right in blue, and saves when you press **Y**.

4. Optional: open `bulbs.json` and change `home`, the look your bulbs return to after a show. It's a color, its temperature in kelvin, and a brightness from 1 to 100. It starts as a warm white.

Run `RUN_CALIBRATE.py` again whenever you move a bulb, replace one, or the sides look swapped. Your `home` look is kept, and pressing **Esc** leaves everything as it was.

`bulbs.json` is ignored by git, so your addresses stay on your computer.

## Running a show

Double-click `RUN_INTRO.py`, `RUN_SHOW.py` or `RUN_PRAYER.py`. Press **Esc** in the visuals to stop, or Ctrl+C in the console. Your bulbs go back to their `home` look either way.

You can also run them from a terminal with options:

```powershell
python RUN_INTRO.py --mute --start 25
```

| Option | What it does |
|---|---|
| `--start SEC`, `--end SEC` | Play only part of the show |
| `--lead SEC` | Send light changes this early. The default is 0.15. Raise it if the lights look late. |
| `--mute` | Run without sound |
| `--no-screen` | Lights and music only |

To see the visuals without any bulbs, run this and open `http://127.0.0.1:8119/?at=30`. Change the number to freeze any second of the show.

```powershell
.venv\Scripts\python screen.py intro
```

### Adding the songs

**Runaway:** save your own copy as `songs/runaway.wav`. The timing was made for a version that is 251.2 seconds long, with its first beat at 0.384 seconds. If yours starts at a different point, change `T0` in `runaway_show.py`.

**Prayer:** save your own copy as `songs/prayer.wav`. The drums should come in at 12.65 seconds. The band's tempo drifts, so the time of every beat is stored in `songs/prayer.json`. If your copy starts earlier or later, shift all of those times by the difference.

## How it works

```
*_show.py  (colors, written in beats)
     |
  play.py  (starts the song, sends each change on time)
     |-- link.py    Bluetooth, one connection per bulb
     '-- screen.py  local web page: the show's own visuals
```

- **The sound card is the clock.** `play.py` works out when the first sample reaches the speakers, and times everything from there.
- **Lights are sent early.** A bulb takes roughly a tenth of a second to confirm a color, so changes go out 0.15 seconds ahead of the beat.
- **Late colors get skipped.** If a bulb falls behind, only the newest color is kept, so it never drifts away from the music.
- **Connections fix themselves.** A dropped bulb is found again, reconnected and set to the right color.
- **The visuals follow the bulbs.** The page gets the same list of light changes, so on-screen colors match the room.

In a full muted run of the intro, all 342 light changes were confirmed with no dropped connections. The visuals ran at about 144 frames a second on an RTX 4070.

### H6008 Bluetooth notes

These were worked out by testing three bulbs, so treat them as notes and not an official spec.

Every command is 20 bytes. The last byte is the XOR of the first 19, and unused bytes are zero.

| Command | Bytes |
|---|---|
| Power | `33 01` then `01` or `00` |
| Brightness | `33 04` then 1 to 100 |
| Color | `33 05 0D` then R G B |
| Ask for the current state | `AA` then `01`, `04` or `05` |

- Write to `00010203-0405-0607-0809-0a0b0c0d2b11`. Replies arrive on the one ending in `2b10`.
- Wait for the reply to each command before you send the next. Flooding the bulbs made them disconnect.
- An idle bulb hung up after 8.7 seconds, so `link.py` checks in every 2 seconds.
- The bulbs fade between colors and don't snap, so very fast strobing turns to mush.
- Govee's Wi-Fi LAN control didn't work on these bulbs. The app showed no switch for it, and they ignored the commands.

## Making your own show

1. Put a WAV file in `songs/`, and find its tempo and the time of its first beat.
2. Copy `intro_show.py` to `yourname_show.py`. Set `SONG`, `T0` (first beat, in seconds), `PERIOD` (60 divided by the tempo), `SECTIONS` and your light changes.
3. Set `PAGE` to the visuals you want. `intro.html`, `prayer.html` and `screen.html` are each drawn for one song, so copy one and edit it.
4. Run `.venv\Scripts\python play.py --show yourname`.

If the song wasn't played to a click, one tempo won't stay in time. `prayer_show.py` shows how to use a list of beat times instead.

Leave at least 0.15 seconds between changes on the same bulb. The shows here stay at 0.25 or slower, which looks better with the fade.

To remix the intro's soundtrack, edit `mix_intro.py` and run it from a Python that has `numpy`, `scipy`, `librosa` and `soundfile`.

## Files

| File | What it's for |
|---|---|
| `play.py` | Runs a show |
| `intro_show.py`, `runaway_show.py`, `prayer_show.py` | The light changes for each show |
| `intro.html`, `screen.html`, `prayer.html` | The visuals for each show |
| `screen.py` | Serves the visuals and opens the full-screen window |
| `link.py` | Keeps one bulb connected |
| `bulb.py` | Bluetooth commands and your bulb settings |
| `calibrate.py` | Asks where each bulb is and saves it. `RUN_CALIBRATE.py` starts it. |
| `restore.py` | Puts the bulbs back to their `home` look |
| `mix_intro.py` | Builds `songs/intro.wav` |
| `preview.py` | Draws the Runaway light changes as a picture |
| `ble_*.py`, `lan_check.py`, `look_test.py`, `song_test.py` | Tests used to learn what the bulbs can do |

## If something goes wrong

- **"Couldn't connect":** close the Govee app on every phone, check the bulbs have power, then try again.
- **Left, right or behind are mixed up:** run `RUN_CALIBRATE.py`.
- **Lights look late or early:** raise or lower `--lead`.
- **Lights stuck on a show color:** run `restore.py`.
- **No visuals:** install Chrome or Edge in its normal location.

## Credits

The intro uses "Rocket" by Kevin MacLeod (CC BY 4.0), NASA launch audio, and CC0 effects from OpenGameArt. Details are in [CREDITS.md](CREDITS.md). If you share a video of the intro, credit Kevin MacLeod.

This is a fan project. It isn't connected to Govee, NASA, Rockstar Games, Carly Rae Jepsen or Bon Jovi.
