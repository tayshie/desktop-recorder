# Desktop Recorder

A tiny recorder that captures **what your speakers are playing** (loopback) and, at the
same time, your **microphone on a separate track** — then asks you to **Keep** or
**Delete** each time you stop.

Runs on **Windows 10/11**, **Linux** (PulseAudio/PipeWire) and **macOS** (with BlackHole).

<img src="docs/window.png" width="400" alt="Desktop Recorder window">

<img src="docs/dialog.png" width="400" alt="Keep or delete dialog">

- Start / stop from any app with **Ctrl+Alt+R**
- System audio and mic land in **two separate WAV files** (different sample rates are kept as-is, no resampling)
- Save or throw away the take immediately after stopping (Delete = Recycle Bin / Trash, recoverable)
- Live level meters, crash-safe WAV headers, dark always-on-top mini window
- No ffmpeg, no background service, ~1 file of Python

## Install a prebuilt binary

Native binaries are built by GitHub Actions for every release:

| Platform | Download | Notes |
|---|---|---|
| Windows x64 | `DesktopRecorder-windows-x64.zip` | unzip, run `DesktopRecorder.exe` |
| Linux x64 | `DesktopRecorder-linux-x64.zip` | `chmod +x DesktopRecorder`, needs PipeWire/PulseAudio |
| macOS (Apple Silicon) | `DesktopRecorder-macos-arm64.zip` | unsigned: `xattr -dr com.apple.quarantine "DesktopRecorder.app"` |
| macOS (Intel) | `DesktopRecorder-macos-x64.zip` | same quarantine note |

System-audio capture needs a loopback source:

- **Windows** — WASAPI loopback, built in.
- **Linux** — the monitor of your default sink (PipeWire/PulseAudio provides it; if it
  is missing, `pactl load-module module-null-sink` or set one up in `pavucontrol`).
- **macOS** — install [BlackHole](https://existential.audio/blackhole/) (or Loopback);
  the app picks it up automatically.

## Run from source

```
python -m pip install -r requirements.txt
python recorder.py            # or pythonw recorder.py on Windows
```

macOS/Linux additionally use `pynput` for the global hotkey (macOS asks for
Accessibility permission the first time) and `send2trash` for Delete.

## Build the binaries yourself

```bash
python -m pip install -r requirements.txt pyinstaller
python build.py --zip         # -> dist/DesktopRecorder-*.zip
```

PyInstaller cannot cross-compile, so run it on each OS. The workflow in
`.github/workflows/build.yml` does this for Windows, Linux and both macOS
architectures, uploading artifacts and attaching them to a release when you push a
`v*` tag:

```bash
git tag v1.0.0 && git push --tags
```


## Using it

| Action | How |
|---|---|
| Start / stop | `Ctrl+Alt+R` anywhere, or the big button |
| Source | `System + Mic (2 tracks)` · `System audio only` · `Microphone only` |
| Choose devices | ⚙ gear (or right-click → Devices…) |
| Change output folder | `Change…` in the footer |
| Always on top | `● On top` in the footer, or right-click menu |
| Open recordings | `▸ Open folder` |

When you stop, a dialog shows duration and file sizes with **▶ play** next to each track:

- **Keep** (Enter, or close the window) → `.part.wav` is renamed to `.wav`
- **Delete** (Esc) → files go to the **Recycle Bin**

Recordings default to `%USERPROFILE%\Music\Desktop Recordings`:

```
rec_2026-11-09_17-42-03_sys.wav     ← system / desktop audio
rec_2026-11-09_17-42-03_mic.wav     ← microphone
```

Both files start at the same moment; the sources are recorded independently, so
they can be aligned by their start time in any editor (Audacity, Reaper, …).

## Notes & limits

- **Loopback capture is platform-specific.** Windows uses WASAPI; Linux uses the
  monitor source of your default sink; macOS needs a virtual device such as BlackHole.
  The recorder taps the *default output* unless you pick another one in Devices…
  (★ marks the default).
- DRM/protected streams (some streaming services) are muted by the OS at the driver
  level and cannot be captured — that is a Windows limitation, not a bug here.
- If a device is unplugged mid-take, that track stops early; the other keeps going
  and you still get a warning after stopping.
- Files are written as 16-bit PCM WAV at the device's native rate (48 kHz / 44.1 kHz
  are typical) so they open anywhere without conversion.
- Settings live in `%APPDATA%\DesktopRecorder\config.json` (folder, source, devices,
  hotkey string, window position).

## Troubleshooting

**"No system-audio (loopback) device found"** — no WASAPI output device is active.
Play something, or reselect the device in Devices… → Refresh.

**Nothing captured / 0-byte track** — the chosen device is silent or exclusive-mode
locked by another app. Switch the source or close the other app.

**Hotkey unavailable** — another program grabbed `Ctrl+Alt+R`. Edit `"hotkey"` in
`config.json` (same syntax, e.g. `ctrl+shift+r` or `alt+f9`) and restart.

**Start with Windows (optional)** — press `Win+R`, run `shell:startup`, and drop a
shortcut to `Desktop Recorder.vbs` in there.

## Files

```
recorder.py            the app
Desktop Recorder.vbs   launcher without a console (Windows)
build.py               PyInstaller build for the current OS
.github/workflows/     CI matrix: Windows / Linux / macOS builds
icon.ico               app / shortcut icon
requirements.txt       per-platform dependencies
```
