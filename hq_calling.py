"""Voice helper for the HQ Calling mod.

The game server (same machine) sends a text to POST /say and gets back "id pieces milliseconds".
Players download the finished line as text pieces from GET /v/<id>/<piece>.
"""
import argparse, base64, collections, io, secrets, threading, wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

OUT_RATE = 11025        # enough for radio sound, keeps downloads small
PIECE = 60000           # characters per download, must be a multiple of 4
MAX_TEXT_BYTES = 1200
KEEP_CLIPS = 20

clips = collections.OrderedDict()
lock = threading.Lock()


def radio(voice, rate):
    """Speech (floats) -> radio message with a click and static at both ends, at OUT_RATE."""
    n = len(voice)
    spectrum = np.fft.rfft(voice)
    freq = np.fft.rfftfreq(n, 1 / rate)
    spectrum[(freq < 350) | (freq > 3200)] = 0
    m = int(n * OUT_RATE / rate)
    voice = np.fft.irfft(spectrum[: m // 2 + 1], m)
    voice = np.tanh(3 * voice / (np.abs(voice).max() + 1e-9))

    rng = np.random.default_rng()
    def static(seconds, level):
        return level * rng.standard_normal(int(seconds * OUT_RATE))
    def click():
        t = np.arange(int(0.03 * OUT_RATE)) / OUT_RATE
        return 0.6 * np.sin(2 * np.pi * 900 * t) * np.exp(-t * 120)

    voice = 0.75 * voice + static(m / OUT_RATE + 1, 0.012)[:m]
    sound = np.concatenate([click(), static(0.18, 0.10), voice, static(0.25, 0.12), click()])
    return (np.clip(sound, -1, 1) * 32000).astype("<i2")


def make_wav(tts, text):
    chunks = list(tts.synthesize(text))
    raw = b"".join(c.audio_int16_bytes for c in chunks)
    if not raw:
        raise ValueError("no speech in this text")
    sound = radio(np.frombuffer(raw, "<i2") / 32768, chunks[0].sample_rate)
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(OUT_RATE)
        w.writeframes(sound.tobytes())
    return out.getvalue(), int(1000 * len(sound) / OUT_RATE)


class Handler(BaseHTTPRequestHandler):
    tts = None
    timeout = 20

    def reply(self, code, text):
        body = text.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parts = self.path.strip("/").split("/")
        if parts == ["health"]:
            return self.reply(200, "ok")
        if len(parts) == 3 and parts[0] == "v" and parts[2].isdecimal():
            with lock:
                pieces = clips.get(parts[1], [])
            if int(parts[2]) < len(pieces):
                return self.reply(200, pieces[int(parts[2])])
        self.reply(404, "not found")

    def body(self):
        """The request text, or b"" if it is missing, broken or too long. The game sends it in chunks."""
        try:
            if "chunked" not in self.headers.get("Transfer-Encoding", "").lower():
                size = int(self.headers.get("Content-Length", 0))
                return self.rfile.read(size) if 0 < size <= MAX_TEXT_BYTES else b""
            data = b""
            while size := int(self.rfile.readline(20).split(b";")[0], 16):
                if size < 0 or len(data) + size > MAX_TEXT_BYTES:
                    return b""
                data += self.rfile.read(size)
                self.rfile.readline(3)
            return data
        except ValueError:
            return b""

    def do_POST(self):
        # Only the game server on this machine may ask for new lines
        if self.client_address[0] != "127.0.0.1" or self.path.strip("/") != "say":
            return self.reply(403, "forbidden")
        body = self.body()
        if not body:
            print("refused a request:", dict(self.headers), flush=True)
            return self.reply(400, "bad text length")
        text = " ".join(body.decode("utf-8", "replace").replace("\0", " ").split())
        try:
            with lock:
                wav, ms = make_wav(self.tts, text)
                data = base64.b64encode(wav).decode()
                pieces = [data[i:i + PIECE] for i in range(0, len(data), PIECE)]
                clip = secrets.token_hex(8)
                clips[clip] = pieces
                while len(clips) > KEEP_CLIPS:
                    clips.popitem(last=False)
        except Exception as e:
            print("could not make the voice:", e, flush=True)
            return self.reply(500, "voice failed")
        print(f"made {clip}: {ms} ms, {len(pieces)} pieces", flush=True)
        self.reply(200, f"{clip} {len(pieces)} {ms}")

    def log_message(self, *args):
        pass


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="en_US-joe-medium.onnx")
    p.add_argument("--host", default="0.0.0.0")
    p.add_argument("--port", type=int, default=18765)
    p.add_argument("--test", metavar="TEXT", help="write test.wav and exit")
    a = p.parse_args()

    from piper_tts import PiperVoice
    Handler.tts = PiperVoice.load(a.model)
    if a.test:
        wav, ms = make_wav(Handler.tts, a.test)
        with open("test.wav", "wb") as f:
            f.write(wav)
        return print(f"test.wav written, {ms} ms")

    print(f"ready on {a.host}:{a.port}", flush=True)
    ThreadingHTTPServer((a.host, a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
