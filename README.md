# Edifier ES300 for Home Assistant

[![HACS Custom](https://shields.io)](https://github.com)
[![GitHub Release](https://shields.io)](https://github.com)
[![PyPI - edifier-es300](https://shields.io)](https://pypi.org)
[![License: MIT](https://shields.io)](LICENSE)

Local, cloud-free Home Assistant integration for the **Edifier ES300** wireless desktop speaker, powered by the [`edifier-es300`](https://pypi.org) library.

---

## Why This Integration Exists: Zero-Latency USB Audio + Wi-Fi Control

Wireless speakers connected over **AirPlay** or **Bluetooth** suffer from a **4–5 second wake-up and buffering delay**. In a smart home, that kills instant **TTS voice announcements**, doorbell chimes, and reactive sound alerts—often cutting off the first words of a message while the speaker wakes up.

**Edifier ES300 for Home Assistant** solves this with a dual-path hybrid architecture:

1. **Instant Audio Path — Direct USB Cable + Local Audio Add-on (`media_player.local_audio`)**
   - Connect the Edifier ES300 directly to your Home Assistant server via **USB** and run the **Local Audio** add-on (Sendspin player for Music Assistant).
   - Audio stays permanently awake and fires **in the exact millisecond** a TTS notification or track starts—zero AirPlay/Bluetooth sleep lag.
   - Automatically proxies rich track metadata, album artwork, playback state, and queue controls from **Music Assistant** (Spotify, Apple Music, YouTube Music, Tidal, Qobuz, Plex, Jellyfin) and Home Assistant TTS into one unified entity.
2. **Full Hardware Control Path — Local Wi-Fi TCP (`:8080`)**
   - While audio travels over USB, the integration talks directly to the speaker over your LAN (`TCP :8080`) using the reverse-engineered Edifier Home protocol to control hardware amplifier volume (`0–30`), 6-band EQ, input source, ambient lighting, night mode, sleep timer, and battery/Wi-Fi telemetry.

---

## Key Features & Smart Engineering

- **100% Local & Cloud-Free** — Works completely offline on your local network with automatic UDP/LAN device discovery (`ES300.discover`) plus manual IP/port configuration.
- **Dual Volume Control Architecture**:
  - **Hardware Amplifier Volume (`0–30`)** — Direct physical volume level of the ES300 speaker (`number.*_volume`).
  - **Media Player Volume (`0–100%`)** — Standard Home Assistant media player volume slider synced with playback.
- **Smart Night Mode (Soft Standby with State Restore)** — Because the ES300 hardware protocol has no remote "power on" command after a hard power-off, toggling **Night Mode** saves your current volume and lighting state (`previous state`), drops hardware volume to `0`, and turns off all LEDs. Turning Night Mode off restores your exact previous volume and lighting settings.
- **6-Band Parametric Hardware Equalizer** — Independent `-6 dB` to `+6 dB` sliders (`62 Hz`, `250 Hz`, `1 kHz`, `4 kHz`, `8 kHz`, `16 kHz`) plus 5 built-in presets (`Classic`, `Monitor`, `Game`, `Vocal`, `Customized`).
- **Ambient LED Lighting** — Power toggle, brightness slider (`0–100`), color selector (`Yellow`, `White`), and lighting effects (`Static`, `Breathing`, `Waterflow`).
- **Hardware Sleep Timer & Input Switching** — Switch between `USB`, `Wi-Fi`, `Bluetooth`, and `AUX` inputs or set a hardware sleep timer (`Off`, `15 min`, `30 min`, `60 min`, `180 min`, `720 min`, `1440 min`).
---

## Hardware & Software Prerequisites

1. **Edifier ES300** connected to your local Wi-Fi network (for TCP `:8080` hardware control) **and** plugged into your Home Assistant host via **USB cable** (for zero-latency audio).
2. **Local Audio Add-on** installed and running in Home Assistant (exposes `media_player.local_audio` as a synchronized Sendspin / Music Assistant player over USB).
3. Speaker input set to **`USB`** (can be switched directly from Home Assistant via `select.*_input_source`).

---

## Entities Created (21 Total)

| Platform | Entity | Description |
| :--- | :--- | :--- |
| **Media Player** | `media_player.edifier_es300` | Unified player: Play/Pause, Next/Prev, Seek, Shuffle/Repeat, Media Volume (`0–100%`), Mute, and Music Assistant / TTS metadata & artwork |
| **Number** | `number.edifier_es300_volume` | Direct hardware amplifier volume (`0–30`) |
| **Number** | `number.edifier_es300_brightness` | Ambient LED light brightness (`0–100`) |
| **Number** | `number.edifier_es300_eq_62_hz` | 62 Hz bass band gain (`-6` to `+6 dB`) |
| **Number** | `number.edifier_es300_eq_250_hz` | 250 Hz low-mid band gain (`-6` to `+6 dB`) |
| **Number** | `number.edifier_es300_eq_1_khz` | 1 kHz mid band gain (`-6` to `+6 dB`) |
| **Number** | `number.edifier_es300_eq_4_khz` | 4 kHz upper-mid band gain (`-6` to `+6 dB`) |
| **Number** | `number.edifier_es300_eq_8_khz` | 8 kHz presence band gain (`-6` to `+6 dB`) |
| **Number** | `number.edifier_es300_eq_16_khz` | 16 kHz treble band gain (`-6` to `+6 dB`) |
| **Select** | `select.edifier_es300_equalizer` | EQ Preset: `Classic`, `Monitor`, `Game`, `Vocal`, `Customized` |
| **Select** | `select.edifier_es300_input_source` | Hardware Input: `USB`, `Wi-Fi`, `Bluetooth`, `AUX` |
| **Select** | `select.edifier_es300_light_color` | LED Color: `Yellow`, `White` |
| **Select** | `select.edifier_es300_light_effect` | LED Effect: `Static`, `Breathing`, `Waterflow` |
| **Select** | `select.edifier_es300_sleep_timer` | Hardware Sleep Timer: `Off`, `15 min`, `30 min`, `60 min`, `180 min`, `720 min`, `1440 min` |
| **Switch** | `switch.edifier_es300_light` | Toggle ambient LED lighting on/off |
| **Switch** | `switch.edifier_es300_night_mode` | Soft standby: saves previous volume/light state, sets volume to `0` & turns off LEDs; restores state when turned off |
| **Button** | `button.edifier_es300_refresh_status` | Force immediate state poll over TCP `:8080` |
| **Sensor** | `sensor.edifier_es300_battery` | Speaker battery percentage (`%`) |
| **Sensor** | `sensor.edifier_es300_wi_fi_connection` | Local Wi-Fi connection status (`Connected` / `Disconnected`) |

---

## Installation via HACS

1. Open **HACS** in your Home Assistant instance.
2. Click the three dots (`⋮`) in the top-right corner → **Custom repositories**.
3. Add repository URL: `https://github.com` and select category **Integration** → click **Add**.
4. Search for **Edifier ES300** in HACS and click **Download**.
5. Restart Home Assistant.

---

## Configuration

1. Go to **Settings → Devices & Services → + Add Integration**.
2. Search for **Edifier ES300**.
3. The integration automatically scans your LAN (`ES300.discover`) and lists discovered speakers by IP and port (`8080`), or allows manual IP/port entry.
4. Once added, verify that **Input Source** is set to **`USB`** for instant TTS and Music Assistant playback.

---

## License

This project is licensed under the [MIT License](LICENSE).
