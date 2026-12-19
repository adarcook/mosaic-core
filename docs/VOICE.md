# Hebrew desktop voice experiment · Windows 11

Talk and n8n use one turn per process. Lecture keeps listening between questions. Type a fresh context, speak, then hear a short answer. The local microphone feeds ivrit-ai CT2 on CUDA. Codex CLI processes the text. BlueTTS 2.5 and RenikudPlus run locally on CPU and play through the selected lecture output or the Windows default in other modes. No VoiceBox server, voice profile or cloning is involved. Existing VoiceBox data stays untouched. The experiment is independent of Android, Firebase and the memory roadmap.

Set the microphone independently with `--input-device` or MOSAIC_INPUT_DEVICE using its index or exact label. The lecture signal check still runs. Use `--output-device 6` or an exact label such as `--output-device "Speakers (Example) (MME)"` in any mode. Set MOSAIC_OUTPUT_DEVICE in the terminal to reuse it across commands. An explicit flag takes precedence. This skips the lecture speaker prompt and keeps microphone selection separate. Missing or ambiguous outputs stop playback.

## Upgrade an existing voice checkout

From the experiment/second-brain-voice branch in PowerShell:

```powershell
git pull --ff-only
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -e ".[voice]"
& $python -m mosaic_core.voice preview
```

Use `& $python -m mosaic_core.voice preview --prompt-text` to paste a specific sentence for local playback without Codex. The output includes 500 ms of trailing silence to accommodate buffered devices. This cannot restore words omitted during synthesis.

Preview speaks a fixed Hebrew sentence and prints the selected speaker. It never calls Codex, starts the microphone or loads Whisper. The first run downloads roughly 1.5 GB of TTS assets into the Hugging Face cache. Wait for downloads to finish. If silent, check the printed Windows output and volume mixer, select the intended default device and run preview again. List devices with `& $python -m sounddevice`. Old --profile and --port arguments no longer apply.

## First install only

Use Git, Python 3.12 x64 with the py launcher, current NVIDIA driver, Microsoft Visual C++ x64 runtime and Node 24 LTS with npm. Enable desktop microphone access. Allow several GB for wheels and models. The installer reuses Core setup-windows.ps1 and .venv. It installs missing Codex globally via npm, checks dependencies, runs tests and invokes check. Login via `codex login` if prompted and retry check. If you already have the checkout, skip cloning.

```powershell
git clone -b experiment/second-brain-voice --recurse-submodules https://github.com/adarcook/mosaic-core.git
cd mosaic-core
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\install-voice.ps1 -WithN8n
```

Bypass is process-only. Omit -WithN8n to skip the optional global n8n install. n8n 2.50.9 requires Node >=24. Existing installations are reused. A failed optional install does not block direct talk. Add -Talk to start a turn after check.

## Verify and talk

```powershell
$python = ".\.venv\Scripts\python.exe"
& $python -m mosaic_core.voice check
& $python -m mosaic_core.voice talk --seconds 8
```

Check sends a fixed diagnostic request to Codex, synthesizes the reply, plays it and transcribes the generated WAV on CUDA. Two distinct Hebrew words must match. Listen for clarity. The loopback cannot verify physical output or microphone capture.

Every talk or n8n run asks for a new one-line context (1–1200 characters). Describe the situation, goal and feedback style. For example:

- אני מתכונן לראיון SQL. תן רמז אחד לשיפור התשובה שלי בלי לפתור במקומי.
- אני מתרגל הסבר לילד בן שבע. הצע ניסוח פשוט יותר לדוגמה שאומר.

Press Enter in talk, wait for Speak now, record for the selected duration and listen. Use --seconds 2 through 1800 (default 8). A full 30-minute mono float32 recording at 16 kHz uses 115.2 MB before ASR working memory. Audio stays in RAM without checkpoints. Start with 600 seconds for a lecture. No persistent memory or automatic learning. Ctrl+C stops local work but cannot recall a request already sent.

## Live lecture (direct CLI)

```powershell
.\.venv\Scripts\python.exe -X utf8 -m mosaic_core.voice lecture
```

Enter a fresh context such as “הרצאה על השערת רימן. התמקד בקשר שבין האפסים של פונקציית זטא להתפלגות המספרים הראשוניים, רק אם המרצה הזכיר אותו.” Select a microphone and speaker once per lecture. Enter accepts the listed default. A two-second local input check measures peak level and discards the sample. Silence prompts another selection. A nonzero level does not guarantee speech. The choices affect only this process. Lecture capture starts at Listening. Use only where recording and sending the transcript to Codex are allowed.

- Enter requests one question. The ASR worker processes 12-second chunks, flushes pending audio up to the last delivered half-second block and sends the accumulated transcript and context to Codex. No previous generated answers are added. Every request resends the transcript. Very long lectures may exceed model context or time limits.
- The terminal shows the generated question and audio duration. BlueTTS processes up to 96 characters at a time and joins all parts before playback. Output underflow indicates a playback gap. Enter replays the same assembled audio.
- The stream stays open during generation and review. Questions and replays play automatically on the chosen speaker. Select headphones instead for private listening. Enter repeats and q leaves review. At the listening prompt, Enter asks again and q ends the session. Ctrl+C cancels. A request already sent cannot be recalled.
- There is no fixed duration. Pending raw audio is bounded to about a minute plus the current chunk. Overrun or ASR failure stops capture with a warning. Press Enter to leave a pending prompt. No file or recovery checkpoint is written. Exiting discards unsent audio and text.
- Chunk boundaries may split words. The microphone may pick up speaker playback. Ensure the mic hears the lecturer. Audio routed only to headphones is not captured internally. This mode does not use n8n or --seconds.

