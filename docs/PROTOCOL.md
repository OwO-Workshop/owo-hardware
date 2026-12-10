# OwO Terminal Open Wire Protocol Specification (`v1`)

- **Protocol Version:** `1` (`0x01`)
- **Target Hardware:** `OwO Terminal S1-Audio (V3)` (`ADR-0011`, `docs/SPEC.md` v2.2 §8–§9)
- **Transport:** USB CDC-ACM over Hub Port 2 (`ESP32-S3-WROOM-1-N16R8` native USB — WebSerial in Chromium & standard serial for `owo-hw-broker` / One-CLI tools)
- **Flashing & Hard Recovery Port:** Hub Port 3 (`CP2102N-A02-GQFN24R` UART0 + `DTR`/`RTS` Unbrickable Auto-Reset — separate from Wire Protocol runtime)
- **License:** Apache-2.0 (`LICENSE`)

---

## 1. Design Principles

1. **Deterministic & resync-safe:** Every packet is canonical COBS-framed with `0x00` delimiters and protected by `CRC-16/CCITT-FALSE`. Truncated, corrupted, or oversized packets never crash or stall firmware; the receiver returns a structured NACK and resyncs on the next `0x00` delimiter.
2. **Human-hackable control + fast binary frames:** Control commands, responses, and telemetry events use compact UTF-8 JSON; pixel streaming (`frame.push`) uses a tight binary header + `RGB565_RAW` or `RGB565_RLE` payload.
3. **Zero on-device web server:** Firmware never hosts an HTTP server or captive portal (`ADR-0004`). All configuration, asset upload, Foley auditioning, and `Factory Wipe` run over this protocol (plus `esptool-js` over `CP2102N` Port 3 for unbrickable flashing).
4. **Hardware protection enforced in firmware:**
   - **Audio (`ADR-0011` `V3`):** Mandatory `300 Hz` 2nd-order Butterworth high-pass filter protecting `Same Sky CES-693118-34L200` (`F0 = 300 Hz`), `6 dB` (`1.61 W`, `0%` clip) ceiling/soft-clip limiter on `MAX98357AETE+T`, and 3rd `TI TPS2553DBVR` soft-start sequencing strictly post-USB enumeration before enabling I2S/amp.
   - **Ambient RGB (`ADR-0006`):** Global current budget cap (`180 mA` default, strictly bounded `50..200 mA`) across all `6× SK6812MINI-E` LEDs regardless of commanded color/brightness.

---

## 2. Physical & Serial Link Settings

| Parameter | Value |
|---|---|
| Interface | Native USB CDC-ACM (`Port 2`, Full-Speed `12 Mbps`) |
| Nominal baud (WebSerial / pyserial) | `115200` *(ignored by native USB CDC; accepted for API compatibility)* |
| Data / Parity / Stop | `8N1`, no hardware flow control |
| WebSerial DTR signal | Recommended: call `await port.setSignals({ dataTerminalReady: true })` after `port.open()` so disconnect drops clean up `telemetry.subscribe` automatically |
| Packet delimiter | Single `0x00` byte |
| Max unencoded raw frame size | `4096` bytes (`OWO_PROTOCOL_MAX_RAW_FRAME_BYTES`) |
| Max canonical COBS frame size (excl. delimiter) | `4113` bytes (`4096 + ceil(4096 / 254)`) |

Empty frames (consecutive `0x00` bytes) are silently ignored and may be sent by a host after opening the port to flush stale line bytes.

---

## 3. Binary Framing & Checksum

### 3.1 Unencoded Raw Frame Layout

All multi-byte integers are **big-endian** (network byte order).

| Byte Offset | Field | Type | Description |
|---:|---|---|---|
| `0` | `version` | `uint8_t` | Protocol version: `0x01` (`v1`) |
| `1` | `frame_type` | `uint8_t` | Frame kind (see §3.2) |
| `2..3` | `seq` | `uint16_t` | Request correlation sequence ID (`0..65535`); echoed verbatim in response; `0` for unsolicited events |
| `4..(N-3)` | `payload` | `uint8_t[]` | UTF-8 JSON (`0x01`, `0x03`, `0x04`) or binary pixel frame (`0x02`) |
| `(N-2)..(N-1)` | `crc16` | `uint16_t` | `CRC-16/CCITT-FALSE` over bytes `0..(N-3)` |

