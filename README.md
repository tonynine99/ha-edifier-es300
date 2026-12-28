
## Overview & Dual-Path Architecture

Standard wireless streaming exposes only basic media playback controls and introduces wake-up delays on short voice notifications. **Edifier ES300 for Home Assistant** combines full hardware control over your local network with a direct wired USB audio path into a single unified Home Assistant device:

1. **Full Firmware & Hardware Control via Local Wi-Fi (`TCP :8080`)**
   - Communicates directly with the speaker over your LAN using the local TCP protocol—exposing all device firmware capabilities inside Home Assistant: hardware amplifier volume (`0–30`), 6-band hardware equalizer, EQ presets, physical input switching, ambient LED lighting controls, sleep timer, soft-standby Night Mode, and battery/Wi-Fi telemetry.
2. **Near-Instant USB Audio Path (`media_player.local_audio`)**
   - Designed to work alongside a direct **USB connection** from your Home Assistant host to the speaker using the **Local Audio** add-on (Sendspin player for Music Assistant).
   - Keeping the audio link wired over USB provides ultra-low latency and near-instant playback for Home Assistant **TTS announcements** and alerts without wireless wake-up delays, while automatically bridging rich track metadata and album artwork from **Music Assistant** (Spotify, Apple Music, YouTube Music, Tidal, Qobuz, Plex, Jellyfin) into the unified `media_player` entity.

---

## Key Features

- **100% Local & Cloud-Free** — Operates entirely on your local network with automatic LAN discovery (`ES300.discover`) as well as manual IP/port setup and reconfiguration.
- **Comprehensive Device Control** — Access hardware features beyond simple playback: input source switching (`USB`, `Wi-Fi`, `Bluetooth`, `AUX`), hardware sleep timer, and live battery/connection sensors.
- **Dual Volume Control Architecture**:
  - **Hardware Amplifier Volume (`0–30`)** — Direct physical amplifier level of the ES300 (`number.*_volume`).
  - **Media Player Volume (`0–100%`)** — Standard Home Assistant media player volume slider synced with playback.
- **Smart Night Mode (Soft Standby with State Restore)** — Since the ES300 protocol does not support remote power-on after a full hardware shutdown, enabling **Night Mode** snapshots your current volume and lighting state (`previous state`), sets hardware volume to `0`, and turns off the LEDs. Disabling Night Mode restores your exact previous volume and lighting settings.
- **6-Band Parametric Hardware Equalizer** — Independent `-6 dB` to `+6 dB` sliders (`62 Hz`, `250 Hz`, `1 kHz`, `4 kHz`, `8 kHz`, `16 kHz`) plus 5 built-in presets (`Classic`, `Monitor`, `Game`, `Vocal`, `Customized`).
- **Ambient LED Lighting** — Power switch, brightness control (`0–100`), color selection (`Yellow`, `White`), and lighting effects (`Static`, `Breathing`, `Waterflow`).
---

## Hardware & Software Prerequisites

1. **Edifier ES300** connected to your local Wi-Fi network (for TCP `:8080` hardware control) **and** connected to your Home Assistant host via **USB cable** (for wired audio playback).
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
4. Once added, verify that **Input Source** is set to **`USB`** for near-instant TTS and Music Assistant playback.

---

## Disclaimer

This project is an independent, community-developed integration and is **not affiliated with, endorsed by, sponsored by, or officially connected to Edifier International Limited** or any of its subsidiaries. All product names, trademarks, and brand names (`Edifier`, `ES300`, `Home Assistant`, `Music Assistant`) are the property of their respective owners and are used strictly for identification and compatibility purposes.

---

## License

This project is licensed under the [MIT License](LICENSE).
