# Local device link · protocol 2

Native USB Serial/JTAG keeps the prototype offline and reuses the V1 data pair. [Web Serial](https://developer.mozilla.org/en-US/docs/Web/API/Web_Serial_API) needs a supporting secure browser context. Prefer Chromium on localhost. BLE adds pairing, MTU, fragmentation and radio validation work. Wi-Fi plus WebSocket adds credential storage, access control, discovery and radio current peaks. Neither wireless path is enabled.

## Session

[Studio's adapter](../../firmware/studio.js) does no I/O on load. After a user gesture, `connect()` asks the [browser chooser](https://developer.mozilla.org/en-US/docs/Web/API/Serial/requestPort) for an Espressif USB 303A:1001 device. This filter comes from the cached DevKitC-1 board profile and is shared by multiple products. Select only an identified, separately approved isolated NOVA board. Opening USB can reset a target. The identifier is a compatibility check, with no authentication.

One active session at a time. Open 115200, UTF-8/ASCII lines ending in LF. Wait up to four seconds for `{"v":2,"type":"hello","fw":"awakening-2.0"}` (nominally once per second). The client ignores unsolicited data until a matching identity. Only then does it enable command writes. `connect()` resolving indicates that the stream opened. The `connected` status event indicates identification. More than four seconds without a valid sample ends the session. Disconnect cancels the reader and releases locks before [closing the port](https://developer.mozilla.org/en-US/docs/Web/API/SerialPort/close). `reconnect()` attempts the last verified port only on explicit request. Re-select if re-enumeration changed its identity. `mock()` never opens a port. Every event carries a client-assigned `mock` boolean. A simulated acknowledgement tests the UI only.

## Host to board

Strict uppercase ASCII, single spaces, LF only. [The finite parser](../../firmware/include/protocol.h) rejects unrecognized fields, nonprintable bytes and overlong lines (39 printable bytes maximum), discarding through the next LF.

| Frame | Effect |
|---|---|
| `N2 RATE 2`, `N2 RATE 10`, `N2 RATE 50` | Nominal sample rate in Hz. Default 2. In 50 Hz mode a valid IMU emits on each new burst |
| `N2 FACE HAPPY` | Three-second preview. Choices IDLE, HAPPY, SAD, ANGRY, SLEEPY, SLEEPING, SURPRISED, DIZZY, CURIOUS, EXCITED |
| `N2 MUTE 1` or `N2 MUTE 0` | Silence immediately or permit future piezo cues |
| `N2 LEARN 1` or `N2 LEARN 0` | Enable the volatile greeting habit or erase it and opt out |

Configuration lasts until the next command or reboot, including after cable loss if the board stays powered. No remote flash, reset, movement, camera or microphone commands. Responses use `{"v":2,"type":"ack","cmd":"RATE"}` or `{"v":2,"type":"error","error":"command"}`. Write completion alone proves no device-side change. ACK confirms command parsing only. No retry, sequence numbers or delivery guarantee. Send commands one at a time when acknowledgement matters.

## Board to host

Example synthetic packet

```json
{"v":2,"type":"sample","ms":80,"flags":15,"a":[0.01,-0.05,0.99,85.2],"t":21,"rh":39,"face":"SAD","gesture":"unknown","us":0,"touches":6}
```

`ms` is unsigned 32-bit uptime in milliseconds. Compute positive differences modulo 2³². Flags from least significant bit are IMU valid, climate valid, debounced touch down, OLED responding. `a` carries x, y, z in g and yaw rate in °/s. `t` is °C and `rh` is relative humidity in percent. Invalid channels have zero placeholders on the wire and become null after decoding. `face` is the requested display state even when the display fails. `gesture` is the most recent complete window prediction. `us` times the most recent final sample insertion plus inference. `touches` is the opt-in session counter. `NovaLink.decode(line)` validates ranges, lengths and enums. Sample events expose `imu,env,touch,oled,x,y,z,gz` directly.

Firmware drops a telemetry frame if the TX buffer lacks space. The adapter rejects frames longer than 255 characters, malformed JSON and invalid fields. Treat any gap as missing data. Keep source provenance when recording or replaying. Offline Node tests in [verify.cjs](../../ml/verify.cjs) cover fragmented and oversized frames, pre-identification write blocking, mock mode, reconnect and loss using in-memory streams. USB hardware, browser permission behavior on a real port and sustained throughput require physical validation.