Minimum valid raw frame length is `6` bytes (4-byte header + 0-byte payload + 2-byte CRC).

### 3.2 Frame Types

| Value | Name | Direction | Payload Format |
|---:|---|---|---|
| `0x01` | `OWO_FRAME_COMMAND` | Host → Device | UTF-8 JSON command object |
| `0x02` | `OWO_FRAME_BINARY_PIXEL` | Host → Device | 12-byte pixel header + pixel bytes (`frame.push`) |
| `0x03` | `OWO_FRAME_RESPONSE` | Device → Host | UTF-8 JSON ACK / NACK response object |
| `0x04` | `OWO_FRAME_EVENT` | Device → Host | UTF-8 JSON event object (e.g. `telemetry.state`) |

### 3.3 Checksum (`CRC-16/CCITT-FALSE`)

- **Polynomial:** `0x1021`
- **Initial value:** `0xFFFF`
- **Reflect input / output:** `false` / `false`
- **Final XOR:** `0x0000`
- **Test vector:** ASCII `"123456789"` → `0x29B1`

### 3.4 Canonical COBS Encoding

The raw frame (`N` bytes) is encoded using standard canonical Consistent Overhead Byte Stuffing (COBS — exact multiples of 254 non-zero bytes do not emit a trailing `0x01`), replacing all `0x00` bytes, and terminated with a single `0x00` byte on the wire:

```
[ COBS( raw_frame[0..N-1] ) ] [ 0x00 ]
```

---

## 4. Response Envelope & Stable Error Codes

Every host frame (`0x01` or `0x02`) receives exactly one `OWO_FRAME_RESPONSE` (`0x03`) with matching `seq`.

### 4.1 Success Response (ACK)

```json
{"ok":true,"cmd":"device.info","code":0,"hw_rev":"S1-Audio V3",...}
```

### 4.2 Failure Response (NACK)

```json
{"ok":false,"cmd":"system.factory_wipe","code":8,"err":"ERR_CONFIRMATION_REQUIRED","message":"confirm must equal FACTORY_WIPE"}
```

When a frame fails before command parsing (bad COBS, bad CRC, unsupported version, or frame too large), `"cmd"` is `"frame"` and `seq` is `0` if the header could not be decoded.

### 4.3 Canonical Error Codes

Numeric codes are permanently assigned and never reused:

| Code | Name | Meaning |
|---:|---|---|
| `0` | `OK` | Command succeeded |
| `1` | `ERR_INVALID_ARG` | Missing required field, invalid type, or out-of-range value |
| `2` | `ERR_FRAMING` | Malformed COBS encoding, truncated/malformed JSON, or invalid frame type |
| `3` | `ERR_CRC` | `CRC-16/CCITT-FALSE` mismatch |
| `4` | `ERR_UNSUPPORTED_VERSION` | `version` byte is not `0x01` |
| `5` | `ERR_UNKNOWN_COMMAND` | Unrecognized `"cmd"` value |
| `6` | `ERR_PAYLOAD_TOO_LARGE` | Encoded/decoded frame exceeds `4096` bytes or asset exceeds `256 KiB` |
| `7` | `ERR_BOUNDS` | Display rectangle out of `600×450` bounds or violates 2-pixel alignment |
| `8` | `ERR_CONFIRMATION_REQUIRED` | Destructive command missing exact confirmation token |
| `9` | `ERR_AUDIO_NOT_READY` | Audio rail soft-start not complete or hardware fault |
| `10` | `ERR_STORAGE` | NVS or SPIFFS read/write/erase failure |
| `11` | `ERR_NOT_FOUND` | Requested asset or Foley clip does not exist |
| `12` | `ERR_UNSUPPORTED_FORMAT` | Unsupported pixel encoding or WAV audio format |
| `13` | `ERR_OVERFLOW` | Arithmetic, asset quota, or buffer capacity overflow |

---

## 5. Control Commands (`frame_type = 0x01`)

### 5.1 Handshake & Device Telemetry

#### `hello` *(alias: `device.ping`)*
Verifies link liveness, protocol version, board target, and hardware capabilities. Used by `owo-hw-broker` (One-CLI) and the static `Web Configurator` fallback during USB serial auto-discovery.

