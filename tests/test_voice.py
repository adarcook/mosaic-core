"""Offline checks. All external voice services here are doubles."""
from importlib.util import find_spec
import io
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

from mosaic_core import voice

httpx = pytest.importorskip("httpx")
sf = pytest.importorskip("soundfile")
np = pytest.importorskip("numpy")


@pytest.mark.skipif(find_spec("faster_whisper") is None, reason="Voice extra not installed")
def test_asr_runtime_imports():
    # A missing transitive dependency must fail, not skip, on Windows.
    import ctranslate2
    from faster_whisper import WhisperModel

    assert callable(ctranslate2.get_cuda_device_count)
    assert callable(WhisperModel)


@pytest.mark.skipif(find_spec("faster_whisper") is None, reason="Voice extra not installed")
def test_loopback_wav_decodes_at_asr_rate():
    from faster_whisper.audio import decode_audio

    wav = io.BytesIO()
    tone = 0.5 * np.sin(2 * np.pi * 440 * np.arange(24000) / 24000)
    sf.write(wav, tone, 24000, format="WAV")
    wav.seek(0)
    samples = decode_audio(wav, sampling_rate=voice.RATE)
    assert samples.shape == (voice.RATE,)
    assert np.max(np.abs(samples)) > 0.4


def test_asr():
    def recognize(audio, **kwargs):
        assert kwargs["language"] == "he" and kwargs["vad_filter"]
        return iter(SimpleNamespace(text=t) for t in audio), None

    model = SimpleNamespace(transcribe=recognize)
    assert voice.transcribe(model, [" שלום", "עולם "]) == "שלום עולם"
    with pytest.raises(RuntimeError, match="No speech"):
        voice.transcribe(model, [])


@pytest.mark.parametrize("reply", ["שלום", "", "hello", "א" * 801])
def test_codex_boundary(monkeypatch, reply):
    transcript = "שלום & echo %PATH%"
    monkeypatch.setattr(voice, "codex_command", lambda: ["codex"])

    def run(args, **kwargs):
        assert transcript not in str(args)
        data = json.loads(kwargs["input"].decode().splitlines()[-1])
        assert data == {"context": "תרגול ראיון", "transcript": transcript}
        assert not kwargs.get("shell") and "read-only" in args
        Path(args[-2]).write_text(reply, encoding="utf-8")
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(subprocess, "run", run)
    if reply == "שלום":
        assert voice.answer(transcript, "תרגול ראיון") == reply
    else:
        with pytest.raises(RuntimeError):
            voice.answer(transcript, "תרגול ראיון")


def test_profiles():
    profiles = [{"name": "test", "id": "a"}]
    with httpx.Client(transport=httpx.MockTransport(
        lambda req: httpx.Response(200, json=profiles)
    ), base_url="http://test") as client:
        assert voice.select_profile(client, None) == "a"
        profiles.append({"name": "two", "id": "b"})
        assert voice.select_profile(client, "b") == "b"
        with pytest.raises(RuntimeError):
            voice.select_profile(client, None)


@pytest.mark.parametrize("status", ["completed", "generating", "failed", "timeout", "silent"])
def test_voicebox_double(status, monkeypatch):
    monkeypatch.setattr(voice.time, "sleep", lambda seconds: None)
    wav = io.BytesIO()
    sf.write(wav, np.zeros(80) if status == "silent" else np.ones(80), 24000, format="WAV")
    paths = []

    def handle(req):
        paths.append(req.url.path)
        if req.url.path == "/generate":
            assert req.method == "POST"
            assert json.loads(req.content) == dict(profile_id="a", engine="chatterbox",
                                                   language="he", text="שלום")
            state = {"timeout": "generating", "silent": "completed"}.get(status, status)
            return httpx.Response(200, json={"id": "x", "status": state})
        if req.url.path == "/history/x":
            return httpx.Response(200, json={"id": "x", "status": "completed"})
        assert req.url.path == "/audio/x"
        return httpx.Response(200, content=wav.getvalue())

    with httpx.Client(transport=httpx.MockTransport(handle), base_url="http://test") as client:
        if status in ("failed", "silent", "timeout"):
            with pytest.raises(TimeoutError if status == "timeout" else RuntimeError):
                voice.synthesize(client, "a", "שלום", timeout=0)
        else:
            samples, rate = voice.synthesize(client, "a", "שלום")
            assert len(samples) == 80 and rate == 24000
            assert ("/history/x" in paths) == (status == "generating")


@pytest.mark.parametrize("context", ["", "   ", "א" * 1201])
def test_context_required_before_codex(context):
    with pytest.raises(ValueError, match="new context"):
        voice.answer("שלום", context)


@pytest.mark.parametrize("mode", ["talk", "n8n"])
def test_new_context_on_each_start(mode, monkeypatch):
    monkeypatch.setattr(voice.sys, "argv", ["voice", mode])
    monkeypatch.setattr("builtins.input", lambda prompt: "")
    with pytest.raises(ValueError, match="new context"):
        voice.main()


@pytest.mark.parametrize("mode", ["talk", "check", "mismatch"])
def test_orchestration(monkeypatch, mode):
    """Full direct orchestration with synthetic audio and stand-in services."""
    events = []
    responses = iter(["ראיון", "", "גיטרה", ""])
    devices = SimpleNamespace(
        check_input_settings=lambda **kw: None,
        check_output_settings=lambda **kw: None,
        rec=lambda *a, **kw: np.ones(100),
        play=lambda audio, rate, **kw: events.append("play"),
    )
    monkeypatch.setitem(voice.sys.modules, "sounddevice", devices)
    monkeypatch.setattr("builtins.input", lambda prompt: next(responses))
    command = "talk" if mode == "talk" else "check"
    monkeypatch.setattr(voice.sys, "argv", ["voice", command])
    monkeypatch.setattr(voice, "select_profile", lambda *args: "sample")
    monkeypatch.setattr(voice, "codex_command", lambda: ["codex"])
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: None)
    monkeypatch.setattr(voice, "load_asr", lambda: None)
    monkeypatch.setattr(voice, "transcribe", lambda model, audio: "שלום")
    monkeypatch.setattr(voice, "answer", lambda text, ctx: events.append((text, ctx)) or "היי")
    monkeypatch.setattr(voice, "synthesize", lambda *args: (np.ones(10), 24000))
    if command == "check":
        monkeypatch.setattr(voice, "answer", lambda *args: "שלום עולם")
        def recognize(model, wav):
            assert sf.info(wav).samplerate == 24000
            return "שלום עולם" if mode == "check" else "לא מתאים"

        monkeypatch.setattr(voice, "transcribe", recognize)
        if mode == "mismatch":
            with pytest.raises(RuntimeError, match="two Hebrew words"):
                voice.main()
        else:
            voice.main()
        assert events == ["play"]
        return

    voice.main()
    voice.main()
    assert events == [("שלום", "ראיון"), "play", ("שלום", "גיטרה"), "play"]
