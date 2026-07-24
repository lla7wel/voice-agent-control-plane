# Voice Agent Control Plane

[![tests](https://github.com/lla7wel/voice-agent-control-plane/actions/workflows/ci.yml/badge.svg)](https://github.com/lla7wel/voice-agent-control-plane/actions/workflows/ci.yml)

**Portfolio case study:** [device-to-control-plane architecture and evidence](https://www.mohamedelbahlool.com/en/work/pico-voice-terminal/)

A self-hosted backend for push-to-talk voice devices: streaming
speech-to-text, an LLM agent with permission-gated tools, per-device
conversation memory — and a built-in admin console where **everything** is
configured at runtime: API keys, model, personality, device fleet, logs and
history. Nothing lives in config files.

Battle-tested as the brain of a hand-built
[Raspberry Pi Pico W voice terminal](https://github.com/lla7wel/Pico-AI-Agentic-System);
published here as a standalone platform — any client that speaks the
[20-line WebSocket protocol](docs/PROTOCOL.md) is a device, including the
bundled simulator, so you can run the whole system with no hardware at all.

![Device provisioning](docs/images/console-devices.png)

## What's inside

```mermaid
flowchart LR
    subgraph Devices
        P[Pico W terminal]
        Sim[simulated_device.py]
    end
    subgraph "Control plane (FastAPI, one process)"
        WS["/ws/voice<br/>device WebSocket"]
        STT[Deepgram<br/>streaming STT]
        LLM[OpenAI LLM<br/>+ gated tools]
        API["/api/*<br/>admin REST"]
        SPA["/  admin console<br/>(vanilla JS SPA)"]
        DB[(SQLite<br/>settings · devices ·<br/>history · events)]
    end
    P -- PCM over WSS --> WS
    Sim -- PCM over WSS --> WS
    WS --> STT --> LLM --> WS
    SPA --> API --> DB
    WS --> DB
```

- **Device fleet management** — provision devices like real hardware: the
  console generates an ID + auth token, shows the token exactly once
  (formatted for pasting into firmware), and can rotate or revoke it any time.
  Presence tracking shows who's online.
- **Runtime configuration** — keys, model, system prompt, history depth: all
  in SQLite, edited in the browser. Secrets are masked when read back, and a
  blank field never overwrites a stored key.
- **Permission-gated tools** — safe built-ins are on by default; integration
  capabilities (email, calendar, reminders, files, web) ship disabled and
  require explicit enable + authorize in the console before the model can
  call them.
- **Operations built in** — live log tail, structured event feed, per-device
  conversation history, one-click provider connectivity tests, config
  export/import.
- **Provider interfaces** — STT and LLM sit behind small interfaces
  ([`app/stt.py`](app/stt.py), [`app/llm/`](app/llm/)) so other providers can
  be added without touching the pipeline.

![Console overview](docs/images/console-overview.png)

## Quick start

```bash
git clone https://github.com/lla7wel/voice-agent-control-plane
cd voice-agent-control-plane
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
ADMIN_PASSWORD=change-me .venv/bin/uvicorn app.main:app --port 8080
```

Open http://localhost:8080, sign in, add your OpenAI + Deepgram keys under
**Providers & Keys**, create a device under **Devices** — then talk to it
without any hardware:

```bash
# 16 kHz mono 16-bit WAV; convert anything with:
#   ffmpeg -i input.m4a -ar 16000 -ac 1 -sample_fmt s16 speech.wav
python examples/simulated_device.py speech.wav --token <device-token>
```

Or with Docker:

```bash
docker build -t voice-agent-control-plane .
docker run -p 8080:8080 -v vacp-data:/data -e SQLITE_PATH=/data/app.db voice-agent-control-plane
```

Only two env vars matter: `ADMIN_PASSWORD` (first-boot seed for the console
login; managed in the console afterwards) and `SQLITE_PATH`. Everything else
is runtime configuration.

## Design notes

- **One process, by design.** SQLite, in-memory sessions, presence and the
  settings cache all assume a single worker — for a personal device fleet
  that's the right trade: zero infra, atomic behavior, trivial backup (one
  file).
- **The transcript is final when the button is released.** Audio streams to
  the STT provider *while* the user speaks, so there's no post-hoc
  transcription latency in the turn.
- **Honest security posture.** Admin sessions are bearer tokens with TTL; the
  console nags until the bootstrap password is changed; device auth failures
  close the socket; secrets never round-trip to the browser.

## Verification

The full pipeline — startup, login, settings, device provisioning, a complete
voice turn over the WebSocket, persistence, presence, tool gating, logs —
runs as one offline integration test with STT/LLM stubbed. No API keys, no
network:

```bash
.venv/bin/pip install httpx
.venv/bin/python tests/test_integration.py
# … ALL CHECKS PASSED
```

The same suite runs in CI on every push.

## Repository structure

```
├── app/
│   ├── main.py            FastAPI assembly (/ws/voice, /api, dashboard)
│   ├── routers/           voice WebSocket + admin REST API
│   ├── llm/               LLM provider interface (OpenAI + tool loop)
│   ├── stt.py             Deepgram streaming STT
│   ├── tools/             tool registry: built-ins + gated integrations
│   ├── settings_store.py  runtime settings (SQLite-backed, cached)
│   ├── security.py        admin sessions + device tokens
│   ├── presence.py        device online/offline tracking
│   ├── logbuf.py          in-memory log ring + event feed
│   └── static/            the admin console SPA
├── docs/                  protocol spec + screenshots
├── examples/              simulated device (no hardware needed)
└── tests/                 offline integration test (providers stubbed)
```

## License

MIT