- **Request:** `{"cmd":"hello"}` (or `{"cmd":"device.ping"}`)
- **Response:**
```json
{
  "ok": true,
  "cmd": "hello",
  "code": 0,
  "protocol_version": 1,
  "fw_version": "0.1.0",
  "hw_rev": "S1-Audio V3",
  "board": "OwO-Terminal-S1-Audio-V3",
  "capabilities": [
    "display_rm690b0",
    "audio_max98357a_300hz_hpf",
    "rgb_sk6812_6x",
    "telemetry_state",
    "factory_wipe"
  ]
}
```

#### `device.info` *(alias: `info`)*
Returns full device hardware/firmware identity, storage capacity, and current live state.

- **Request:** `{"cmd":"device.info"}`
- **Response:**
```json
{
  "ok": true,
  "cmd": "device.info",
  "code": 0,
  "protocol_version": 1,
  "fw_version": "0.1.0",
  "hw_rev": "S1-Audio V3",
  "board": "OwO-Terminal-S1-Audio-V3",
  "display_width": 600,
  "display_height": 450,
  "active_avatar": "idle",
  "card_active": false,
  "amoled_brightness": 200,
  "audio_volume": 70,
  "audio_muted": false,
  "audio_rail_ready": true,
  "audio_hpf_hz": 300,
  "audio_gain_db": 6,
  "rgb_mode": "follow_avatar",
  "rgb_color": "#7C5CFF",
  "rgb_brightness": 65,
  "rgb_speed": 50,
  "rgb_cap_ma": 180,
  "rgb_est_ma": 84,
  "pad_docked": true,
  "wifi_configured": false,
  "user_asset_count": 0,
  "free_storage_kb": 10240,
  "uptime_ms": 12450
}
```

---

### 5.2 Display, Avatar States & Status Cards

Display panel: `2.41"` `600×450` (4:3 landscape) `RM690B0` QSPI AMOLED (`BOE B024JMV-N50-6DP0` / `American Bright AB-J240-A800R`). Brightness maps directly to MIPI DCS `0x51` (`0..255`).

#### `avatar.set`
Sets the active **Avatar State**, optional subtitle, optional timed duration, and optional paired **Foley Clip**.

- **Request:**
```json
{
  "cmd": "avatar.set",
  "state": "thinking",
  "subtitle": "Running tests...",
  "duration_ms": 0,
  "foley": "chime_soft"
}
```
- **Valid `state` values:** `"idle"`, `"thinking"`, `"working"`, `"happy"`, `"alert"`, `"sleeping"`.
- **Optional fields:**
  - `subtitle` (string, `≤ 64` bytes UTF-8; default `""`)
  - `duration_ms` (`0..2147483647`, `0` = persistent; `> 0` reverts to configured `default_avatar` after expiry)
  - `foley` (string clip ID, `≤ 48` bytes; if supplied, triggers `foley.play` semantics respecting master mute)
- **Response:** `{"ok":true,"cmd":"avatar.set","code":0,"active_avatar":"thinking","foley_played":true}`

#### `anim.play`
Triggers an uploaded avatar animation or sprite loop (`asset_id` must exist as an uploaded `"avatar"` asset), reverting deterministically to the active Avatar State when `duration_ms` elapses (`loop: false`).

- **Request:** `{"cmd":"anim.play","asset_id":"sparkle_01","duration_ms":1500,"loop":false}`
- **Response:** `{"ok":true,"cmd":"anim.play","code":0,"asset_id":"sparkle_01"}`

#### `card.show`
Displays a structured **Status Card** over the active avatar.

- **Request:**
```json
{
  "cmd": "card.show",
  "title": "Build #42",
  "lines": ["Compiling owo_core", "0 warnings"],
  "progress": 75,
  "accent": "#22C55E",
  "mono_snippet": "make -C firmware test"
}
```
- **Constraints:**
  - `title`: required non-empty string (`≤ 64` bytes)
  - `lines`: optional array of up to `6` strings (`≤ 80` bytes each)
  - `progress`: optional integer `-1` (hidden/indeterminate) or `0..100`
  - `accent`: optional `"#RRGGBB"` hex color (default `"#7C5CFF"`)
  - `mono_snippet`: optional string (`≤ 128` bytes)
- **Response:** `{"ok":true,"cmd":"card.show","code":0,"card_active":true}`

#### `card.clear`
Dismisses the active Status Card and immediately restores the active Avatar State.

- **Request:** `{"cmd":"card.clear"}`
- **Response:** `{"ok":true,"cmd":"card.clear","code":0,"card_active":false,"active_avatar":"idle"}`

