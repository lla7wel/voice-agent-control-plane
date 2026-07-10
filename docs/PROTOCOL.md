# Device protocol

Any client that can open a WebSocket and stream PCM can be a device — the
reference firmware is a Raspberry Pi Pico W, but the protocol is deliberately
tiny so a laptop, a phone app, or the bundled
[`examples/simulated_device.py`](../examples/simulated_device.py) work the
same way.

## Transport

- Endpoint: `wss://<host>/ws/voice`
- Text frames: JSON control messages
- Binary frames: raw audio — **16 kHz, mono, 16-bit signed PCM**, chunked
  (the reference firmware sends ~512-byte frames)

## One conversation turn

```mermaid
sequenceDiagram
    participant D as Device
    participant S as Control plane
    participant STT as Speech-to-text
    participant LLM as Language model

    D->>S: {"type":"auth","token":…,"device_id":…}
    S-->>D: {"type":"ready"}
    D->>S: {"type":"start"}
    S->>STT: open streaming session
    loop while button held
        D->>S: binary PCM frames
        S->>STT: forward audio
    end
    D->>S: {"type":"stop"}
    S->>STT: finalize → transcript
    S->>LLM: history + transcript (tool-calling enabled)
    LLM-->>S: reply text
    S-->>D: {"type":"response","text":…}
```

## Messages

| Direction | Message | Meaning |
|---|---|---|
| device → server | `{"type":"auth","token":"…","device_id":"…"}` | first message on the socket; token comes from the Devices tab |
| server → device | `{"type":"ready"}` | authenticated; the device may start turns |
| device → server | `{"type":"start"}` | begin a turn; server opens a streaming STT session |
| device → server | *binary frames* | PCM audio while recording |
| device → server | `{"type":"stop"}` | end of speech; server finalizes STT and runs the agent |
| server → device | `{"type":"response","text":"…"}` | the reply to display/speak |
| device → server | `{"type":"ping"}` | keep-alive; refreshes presence |
| server → device | `{"type":"pong"}` | keep-alive reply |
| server → device | `{"type":"error","message":"…"}` | auth failure, empty speech, STT/LLM errors |

Failed auth closes the socket with code `1008`. Every turn is persisted to
per-device conversation history, which is loaded (bounded by the configurable
`history_turns`) as context for the next turn.
