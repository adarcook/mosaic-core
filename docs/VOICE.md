# Second Brain voice experiment · Windows 11

One manually started Hebrew turn. Independent of Android, Firebase, memory and the Core scheduler. No roadmap change. Use this guide instead of the old PR #1 checkout in README.

## First run

Use a trusted Windows desktop session. Have Git, Python 3.12 x64 with py launcher, current NVIDIA driver, Microsoft Visual C++ x64 runtime and Node 24 LTS with npm available. Start your existing VoiceBox server with a sampled profile suitable for Hebrew Chatterbox Multilingual. Allow desktop microphone access. Set default input/output devices. Allow several GB for wheels and model downloads.

From an existing clean mosaic-core checkout in PowerShell:

```powershell
git fetch origin
git switch experiment/second-brain-voice
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\install-voice.ps1 -Talk -WithN8n
```

For a first checkout use `git clone -b experiment/second-brain-voice --recurse-submodules https://github.com/adarcook/mosaic-core.git`, then `cd mosaic-core` and run the PowerShell line. Bypass applies only to that process. The installer reuses setup-windows.ps1 and .venv, installs the voice extra, runs pip check and pytest and invokes check. It installs missing Codex globally via npm and missing n8n only with -WithN8n. n8n 2.50.9 declares Node >=24.0.0. If the optional install fails, keep the npm error output and continue with talk. Check `node -v` and `npm.cmd -v` before retrying `npm.cmd install --global n8n@2.50.9`. Omit -WithN8n to skip that download. It leaves existing installs alone. Sign in via `codex login` if needed and retry check. Use a recent CLI supporting the flags in voice.py. First run may download the ASR and VoiceBox models.

Default VoiceBox port is 17493. For standalone backend on 8000 add `-Port 8000`. A single profile is selected automatically. With multiple profiles the terminal lists names and IDs. Add `-ProfileId ID`. No profile data goes into Git.

## Run again without reinstalling

```powershell
$python = ".\.venv\Scripts\python.exe"
& $python -m mosaic_core.voice check
& $python -m mosaic_core.voice talk --seconds 8
```

Append `--port 8000 --profile ID` to each Python command if needed. Check uses a fixed diagnostic context, validates audio settings, requests a short Hebrew sentence from Codex, plays VoiceBox audio and transcribes the generated WAV on CUDA. Two distinct Hebrew words must match. This smoke test cannot verify audibility or microphone capture. Listen, then run talk in a quiet room.

**Every talk or n8n run requires freshly entered context** before microphone access. Describe situation, objective and desired feedback in one line (1–1200 characters). No default, saved history or automatic learning. For example:

- אני מתכונן לראיון SQL. תן רמז אחד לשיפור התשובה שלי בלי לפתור במקומי.
- אני מתרגל הסבר לילד בן שבע. הצע ניסוח פשוט יותר לדוגמה שאומר.

Press Enter when ready in talk, wait for Speak now, speak for up to eight seconds and listen. To compare behavior, repeat the same question with different context. Verify the answer follows the current goal without referencing the prior one. Each process exits after one turn. Use Ctrl+C to cancel locally. It cannot recall a request already sent.

## Visual debugging in local n8n

1. Start native n8n on Windows, outside Docker. In a separate PowerShell window set `$env:N8N_LISTEN_ADDRESS="127.0.0.1"` and run `n8n.cmd start`. If already running locally, reuse it.
2. Open http://127.0.0.1:5678 and import docs/voice.n8n.json from file once. Leave it manual. No Execute Command, custom nodes or Python runner required.
3. In the checkout run `& .\.venv\Scripts\python.exe -m mosaic_core.voice n8n` with any port/profile overrides. Enter fresh context in the terminal. Wait for Armed, then click Execute Workflow within 120 seconds. Recording starts at the record node. Watch the terminal.
4. Each HTTP node returns only stage and milliseconds. On error inspect the terminal, restart Python with a new context and rerun the whole workflow. Never retry a single node. No listener survives a normal completed turn.

The adapter binds only to 127.0.0.1:18761. Its stage order, Host, Origin and custom header checks are not authentication. Other local processes could initiate capture while armed. Use direct talk on a shared machine. Do not expose either service.

## Data and troubleshooting

- Audio stays on the machine for ASR. The context and transcript go to the configured Codex service (normally cloud) via stdin. No raw audio is passed to Codex. Ephemeral mode, a temporary working directory, ignored user config, read-only sandbox and disabled shell reduce exposure. Provider policies still apply. Use non-sensitive examples. VoiceBox may store replies and generated audio in its history.
- CUDA failure: check nvidia-smi, the VC++ runtime, available VRAM and pip check. No CPU fallback. Close GPU-heavy apps. The venv supplies CUDA 12 cuBLAS and cuDNN 9 DLLs on the Python process PATH.
- Codex failure: check `codex login status`, `codex exec --help`, writable Codex home and connectivity. If flags are missing update the CLI. Raw stderr is intentionally withheld because it can contain the prompt.
- Connection refused: confirm the port at local /docs. HTTP 422 or failed generation: inspect VoiceBox history, verify Hebrew and chatterbox support and pre-download the model in VoiceBox. Timeout does not cancel server jobs. Check history before retry. Audio errors: inspect `& $python -m sounddevice` and default device support for mono 16 kHz input.
- Remove the imported workflow if unwanted. Switching branches leaves installed extras and model caches in place. Keep the shared venv, profiles and caches unless you deliberately choose to remove them.

## Interface evidence and test report

Reviewed [ivrit-ai CT2](https://huggingface.co/ivrit-ai/whisper-large-v3-turbo-ct2), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [Codex exec](https://developers.openai.com/codex/noninteractive/), [VoiceBox models](https://github.com/jamiepine/voicebox/blob/main/backend/models.py) and [routes](https://github.com/jamiepine/voicebox/tree/main/backend/routes). The older public /generate page restricts language to en/zh. This experiment targets the newer POST /generate schema, GET /profiles, GET /history/{id} and GET /audio/{id}. No assumption that an installed older server supports Hebrew.

Linux, Python 3.12.16, 2026-12-12:

| Check | Evidence |
|---|---|
| python -m pytest -q | 22 passed including 3 existing regression tests with required fixtures from pinned contracts 801ca4735a9ef0ecf0a04ac325847cb63358b6d7. Voice tests use doubles, real WAV encoding/decoding and two contexts. Install voice extras to avoid skips. |
| n8n 2.50.9 CLI | Imported the JSON and executed all five actual loopback HTTP requests in order, each 200. Stage functions replaced with counters. Internal Python runner unavailable and unused. |
| VoiceBox request | Serialized request validated against upstream GenerationRequest and EffectConfig using Pydantic. No live server here. |
| Python / Windows | compileall passed. PowerShell parsed with tree-sitter only. Checked Windows wheel contents for cuBLAS, cuDNN and CT2. No Windows execution. |
| Codex | 0.172.0-alpha.2 help and login status checked. Real exec of synthetic prompt failed during startup on read-only Codex home. No model response verified. |
| Desktop gate | No CUDA device, PortAudio or desktop VoiceBox available. Installer, model download, real Hebrew inference, TTS, microphone, speakers and full live turn remain unverified. Run check then talk and n8n on the RTX 4070 before review. |

No claim of real voice end-to-end success or persistent Second Brain improvement.
