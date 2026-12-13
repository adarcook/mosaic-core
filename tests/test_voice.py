"""Offline checks. All external voice services here are doubles."""
from importlib.util import find_spec
import io
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

from mosaic_core import voice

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


def test_windows_cli_selects_utf8_once(monkeypatch):
    args = ["voice", "talk", "--seconds", "12"]
    fake_sys = SimpleNamespace(platform="win32", flags=SimpleNamespace(utf8_mode=0),
                               executable="python.exe", argv=args)
    monkeypatch.setattr(voice, "sys", fake_sys)
    calls = []
    monkeypatch.setattr(subprocess, "call", lambda cmd: calls.append(cmd) or 7)
    monkeypatch.setattr(voice, "main", lambda: calls.append("main"))

    with pytest.raises(SystemExit) as result:
        voice.cli()
    assert result.value.code == 7
    assert calls == [["python.exe", "-X", "utf8", "-m", "mosaic_core.voice", *args[1:]]]
    fake_sys.flags.utf8_mode = 1
    voice.cli()
    assert calls[-1] == "main"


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


def test_hebrew_synthesis():
    def speak(text, lang):
        assert (text, lang) == ("שלום", "he")
        return np.ones(80), 24000

    samples, rate = voice.synthesize(SimpleNamespace(synthesize=speak), "שלום")
    assert rate == 24000
    np.testing.assert_array_equal(samples[:80], np.ones(80))
    np.testing.assert_array_equal(samples[80:], np.zeros(rate // 2))


@pytest.mark.parametrize("samples", [[], [0, 0], [np.nan], [np.inf]])
def test_reject_invalid_audio(samples):
    engine = SimpleNamespace(synthesize=lambda text, lang: (np.array(samples), 24000))
    with pytest.raises(RuntimeError, match="BlueTTS"):
        voice.synthesize(engine, "שלום")


def test_preview_skips_asr_codex_and_mic(monkeypatch):
    played = []
    device = SimpleNamespace(
        query_devices=lambda kind: {"name": "speaker"},
        play=lambda samples, rate, blocking: played.append((rate, blocking)),
    )
    monkeypatch.setitem(voice.sys.modules, "sounddevice", device)
    monkeypatch.setattr(voice.sys, "argv", ["voice", "preview"])
    engine = SimpleNamespace(synthesize=lambda text, lang: (np.ones(80), 24000))
    monkeypatch.setattr(voice, "load_tts", lambda: engine)
    voice.main()
    assert played == [(24000, True)]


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


@pytest.mark.parametrize("mode", ["talk", "check", "mismatch", "n8n"])
def test_orchestration(monkeypatch, mode):
    """Full direct orchestration with synthetic audio and stand-in services."""
    events = []
    responses = iter(["ראיון", "", "גיטרה", ""])
    devices = SimpleNamespace(
        query_devices=lambda kind: {"name": "speaker"},
        check_input_settings=lambda **kw: None,
        check_output_settings=lambda **kw: None,
        rec=lambda *a, **kw: np.ones(100),
        play=lambda audio, rate, **kw: events.append("play"),
    )
    monkeypatch.setitem(voice.sys.modules, "sounddevice", devices)
    monkeypatch.setattr("builtins.input", lambda prompt: next(responses))
    command = "check" if mode == "mismatch" else mode
    monkeypatch.setattr(voice.sys, "argv", ["voice", command])
    monkeypatch.setattr(voice, "load_tts", lambda: None)
    monkeypatch.setattr(voice, "codex_command", lambda: ["codex"])
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: None)
    monkeypatch.setattr(voice, "load_asr", lambda: None)
    monkeypatch.setattr(voice, "transcribe", lambda model, audio: "שלום")
    monkeypatch.setattr(voice, "answer", lambda text, ctx: events.append((text, ctx)) or "היי")
    monkeypatch.setattr(voice, "synthesize", lambda *args: (np.ones(10), 24000))
    if command == "n8n":
        from mosaic_core import voice_n8n
        from unittest.mock import Mock

        serve = Mock(side_effect=verify_workflow)
        monkeypatch.setattr(voice_n8n, "serve", serve)
        voice.main()
        serve.assert_called_once()
        return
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


def verify_workflow(steps):
    workflow = json.loads((Path(__file__).parents[1] / "docs/voice.n8n.json").read_text())
    nodes = {node["name"]: node for node in workflow["nodes"]}
    assert list(steps) == ["record", "asr", "codex", "tts", "play"]
    previous = "Start"
    for name in steps:
        edge = workflow["connections"][previous]["main"][0][0]
        assert edge["node"] == name
        params = nodes[name]["parameters"]
        assert params["url"] == "http://127.0.0.1:18761/" + name
        assert params["method"] == "POST"
        if name in ("record", "asr"):
            assert params["options"]["timeout"] > voice.MAX_SECONDS * 1000
        previous = name


@pytest.mark.parametrize("mode", ["talk", "n8n"])
@pytest.mark.parametrize("seconds", [120, 300, 600, 1800])
def test_lecture_review(monkeypatch, mode, seconds):
    from unittest.mock import Mock
    from mosaic_core import voice_n8n

    sd = SimpleNamespace(query_devices=lambda kind: {"name": "default"},
                         check_input_settings=Mock(), check_output_settings=Mock(),
                         rec=Mock(return_value=np.zeros(10)), play=Mock(), get_status=lambda: None)
    monkeypatch.setitem(voice.sys.modules, "sounddevice", sd)
    monkeypatch.setattr(voice.sys, "argv", ["voice", mode, "--seconds", str(seconds), "--review"])
    monkeypatch.setattr(voice, "codex_command", lambda: ["codex"])
    monkeypatch.setattr(subprocess, "run", Mock())
    monkeypatch.setattr(voice, "load_asr", Mock())
    monkeypatch.setattr(voice, "load_tts", Mock())
    monkeypatch.setattr(voice, "transcribe", Mock(return_value="הרצאה"))
    monkeypatch.setattr(voice, "answer", Mock(return_value="מדוע?"))
    samples = np.ones(80)
    monkeypatch.setattr(voice, "synthesize", Mock(return_value=(samples, 44100)))

    def dispatch(steps):
        value = None
        for step in steps.values():
            value = step(value)
        return value

    monkeypatch.setattr(voice_n8n, "serve", dispatch)
    def responses():
        yield "שאל שאלה אחת"
        if mode == "talk":
            yield ""
        sd.play.assert_called_once_with(samples, 44100, blocking=True)
        yield ""
        yield ""
        yield "q"

    inputs = responses()
    monkeypatch.setattr("builtins.input", lambda prompt: next(inputs))
    voice.main()
    sd.rec.assert_called_once()
    assert sd.rec.call_args.args[0] == seconds * voice.RATE
    voice.transcribe.assert_called_once()
    voice.answer.assert_called_once()
    voice.synthesize.assert_called_once()
    assert sd.play.call_count == 3
    assert all("device" not in call.kwargs for call in sd.play.call_args_list)
    assert all(call.args[0] is samples for call in sd.play.call_args_list)


@pytest.mark.parametrize("seconds", ["1", "1801"])
def test_recording_bounds(monkeypatch, seconds):
    monkeypatch.setattr(voice.sys, "argv", ["voice", "talk", "--seconds", seconds])
    with pytest.raises(SystemExit) as error:
        voice.main()
    assert error.value.code == 2


def test_live_lecture(monkeypatch):
    """Use the real worker and queue. Inject new audio during both Codex and review."""
    from contextlib import contextmanager
    from threading import Event

    ready = Event()
    questions = []
    lengths = []
    stream = SimpleNamespace(PortAudioError=RuntimeError)

    def emit(number):
        stream.callback(np.full((8000, 1), number, dtype="float32"), 8000, None, None)

    @contextmanager
    def open_stream(**kwargs):
        stream.callback = kwargs["callback"]
        assert kwargs["blocksize"] == 8000
        yield

    def recognize(model, audio, allow_silence):
        assert allow_silence
        lengths.append(len(audio))
        ready.set()
        return " ".join(str(int(n)) for n in audio[::8000] if n)

    def ask(text, context, *, lecture):
        assert lecture and context == "מתמטיקה"
        questions.append(text)
        emit(3)
        return "מדוע?"

    def commands():
        emit(0)
        yield ""  # Silence does not call Codex.
        ready.clear()
        for _ in range(24):
            emit(1)
        assert ready.wait(3)  # Transcription starts before the question request.
        emit(2)
        yield ""
        yield ""
        yield "q"

    commands_iter = commands()
    stream.InputStream = open_stream
    monkeypatch.setattr("builtins.input", lambda prompt: next(commands_iter))
    monkeypatch.setattr(voice, "transcribe", recognize)
    monkeypatch.setattr(voice, "answer", ask)
    monkeypatch.setattr(voice, "synthesize", lambda engine, text: text)
    monkeypatch.setattr(voice, "review_audio", lambda sd, audio: emit(4))
    voice.lecture_session(stream, None, None, "מתמטיקה")
    first = "1 " * 24 + "2"
    assert questions == [first, first + " 3 4"]
    assert lengths == [8000, 192000, 8000, 16000]


def test_lecture_worker_error_stops_question(monkeypatch):
    from contextlib import contextmanager

    @contextmanager
    def open_stream(**kwargs):
        kwargs["callback"](np.ones((8000, 1)), 8000, None, None)
        yield

    def fail(*args, **kwargs):
        raise RuntimeError("ASR failure")

    monkeypatch.setattr(voice, "transcribe", fail)
    monkeypatch.setattr("builtins.input", lambda prompt: "")
    with pytest.raises(RuntimeError, match="ASR failure"):
        voice.lecture_session(SimpleNamespace(InputStream=open_stream), None, None, "הרצאה")


def test_lecture_selects_mic_and_speaker_once(monkeypatch):
    from unittest.mock import Mock

    inputs = iter(["", "1", "3"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(inputs))
    devices = [dict(name=name, hostapi=0, max_input_channels=int(i < 2),
                    max_output_channels=int(i >= 2))
               for i, name in enumerate(["muted", "headset mic", "headphones", "speakers"])]
    sd = SimpleNamespace(
        query_devices=lambda: devices, query_hostapis=lambda: [{"name": "MME"}],
        default=SimpleNamespace(device={"input": 0, "output": 2}),
        rec=Mock(side_effect=[np.zeros(10), np.ones(10) * 0.05]),
        check_output_settings=Mock(), PortAudioError=RuntimeError,
    )
    voice.setup_lecture_audio(sd)
    assert [call.kwargs["device"] for call in sd.rec.call_args_list] == [0, 1]
    assert sd.default.device == (1, 3)
    assert sd.check_output_settings.call_args.kwargs["device"] == 3
    played = []
    sd.get_status = lambda: None
    sd.play = lambda *args, **kwargs: played.append(sd.default.device)
    commands = iter(["", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(commands))
    voice.review_audio(sd, (np.ones(10), 44100))
    assert played == [(1, 3), (1, 3)]


def test_long_question_plays_through_last_word(monkeypatch):
    question = ("אם כל האפסים הלא טריוויאליים נמצאים על הקו הקריטי, "
                "כיצד המידע הזה מאפשר לנו לשפר את ההערכה של מספר הראשוניים "
                "עד גבול נתון, ומה עדיין לא נוכל להסיק על הפער בין שני ראשוניים עוקבים?")
    chunks = []

    def speak(text, lang):
        chunks.append(text)
        return np.full(100, len(chunks), dtype="float32"), 1000

    audio = voice.synthesize(SimpleNamespace(synthesize=speak), question)
    assert len(chunks) > 1 and all(len(c) <= 96 for c in chunks)
    assert " ".join(chunks) == question
    assert chunks[0].endswith(",")
    speech_end = 100 * (2 * len(chunks) - 1)
    assert audio[0][speech_end - 1] == len(chunks)
    np.testing.assert_array_equal(audio[0][speech_end:], np.zeros(500))
    played = []
    sd = SimpleNamespace(play=lambda samples, rate, blocking: played.append(samples), get_status=lambda: None)
    commands = iter(["", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(commands))
    voice.review_audio(sd, audio)
    assert len(played) == 2 and played[0] is played[1] is audio[0]


def test_playback_warns_of_dropped_audio(monkeypatch, capsys):
    sd = SimpleNamespace(play=lambda *args, **kw: None,
                         get_status=lambda: SimpleNamespace(output_underflow=True))
    monkeypatch.setattr("builtins.input", lambda _: "q")
    voice.review_audio(sd, (np.ones(80), 24000))
    assert "Output underflow" in capsys.readouterr().out

@pytest.mark.parametrize("rate", [24000, 44100])
def test_custom_preview_preserves_last_sample(monkeypatch, rate):
    question = "איך נוכל לדעת שהיא עובדת אם עדיין לא בדקנו אותה?"
    def speak(text, lang):
        assert text == question and lang == "he"
        return np.array([0, 0.75], dtype="float32"), rate

    played = []
    sd = SimpleNamespace(query_devices=lambda kind: {"name": "speaker"},
                         play=lambda samples, hz, blocking: played.append(samples))
    monkeypatch.setitem(voice.sys.modules, "sounddevice", sd)
    monkeypatch.setattr(voice.sys, "argv", ["voice", "preview", "--prompt-text"])
    monkeypatch.setattr("builtins.input", lambda prompt: question)
    monkeypatch.setattr(voice, "load_tts", lambda: SimpleNamespace(synthesize=speak))
    voice.main()
    assert len(played) == 1 and played[0][1] == 0.75
    np.testing.assert_array_equal(played[0][2:], np.zeros(rate // 2))


@pytest.fixture(autouse=True)
def isolated_output(monkeypatch):
    monkeypatch.delenv("MOSAIC_INPUT_DEVICE", raising=False)
    monkeypatch.delenv("MOSAIC_OUTPUT_DEVICE", raising=False)


@pytest.mark.parametrize("choice", ["6", "Headphones (Test) (MME)", "0", "9"])
def test_output_override_preserves_microphone(choice):
    from unittest.mock import Mock

    devices = [dict(name="mic", max_output_channels=0)] * 6
    devices.append(dict(name="Headphones (Test)", max_output_channels=2, hostapi=0))
    sd = SimpleNamespace(query_devices=lambda: devices, check_output_settings=Mock(),
                         query_hostapis=lambda: [{"name": "MME"}],
                         default=SimpleNamespace(device={"input": 2, "output": 4}))
    if choice in ("0", "9"):
        with pytest.raises(ValueError):
            voice.select_device(sd, "output", choice)
        assert sd.default.device["output"] == 4
    else:
        voice.select_device(sd, "output", choice)
        assert sd.default.device == {"input": 2, "output": 6}

def test_separate_lecture_devices_without_prompts():
    from unittest.mock import Mock

    devices = [dict(name=name, max_input_channels=i == 0, max_output_channels=i == 1, hostapi=0)
               for i, name in enumerate(["Headset Microphone (Example", "Speakers (Example)"])]
    sd = SimpleNamespace(query_devices=lambda: devices, query_hostapis=lambda: [{"name": "MME"}],
                         default=SimpleNamespace(device={}), check_input_settings=Mock(),
                         check_output_settings=Mock(), rec=Mock(return_value=np.ones(10)))
    voice.select_device(sd, "input", "Headset Microphone (Example (MME)")
    voice.select_device(sd, "output", "Speakers (Example) (MME)")
    voice.setup_lecture_audio(sd, input_selected=True, output_selected=True)
    assert sd.default.device == {"input": 0, "output": 1}
    assert sd.rec.call_args.kwargs["device"] == 0