---

### 5.3 Rear-Firing Foley Audio (`ADR-0011` `V3`)

Hardware chain: `ESP32-S3` non-blocking I2S DMA task → mandatory `300 Hz` 2nd-order Butterworth HPF + `6 dB` (`0%` clip) soft-limiter → `Analog Devices MAX98357AETE+T` (`0 Ω` `R_GAIN` → `6 dB` = `1.61 W`) gated by the 3rd `TI TPS2553DBVR` soft-start load switch → factory-sealed rear-firing `Same Sky CES-693118-34L200` (`4 Ω`, `F0 = 300 Hz`).

#### `foley.play`
Plays a built-in stock clip or user-uploaded `.wav` **Foley Clip** non-blockingly.

- **Request:**
```json
{
  "cmd": "foley.play",
  "clip_id": "click_confirm",
  "volume": 80
}
```
- **Built-in stock clip IDs:** `"click_confirm"`, `"chime_soft"`, `"pulse_think"`, `"ding_happy"`, `"tone_alert"`, `"whoosh_sleep"`.
- **Optional `volume`:** `0..100` per-play gain override (if omitted, uses NVS `audio_volume`). Master `audio_muted = true` suppresses playback cleanly (`"played": false, "muted": true`) without returning an error.
- **Errors:**
  - `ERR_INVALID_ARG` (`1`) if `clip_id` is empty/invalid or `volume > 100`.
  - `ERR_AUDIO_NOT_READY` (`9`) if the 3rd `TPS2553DBVR` soft-start rail has not settled or faulted.
  - `ERR_NOT_FOUND` (`11`) if `clip_id` is neither built-in nor uploaded.
- **Response:** `{"ok":true,"cmd":"foley.play","code":0,"clip_id":"click_confirm","played":true,"muted":false,"effective_volume":80}`

#### `foley.stop`
Immediately aborts any active Foley playback and asserts `MAX98357A` `SD_MODE` LOW (`0.6 µA` shutdown).

- **Request:** `{"cmd":"foley.stop"}`
- **Response:** `{"ok":true,"cmd":"foley.stop","code":0}`

#### `foley.mute`
Convenience shortcut to persist master audio mute state (and immediately stop active playback when `muted: true`). Equivalent to `config.set` with `audio_muted`.

- **Request:** `{"cmd":"foley.mute","muted":true}`
- **Response:** `{"ok":true,"cmd":"foley.mute","code":0,"audio_muted":true}`

#### Uploaded `.wav` Foley Clip Requirements
Uploaded Foley clips (`asset.upload` with `"kind":"foley_wav"`) MUST satisfy:
- RIFF/WAVE PCM (`audio_format = 1`)
- Mono (`channels = 1`)
- `16-bit` signed little-endian (`bits_per_sample = 16`)
- Sample rate: `16000`, `32000`, `44100`, or `48000` Hz (MAX98357A-supported LRCLK rates; I2S clock and `300 Hz` Butterworth HPF reconfigure automatically per clip)
- Max single asset size: `262144` bytes (`256 KiB`)

---

### 5.4 Ambient RGB (`6× SK6812MINI-E`, Coplanar `Z = 4.5–6.7 mm` Diffuser Rim)

#### `rgb.set`
Configures the `6× SK6812MINI-E` **Ambient RGB** underglow. Firmware computes estimated current across all 6 LEDs (`1 mA` idle + `20 mA` per channel at `255`) and uniformly scales RGB channels to stay strictly `≤ rgb_cap_ma` (`180 mA` default, hard upper ceiling `200 mA`).

- **Request:**
```json
{
  "cmd": "rgb.set",
  "mode": "solid",
  "color": "#FFFFFF",
  "brightness": 100,
  "speed": 50
}
```
- **Valid `mode` values:** `"follow_avatar"`, `"breathe"`, `"pulse"`, `"solid"`, `"pad_sync"`, `"uwu_match"`, `"off"`.
- **Optional fields:** `color` (`"#RRGGBB"`), `brightness` (`0..100`), `speed` (`0..100`).
- **Response:**
```json
{
  "ok": true,
  "cmd": "rgb.set",
  "code": 0,
  "rgb_mode": "solid",
  "rgb_color": "#FFFFFF",
  "rgb_brightness": 100,
  "rgb_speed": 50,
  "rgb_cap_ma": 180,
  "rgb_est_ma": 178,
  "clamped": true
}
```

