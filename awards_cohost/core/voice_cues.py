import json
import re
import select
import struct
import subprocess
import time
from contextlib import contextmanager


NEXT_AWARD_CUE = "next award"
INTRODUCE_CUE = "introduces"
REPORT_CATEGORIES_CUE = "report the awards category"
STOP_CUE = "stop"


def winner_requests(category: str) -> tuple[str, ...]:
    name = " ".join(re.findall(r"[^\W_]+(?:'[^\W_]+)*", category.casefold().replace("’", "'")))
    if not name:
        return ()
    names = (name, name[4:]) if name.startswith("the ") else (name,)
    return tuple(
        f"{polite}{verb} {article}winner of {category_name}{suffix}"
        for category_name in names
        for polite in ("", "can you please ")
        for verb in ("repeat", "say")
        for article in ("", "the ")
        for suffix in ("", " award category", " awards category")
    )


@contextmanager
def microphone(sample_rate: int, pulse_source: str | None):
    if pulse_source is not None:
        with subprocess.Popen(
            ["ffmpeg", "-nostdin", "-loglevel", "error", "-probesize", "32",
             "-analyzeduration", "0", "-f", "pulse", "-i", pulse_source,
             "-af", f"aresample={sample_rate},asetpts=N/SR/TB",
             "-ac", "1", "-ar", str(sample_rate), "-f", "s16le", "pipe:1"],
            stdout=subprocess.PIPE,
            bufsize=0,
        ) as recorder:
            try:
                def read(sample_count):
                    samples = bytearray()
                    deadline = time.monotonic() + 5.0
                    while len(samples) < sample_count * 2:
                        remaining = max(0.0, deadline - time.monotonic())
                        if not select.select([recorder.stdout], [], [], remaining)[0]:
                            raise RuntimeError(
                                f"No microphone audio from PulseAudio source '{pulse_source}' after 5 seconds. "
                                "Check the Windows input meter and microphone permissions."
                            )
                        chunk = recorder.stdout.read(sample_count * 2 - len(samples))
                        if not chunk:
                            raise RuntimeError("PulseAudio capture stopped. Check the Windows microphone and WSLg audio.")
                        samples.extend(chunk)
                    return samples, False

                yield read
            finally:
                if recorder.poll() is None:
                    recorder.kill()
        return

    from sounddevice import RawInputStream

    with RawInputStream(samplerate=sample_rate, channels=1, dtype="int16") as stream:
        yield stream.read


def wait_for_cue(model, expected: tuple[str, ...], *, pulse_source: str | None = None) -> str:
    from vosk import KaldiRecognizer

    sample_rate = 16000
    recognizer = KaldiRecognizer(model, sample_rate, json.dumps([*expected, "[unk]"]))
    print("Say: " + " or ".join(f'"{cue}"' for cue in expected if "winner of " not in cue), flush=True)
    print("Microphone: waiting for audio samples…", flush=True)
    next_report = 0.0
    peak = 0
    with microphone(sample_rate, pulse_source) as read:
        while True:
            samples, overflowed = read(4000)
            if overflowed:
                recognizer.Reset()
                continue
            pcm = bytes(samples)
            peak = max(peak, max((abs(sample) for (sample,) in struct.iter_unpack("<h", pcm)), default=0))
            if recognizer.AcceptWaveform(pcm):
                heard = json.loads(recognizer.Result()).get("text", "")
                if heard:
                    print(f'Microphone heard: "{heard}"', flush=True)
                if heard in expected:
                    return heard
            now = time.monotonic()
            if now >= next_report:
                status = "signal detected" if peak >= 128 else "quiet or muted"
                print(f"Microphone: receiving audio | peak {peak / 32768:.1%} | {status}", flush=True)
                next_report = now + 1.0
                peak = 0