## Fixed-duration lecture review

```powershell
& $python -m mosaic_core.voice talk --seconds 120 --review
```

Enter a fresh context such as “הקשב למקטע על השערת רימן. נסח שאלה אחת קצרה למרצה על טענה שנאמרה במקטע, בלי לענות עליה. אם חסר מידע, אמור זאת.” Use only where recording and sending the transcript to Codex are permitted. The default microphone must hear the lecture. Recording runs for the entire interval before transcription begins.

With --review the first playback is automatic on the default output. Enter repeats it. Use q to exit and release the in-memory audio. Replays never re-record, contact Codex or synthesize again. This does not inject audio into a meeting microphone.

The same flags work with n8n. The play node hands off to the local terminal and the workflow closes before playback, so the replay prompt has no HTTP timeout. Reimport docs/voice.n8n.json for longer turns. The previous record and asr requests timed out after 7 minutes each. The new timeout is 35 minutes per request. Allow enough time for the full workflow in your local n8n settings.

## Local n8n

1. Use native Windows n8n. Reuse your running instance or in a separate PowerShell window set `$env:N8N_LISTEN_ADDRESS="127.0.0.1"` and run `n8n.cmd start`.
2. At http://127.0.0.1:5678 import docs/voice.n8n.json. Replace the previous experiment workflow if imported. The old voicebox node has changed to tts at /tts. Keep the workflow manual. No Execute Command or Python runner required.
3. Run `& .\.venv\Scripts\python.exe -m mosaic_core.voice n8n` in the checkout. Enter fresh context. Wait for Armed and click Execute Workflow within 120 seconds. The stages are record, asr, codex, tts and play.
4. Each HTTP node returns stage and milliseconds only. Inspect the Python terminal on failure. Restart the whole turn with fresh context. The listener closes after one turn.

The adapter binds to 127.0.0.1:18761. Header and stage checks do not authenticate other local processes. Use direct talk on a shared machine. Do not expose either service.

## Data and troubleshooting

- ASR and TTS audio stay local. The context and transcript go to the configured Codex service (normally cloud) via stdin. Ephemeral mode, ignored user config, temporary working directory, read-only sandbox and disabled shell limit exposure. Use non-sensitive examples.
- On Windows the voice CLI starts Python in UTF-8 mode when needed because BlueTTS reads vocab.json with the default encoding. For older checkouts use `& $python -X utf8 -m mosaic_core.voice preview`. No system locale or model edits are needed.
- CUDA failure: check nvidia-smi, driver, available VRAM and pip check. No ASR CPU fallback. The venv supplies CUDA 12 cuBLAS and cuDNN 9 DLLs.
- Codex failure: check codex login status, codex exec --help, writable Codex home and connectivity. Update the CLI if flags are missing. Raw stderr can contain the prompt and is withheld.
- Model fetch failure: verify GitHub access for the pinned Python archive and Hugging Face access for initial downloads. Re-run preview to reuse the cache. No phone files are needed.
- For rollback use the previous Git revision of the experiment. Switching branches leaves installed extras and model caches in place.

## Implementation and validation

The [BlueTTS Python source](https://github.com/maxmelichov/BlueTTS/tree/0e38dbf08ed53f85863d1eab092bd9572c53a503), [acoustic model and libri_male_6209 style](https://huggingface.co/notmax123/BlueTTS2.5-onnx/tree/468da64b4a51795a7594a3637727dbaf876b6df2) and [RenikudPlus model](https://huggingface.co/notmax123/RenikudPlus/tree/679c56ca449d41873fb8ff7711ddf7563d28198f) follow the Android experiment. Python uses BlueTTS.synthesize with Hebrew normalization and default synthesis parameters. Output need not be sample-identical to Android.

### Validation · 2026-12-12

- Linux, Python 3.12.16. Editable install with dev and voice extras, pip check, 25 pytest tests and PowerShell syntax parsing passed. Verified availability of Windows wheels for the key new runtime dependencies.
- Real BlueTTS 2.5 generated two 44.1 kHz WAVs. Real ivrit-ai CT2 CPU INT8 transcribed the diagnostic as “שלום עולם זאת בדיקת שמע בעברית.” and the greeting as “שלום, קוראים לי מוזייק, איך אפשר לעזור לך היום?” (name spelling varied). Cached synthesis also succeeded with HF_HUB_OFFLINE=1. Recognition is not a human listening assessment.
- Replayed the updated workflow's five HTTP requests against the adapter. All returned 200 with real TTS, stubbed recording, ASR, Codex and playback. The renamed workflow has not been executed inside n8n here.
- Still pending on Windows: install, speaker and microphone, RTX 4070 transcription, live Codex round trip with BlueTTS, and n8n editor run. No roadmap completion claimed.

Live lecture validation: 38 pytest tests passed on Linux, including the actual queue and worker with synthetic input and stubbed inference. Windows headset capture during playback, sustained CUDA throughput and real Codex questions remain desktop checks.