---

### 5.5 Asset Management (Avatars, Animations & `.wav` Foley Clips)

User assets live on the dedicated `9.8 MB` Flash SPIFFS partition (`/assets`, `CONFIG_SPIFFS_OBJ_NAME_LEN=64`). Uploads stage into a `.tmp` file and commit atomically on `final: true`.

#### `asset.upload`
Uploads a user asset in bounded chunks (`≤ 2048` raw bytes per chunk base64-encoded inside the `4096`-byte frame limit; max total asset size `256 KiB` for both `"avatar"` and `"foley_wav"`).

- **Request:**
```json
{
  "cmd": "asset.upload",
  "asset_id": "custom_chime",
  "kind": "foley_wav",
  "offset": 0,
  "total_size": 12800,
  "data_b64": "UklGR...",
  "final": false
}
```
- **Validation rules:**
  - `kind`: `"avatar"` or `"foley_wav"`.
  - `asset_id`: `1..48` ASCII chars in `[a-zA-Z0-9_-]` (no path traversal; built-in clip IDs cannot be overwritten).
  - For `"foley_wav"`, chunk `offset: 0` MUST contain a valid RIFF/WAVE header (validated against `total_size`).
  - On `final: true`, `offset + decoded_chunk_len` MUST equal `total_size`.
  - *(Note: optional `sha256` commit verification is reserved for v1.1.)*
- **Response:** `{"ok":true,"cmd":"asset.upload","code":0,"asset_id":"custom_chime","bytes_written":1024,"complete":false}`

#### `asset.list`
Lists up to `16` (`OWO_ASSET_MAX_LIST`) user-uploaded assets stored in Flash.

- **Request:** `{"cmd":"asset.list"}`
- **Response:** `{"ok":true,"cmd":"asset.list","code":0,"assets":[{"asset_id":"custom_chime","kind":"foley_wav","size":12800}]}`

#### `asset.delete`
Deletes a user-uploaded asset (stock built-in assets cannot be deleted).

- **Request:** `{"cmd":"asset.delete","asset_id":"custom_chime"}`
- **Response:** `{"ok":true,"cmd":"asset.delete","code":0,"asset_id":"custom_chime"}`

---

### 5.6 Configuration Persistence (NVS)

#### `config.get`
Reads persisted user configuration (never returns Wi-Fi passwords).

- **Request:** `{"cmd":"config.get"}`
- **Response:**
```json
{
  "ok": true,
  "cmd": "config.get",
  "code": 0,
  "amoled_brightness": 200,
  "audio_volume": 70,
  "audio_muted": false,
  "rgb_mode": "follow_avatar",
  "rgb_color": "#7C5CFF",
  "rgb_brightness": 65,
  "rgb_speed": 50,
  "rgb_cap_ma": 180,
  "default_avatar": "idle",
  "wifi_enabled": false,
  "wifi_configured": false
}
```

#### `config.set`
Atomically validates all supplied keys before persisting any change to NVS (checks before effects).

- **Request:** Any subset of:
```json
{
  "cmd": "config.set",
  "amoled_brightness": 180,
  "audio_volume": 60,
  "audio_muted": false,
  "rgb_mode": "breathe",
  "rgb_color": "#00E5FF",
  "rgb_brightness": 50,
  "rgb_speed": 60,
  "rgb_cap_ma": 180,
  "default_avatar": "idle",
  "wifi_enabled": false,
  "wifi_ssid": "MyNetwork",
  "wifi_password": "write-only-secret"
}
```
- **Hard bounds enforced:**
  - `amoled_brightness`: `0..255`
  - `audio_volume`: `0..100`
  - `rgb_brightness`, `rgb_speed`: `0..100`
  - `rgb_cap_ma`: `50..200` (hard hardware safety ceiling `200 mA` per `ADR-0006`)
  - `wifi_ssid`: `0..32` bytes (`""` clears stored credentials and resets `wifi_configured = false`); `wifi_password`: `0..64` bytes (write-only, requires `wifi_ssid`, never returned by `config.get`)
- **Response:** Returns the updated config snapshot (`ok: true, code: 0, ...`).

---

### 5.7 Real-Time 3D Digital Twin Telemetry (`telemetry.subscribe` / `telemetry.state`)

Per `ADR-0004` and `docs/SPEC.md` §9–§10, telemetry streaming is **strictly opt-in**: `0` frames and `0` bus overhead when unsubscribed or disconnected.

#### `telemetry.subscribe`
- **Request:** `{"cmd":"telemetry.subscribe","enabled":true,"rate_hz":25}`
- **Bounds:** `rate_hz` in `1..30` (default `25` Hz when `enabled: true`).
- **Response:** `{"ok":true,"cmd":"telemetry.subscribe","code":0,"enabled":true,"rate_hz":25}`

#### `telemetry.state` Event (`frame_type = 0x04`, `seq = 0`)
Emitted by the device at the subscribed rate:

```json
{
  "event": "telemetry.state",
  "uptime_ms": 48200,
  "pad_docked": true,
  "active_avatar": "working",
  "card_active": false,
  "amoled_brightness": 200,
  "audio_active": false,
  "audio_volume": 70,
  "audio_muted": false,
  "rgb_mode": "follow_avatar",
  "rgb_color": "#7C5CFF",
  "rgb_est_ma": 84,
  "leds": [[48,36,102],[48,36,102],[48,36,102],[48,36,102],[48,36,102],[48,36,102]],
  "body": null
}
```
The `"body"` field is reserved (`null` on v1 `S1-Audio V3`) for future `v2` articulated `OwO Arm` joint telemetry.

---

### 5.8 One-Click Factory Wipe (`system.factory_wipe`)

Erases all user settings, optional Wi-Fi credentials (`nvs.net80211` and `owo_wifi` namespaces, even when Wi-Fi radio is OFF), and Flash user assets, restoring gift-ready stock defaults (`idle` avatar, stock Foley clips, `audio_volume = 70`, `audio_muted = false`, `rgb_mode = "follow_avatar"`, `rgb_cap_ma = 180`, `wifi_enabled = false`), then sends a clean ACK and reboots strictly *after* USB CDC flush.

- **Request:**
```json
{
  "cmd": "system.factory_wipe",
  "confirm": "FACTORY_WIPE"
}
```
- **Execution contract:**
  1. **Confirmation guard (checks before effects):** If `"confirm"` is missing or not exact ASCII `"FACTORY_WIPE"`, immediately return `ERR_CONFIRMATION_REQUIRED` (`8`) with zero storage mutations.
  2. **Audio mute:** Immediately mute `MAX98357A` (`SD_MODE = LOW`) before touching Flash/NVS.
  3. **Storage purge:** Erase NVS user namespace → erase Wi-Fi credentials → format user asset partition → seed stock defaults. If any step fails, abort reboot and return `ERR_STORAGE` (`10`) naming the failed step in `"message"`.
  4. **Clean ACK & post-flush reboot:** Transmit `{"ok":true,"cmd":"system.factory_wipe","code":0,"rebooting":true}`, flush USB CDC TX buffer, wait `50 ms`, execute `RM690B0` Sec 8.4 power-off, and reboot via `esp_restart()`.

### 5.9 Enter ESP32-S3 ROM Download Bootloader (`system.bootloader`)

Arms the ESP32-S3 ROM USB/UART download bootloader for firmware flashing (`espflash`) strictly *after* flushing the USB CDC ACK frame.

- **Request:**
```json
{
  "cmd": "system.bootloader",
  "mode": "espflash",
  "confirm": "ESPFLASH",
  "firmware_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
}
```
- **Execution contract:**
  1. **Confirmation guard:** If `"confirm"` is missing or not exact ASCII `"ESPFLASH"`, immediately return `ERR_CONFIRMATION_REQUIRED` (`8`).
  2. **Argument validation:** Optional `"mode"` must be `"espflash"` (default `"espflash"` when omitted); optional `"firmware_sha256"` must be exactly 64 ASCII hex characters; otherwise return `ERR_INVALID_ARG` (`4`).
  3. **Clean ACK & post-flush download boot:** Stop active Foley and telemetry, transmit `{"ok":true,"cmd":"system.bootloader","code":0,"mode":"espflash","bootloader":true}`, flush USB CDC TX buffer, wait `50 ms`, force Port 4 Pogo 5V OFF and `RM690B0` power-off, set `RTC_CNTL_FORCE_DOWNLOAD_BOOT` in `RTC_CNTL_OPTION1_REG`, and call `esp_restart()`.

---

## 6. Binary Pixel Streaming (`frame.push`, `frame_type = 0x02`)

For high-rate custom graphics, shaders, or Web Configurator frame previews, the host sends an `OWO_FRAME_BINARY_PIXEL` (`0x02`) frame whose payload begins with a fixed **12-byte big-endian header**:

| Offset | Field | Type | Description |
|---:|---|---|---|
| `0..1` | `x` | `uint16_t` | Left coordinate (`0..598`, **must be even**) |
| `2..3` | `y` | `uint16_t` | Top coordinate (`0..448`, **must be even**) |
| `4..5` | `w` | `uint16_t` | Width in pixels (`2..600`, **must be even**, `x + w ≤ 600`) |
| `6..7` | `h` | `uint16_t` | Height in pixels (`2..450`, **must be even**, `y + h ≤ 450`) |
| `8` | `encoding` | `uint8_t` | `0` = `RGB565_RAW` (big-endian), `1` = `RGB565_RLE`, `2` = reserved (`QOI` v1.1 → returns `ERR_UNSUPPORTED_FORMAT`) |
| `9` | `flags` | `uint8_t` | Bit `0`: `1` = synchronize flush on next `TE` VSYNC; `0` = intermediate strip write |
| `10..11` | `data_len` | `uint16_t` | Exact byte count of pixel data immediately following this header (`≤ 4078` bytes per frame) |

### Encoding Details & Strip Chunking
- **Max pixel payload per frame:** `4096 - 6 (frame header+CRC) - 12 (pixel header) = 4078` bytes (`2039` raw RGB565 pixels per frame, e.g., `64×30` raw = `3840` bytes). Larger updates split into even-aligned strips with `flags = 0` on intermediate strips and `flags = 1` on the final strip.
- **`RGB565_RLE` (`encoding = 1`) wire format:** Sequence of 3-byte run-length triples `[uint8_t run_count (1..255), uint8_t rgb565_hi, uint8_t rgb565_lo]` expanding to exactly `w * h` pixels (`≤ 21600` bytes / `18`-line DMA staging strip per tile, within ESP32-S3's `32768`-byte SPI2 DMA ceiling).
- **RM690B0 Alignment & GRAM Offset Rule:** Host coordinates are always logical `(0..599, 0..449)` with even `x, y, w, h`. Firmware internally applies the panel's `+16` GRAM Y-offset (`0x36 = 0x30` landscape mode).

### Success Response
```json
{"ok":true,"cmd":"frame.push","code":0,"x":0,"y":0,"w":64,"h":30,"flushed":true}
```

---

## 7. Host Consumer Compatibility Matrix (`#10`)

| Host Surface | Commands Used |
|---|---|
| **One-CLI (`owo hardware <action>`, `owo ui hardware`, `owo mcp --service hardware` / `--profile hardware`) via `owo-hw-broker` + `owod`** | `hello` / `device.ping` (auto-discovery), `avatar.set` (`set-avatar-state` + optional `foley`), `foley.play` (`play-foley`), `rgb.set` (`set-ambient-rgb`), `card.show` / `card.clear` (`show-status-card` / `clear-card`), `frame.push`, `device.info` (`get-terminal-status`); defaults to `allow` (full agent-user parity including `espflash`, `system.factory_wipe`, and Vial EEPROM writes: `vial_set_keymap`, `vial_set_macro_buffer`, `vial_reset_eeprom`) unless restricted via opt-in `prompt-user` (`owo ui approve`) or `deny` in `~/.config/owo/mcp-policy.toml` (`RULE-036` and physical confirm tokens remain enforced) |
| **Static Web Fallback (`host/web/` on GitHub Pages)** | Public interactive demo and non-Mac browser recovery fallback: all v1 commands including `asset.upload`/`list`/`delete`, `config.get`/`set` (with optional write-only `wifi_ssid`/`wifi_password`), `foley.play`/`stop`/`mute`, `rgb.set` (coplanar sync), `telemetry.subscribe` + `telemetry.state` (60 FPS Three.js 3D Digital Twin), and 1-click `system.factory_wipe` |

---

## 8. Structured Logging & Firmware-to-Broker Bridge Contract (`policies/logging.md`)

All host WebView diagnostics (`host/web/src/owo-log.ts`) and ESP32-S3 firmware diagnostics bridged by `owo-hw-broker` converge into the canonical `0600` JSONL sink at `~/Library/Logs/OwO/hardware.jsonl` (inside `0700` `~/Library/Logs/OwO/`) under `.owo-spec/policies/logging.md` and `ADR-0002` privacy redaction.

### 8.1 WebView Diagnostic Forwarding (`POST /api/logs/ingest`)

- **Helper:** `owoLog(level, target, event, fields)` in `host/web/src/owo-log.ts`.
- **Transport:** Forwards `warn` and `error` records (plus `debug` when enabled) via `OwOUI.call("/api/logs/ingest", { service: "hardware", level, target, event, fields }, { method: "POST" })` — zero bare `fetch(` calls.
- **Standalone fallback:** When `OwOUI.call` is absent (Pillar 1 standalone web configurator) or rejects, degrades cleanly to `console.<level>` without throwing.
- **Redaction (`ADR-0002`):** Scrubs sensitive keys (`token`, `secret`, `password`, `authorization`, `api_key`, `access_code`, `clipboard`, `transcript`, `raw_text`, `characters`, `private_key`, `cookie`, `raw_payload`, `user_payload`) and secret token prefixes (`Bearer `, `ghp_`, `sk-ant-`, `sk-proj-`, `-----BEGIN `) to `"[REDACTED]"` before both bridge submission and `console` fallback.

### 8.2 ESP-IDF `ESP_LOG*` → `owo-hw-broker` `hardware.jsonl` Mapping

When `owo-hw-broker` ingests ESP32-S3 firmware diagnostics (`log_esp32_diagnostic` in `owo-control/crates/owo-hw-broker/src/serial.rs`), every record is written to `~/Library/Logs/OwO/hardware.jsonl` with:

| JSONL Field | Value / Mapping |
|---|---|
| `service` | `"hardware"` (canonical OwO service ID; obeys `[logging.services.hardware]` live hot reload from `owod`) |
| `target` | `"firmware.esp32"` (`ESP32_FIRMWARE_LOG_TARGET`) |
| `level` | Canonical level mapped 1:1 from ESP-IDF macro prefix (see table below) |
| `event` | Stable dot-delimited event slug (e.g. `esp32.<fw_tag>`, `esp32.frame_rx`, `esp32.serial_error`) |
| `fields` | Structured metadata (`fw_tag`, `fw_ts_ms`, `port`, error code/name); strictly redacted per `ADR-0002` before serialization |

| ESP-IDF Macro | Wire Prefix | Canonical `policies/logging.md` Level |
|---|---|---|
| `ESP_LOGE(TAG, ...)` | `E` | `error` |
| `ESP_LOGW(TAG, ...)` | `W` | `warn` |
| `ESP_LOGI(TAG, ...)` | `I` | `info` |
| `ESP_LOGD(TAG, ...)` | `D` | `debug` |
| `ESP_LOGV(TAG, ...)` | `V` | `trace` |

### 8.3 Verified Firmware `TAG` Inventory

Every `ESP_LOG*` call in `firmware/` MUST use a file-scoped `static const char *TAG` matching `^[a-z][a-z0-9_]{1,31}$` (no spaces, brackets, or control bytes) and MUST NEVER format `ADR-0002`-forbidden secrets (`wifi_password`, tokens, raw user payloads) — verified by `host/web/tests/owo-log.test.ts`:

| Source File | `TAG` | Subsystem |
|---|---|---|
| `firmware/main/app_main.c` | `owo_main` | Boot, protocol loop, telemetry & orchestration |
| `firmware/components/owo_drivers/src/rm690b0_qspi_drv.c` | `rm690b0_qspi` | `RM690B0` QSPI AMOLED driver |
| `firmware/components/owo_drivers/src/storage_esp_drv.c` | `storage_esp` | NVS & SPIFFS assets partition |
| `firmware/components/owo_drivers/src/usb_cdc_drv.c` | `usb_cdc` | Native USB CDC-ACM (Port 2) |
| `firmware/components/owo_drivers/src/sk6812_rmt_drv.c` | `sk6812_rmt` | `SK6812MINI-E` RMT RGB driver |
| `firmware/components/owo_drivers/src/pogo_dock_drv.c` | `pogo_dock_drv` | `ADR-0012` 5-pin Magnetic Pogo Dock ADC/power |
| `firmware/components/owo_drivers/src/max98357_i2s_drv.c` | `max98357_i2s` | `MAX98357A` I2S audio & soft-start |
