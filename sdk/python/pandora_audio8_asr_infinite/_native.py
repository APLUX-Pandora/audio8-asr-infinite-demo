"""Private ctypes mechanisms; use pandora_audio8_asr_infinite.ASRModel for task calls."""
import ctypes
import os
from collections import namedtuple
from pathlib import Path

import numpy as np

from pandora_runtime import load_library as load_runtime_library

from .types import hotwords_json

VOCABULARY_SIZE = 151936
LANG_ZH, LANG_EN = 0, 1
EOT_HORIZONS, EOT_CLASSES = 4, 8
ERRORS = {
    -1: "A8_ERR_ARG",
    -2: "A8_ERR_MODEL",
    -3: "A8_ERR_NPU",
    -4: "A8_ERR_FULL",
    -5: "A8_ERR_STATE",
    -6: "A8_ERR_INTERNAL",
    -7: "A8_ERR_UNSUPPORTED",
}

Token = namedtuple("Token", "id is_text audio_t eot")


class _Options(ctypes.Structure):
    _fields_ = [
        ("clock_ms", ctypes.c_int),
        ("lang", ctypes.c_int),
        ("roll_s", ctypes.c_double),
        ("stable_rows", ctypes.c_int),
        ("semantic_vad", ctypes.c_int),
        ("replay_max_s", ctypes.c_double),
    ]


class _Token(ctypes.Structure):
    _fields_ = [
        ("id", ctypes.c_int32),
        ("is_text", ctypes.c_int32),
        ("audio_t", ctypes.c_float),
        ("eot", ctypes.c_float * EOT_HORIZONS),
    ]


class _Info(ctypes.Structure):
    _fields_ = [
        ("sampling_rate", ctypes.c_int),
        ("samples_per_token", ctypes.c_int),
        ("clock_ms", ctypes.c_int),
        ("lang", ctypes.c_int),
        ("eot_horizons_s", ctypes.c_float * EOT_HORIZONS),
        ("num_delay_tokens", ctypes.c_int),
        ("streaming_pad_id", ctypes.c_int),
        ("default_tail_tokens", ctypes.c_int),
        ("roll_s", ctypes.c_double),
    ]


class _Stats(ctypes.Structure):
    _fields_ = [
        ("audio_fed_s", ctypes.c_double),
        ("n_tokens", ctypes.c_int64),
        ("lm_pos", ctypes.c_int64),
        ("lm_trims", ctypes.c_int32),
        ("soft_resets", ctypes.c_int32),
    ] + [
        (f"ms_{k}", ctypes.c_double)
        for k in ("mel", "tower_prep", "tower_npu", "tower_post", "projector_npu", "lm_prep", "lm_npu", "lm_post")
    ]


class A8Error(RuntimeError):
    """code: an A8_ERR_* value."""

    def __init__(self, code, msg):
        super().__init__(f"{'a8_create failed' if code is None else ERRORS.get(code, code)}: {msg}")
        self.code = code


def _load(library=None):
    explicit = library if library is not None else os.environ.get("AUDIO8_ASR_LIB")
    if explicit is not None:
        selected = Path(explicit).expanduser().resolve(strict=True)
    else:
        selected = Path(__file__).resolve().parent / "lib" / "libaudio8_asr.so"
        if not selected.is_file():
            raise OSError("Missing packaged libaudio8_asr.so; install the complete matching SDK with pip")
    provider = load_runtime_library()
    lib = ctypes.CDLL(str(selected))
    status = "pandora_runtime_get_status"
    if (
        not hasattr(lib, "a8_destroy_owned")
        or not hasattr(lib, "a8_create_pnpu_with_runtime_ex")
        or not hasattr(lib, status)
        or ctypes.cast(getattr(lib, status), ctypes.c_void_p).value
        != ctypes.cast(getattr(provider, status), ctypes.c_void_p).value
    ):
        raise RuntimeError("This binding requires the matching Audio8 SDK library")
    P, I, D, F = ctypes.c_void_p, ctypes.c_int, ctypes.c_double, ctypes.POINTER(ctypes.c_float)
    sig = {
        "a8_version": (ctypes.c_char_p, []),
        "a8_default_options": (None, [ctypes.POINTER(_Options)]),
        "a8_create_pnpu_with_runtime": (I, [ctypes.c_char_p, ctypes.c_char_p, ctypes.POINTER(_Options), P, ctypes.POINTER(P)]),
        "a8_create_pnpu_with_runtime_ex": (I, [ctypes.c_char_p, ctypes.c_char_p, ctypes.POINTER(_Options), P, I, ctypes.POINTER(P)]),
        "a8_destroy_owned": (I, [ctypes.POINTER(P)]),
        "a8_create_error": (ctypes.c_char_p, []),
        "a8_destroy": (None, [P]),
        "a8_get_info": (I, [P, ctypes.POINTER(_Info)]),
        "a8_last_error": (ctypes.c_char_p, [P]),
        "a8_reset": (I, [P]),
        "a8_begin_request": (I, [P, I, ctypes.c_int64]),
        "a8_begin_request_clock": (I, [P, I, ctypes.c_int64, I]),
        "a8_request_state": (I, [P]),
        "a8_finish_audio": (I, [P, F, I, I]),
        "a8_set_hotwords": (I, [P, ctypes.c_char_p, ctypes.c_char_p, I, ctypes.c_float, ctypes.c_float]),
        "a8_feed": (I, [P, F, I]),
        "a8_finish": (I, [P, I]),
        "a8_read_tokens": (I, [P, ctypes.POINTER(_Token), I]),
        "a8_token_bytes": (I, [P, ctypes.c_int32, ctypes.c_char_p, I]),
        "a8_soft_reset": (I, [P, D]),
        "a8_eot_probs": (I, [P, F]),
        "a8_get_stats": (I, [P, ctypes.POINTER(_Stats)]),
    }
    for name, (res, args) in sig.items():
        f = getattr(lib, name)
        f.restype, f.argtypes = res, args
    return lib


class _Native:
    """One native PNPU engine owner. Use from one thread."""

    def __init__(
        self,
        model_file,
        mmproj_file,
        *,
        clock_ms=160,
        lang="zh",
        roll_s=28.8,
        stable_rows=-1,
        semantic_vad=True,
        replay_max_s=10.0,
        library=None,
        runtime=None,
        load_threads=3,
    ):
        self._slot = ctypes.c_void_p()
        self._pid = os.getpid()
        self._lib = _load(library)
        self.backend = "pnpu"
        self.model_file = os.fspath(model_file)
        self.mmproj_file = os.fspath(mmproj_file)
        L = self._lib
        o = _Options()
        L.a8_default_options(ctypes.byref(o))
        o.clock_ms = 160 if clock_ms is None else int(clock_ms)
        o.lang = LANG_EN if lang == "en" else LANG_ZH
        o.roll_s = float(roll_s)
        o.stable_rows = int(stable_rows)
        o.semantic_vad = int(bool(semantic_vad))
        o.replay_max_s = float(replay_max_s)

        args = (os.fsencode(self.model_file), os.fsencode(self.mmproj_file), ctypes.byref(o))
        if runtime is None:
            rc = L.a8_create_pnpu_with_runtime_ex(*args, None, int(load_threads), ctypes.byref(self._slot))
        else:
            with runtime.borrow_handle() as handle:
                rc = L.a8_create_pnpu_with_runtime_ex(*args, handle, int(load_threads), ctypes.byref(self._slot))
        if rc < 0:
            raise A8Error(rc, L.a8_create_error().decode(errors="replace"))
        self._refresh_info()
        self._buf = (_Token * 256)()
        self._bytes = {}

    def _refresh_info(self):
        i = _Info()
        self._check(self._lib.a8_get_info(self._h, ctypes.byref(i)))
        self.info = {
            "sampling_rate": i.sampling_rate,
            "samples_per_token": i.samples_per_token,
            "clock_ms": i.clock_ms,
            "lang": "en" if i.lang == LANG_EN else "zh",
            "eot_horizons_s": list(i.eot_horizons_s),
            "num_delay_tokens": i.num_delay_tokens,
            "streaming_pad_id": i.streaming_pad_id,
            "default_tail_tokens": i.default_tail_tokens,
            "roll_s": i.roll_s,
            "backend": self.backend,
        }
        self.sampling_rate, self.samples_per_token = i.sampling_rate, i.samples_per_token
        self.clock_s = i.samples_per_token / i.sampling_rate

    def _check(self, rc):
        if rc < 0:
            raise A8Error(rc, self._lib.a8_last_error(self._h).decode(errors="replace"))
        return rc

    def _drain(self, n):
        out = []
        while n > 0:
            k = self._check(self._lib.a8_read_tokens(self._h, self._buf, len(self._buf)))
            if k == 0:
                break
            out += [Token(t.id, bool(t.is_text), float(t.audio_t), tuple(t.eot)) for t in self._buf[:k]]
            n -= k
        return out

    def begin_request(self, language, limit, clock_ms=0):
        self._check(self._lib.a8_begin_request_clock(self._h, language, limit, int(clock_ms)))
        self._refresh_info()

    def request_state(self):
        return self._check(self._lib.a8_request_state(self._h))

    def finish_audio(self, pcm, tail_tokens=-1):
        x = np.ascontiguousarray(pcm, np.float32)
        return self._drain(self._check(self._lib.a8_finish_audio(
            self._h, x.ctypes.data_as(ctypes.POINTER(ctypes.c_float)), len(x), tail_tokens)))

    def reset(self):
        self._check(self._lib.a8_reset(self._h))

    def set_hotwords(self, words=(), *, tokenizer_path=None, top_k=50, start_boost=6.0, continuation_boost=8.0):
        if isinstance(words, (str, bytes)) or not isinstance(words, (list, tuple)):
            raise ValueError("words must be a list or tuple of strings")
        if not all(isinstance(w, str) and w.strip() for w in words):
            raise ValueError("hotwords must be nonempty strings")
        path = tokenizer_path if words else None
        self._check(self._lib.a8_set_hotwords(
            self._h,
            os.fsencode(path) if path else None,
            hotwords_json(words),
            int(top_k),
            float(start_boost),
            float(continuation_boost),
        ))

    def feed(self, pcm):
        x = np.ascontiguousarray(pcm, np.float32)
        n = self._check(self._lib.a8_feed(self._h, x.ctypes.data_as(ctypes.POINTER(ctypes.c_float)), int(x.size)))
        return self._drain(n)

    def finish(self, tail_tokens=-1):
        return self._drain(self._check(self._lib.a8_finish(self._h, int(tail_tokens))))

    def soft_reset(self, replay_from_s):
        return self._drain(self._check(self._lib.a8_soft_reset(self._h, float(replay_from_s))))

    def token_bytes(self, tid):
        b = self._bytes.get(tid)
        if b is None:
            buf = ctypes.create_string_buffer(64)
            n = self._check(self._lib.a8_token_bytes(self._h, int(tid), buf, 64))
            if n > 64:
                buf = ctypes.create_string_buffer(n)
                self._lib.a8_token_bytes(self._h, int(tid), buf, n)
            b = self._bytes[tid] = buf.raw[:n]
        return b

    def text_of(self, ids):
        return b"".join(self.token_bytes(i) for i in ids)

    def eot_probs(self):
        p = np.zeros((EOT_HORIZONS, EOT_CLASSES), np.float32)
        self._check(self._lib.a8_eot_probs(self._h, p.ctypes.data_as(ctypes.POINTER(ctypes.c_float))))
        return p

    def stats(self):
        s = _Stats()
        self._check(self._lib.a8_get_stats(self._h, ctypes.byref(s)))
        return {k: getattr(s, k) for k, _ in s._fields_}

    @property
    def _h(self):
        return self._slot.value

    @_h.setter
    def _h(self, value):
        if not hasattr(self, "_slot"):
            self._slot = ctypes.c_void_p()
        self._slot.value = value

    def close(self):
        if getattr(self, "_slot", None) is not None and self._slot.value:
            if self._pid != os.getpid():
                raise A8Error(-5, "Model inherited through fork; initialize after spawn/exec")
            rc = self._lib.a8_destroy_owned(ctypes.byref(self._slot))
            if rc < 0:
                detail = self._lib.a8_last_error(self._h)
                raise A8Error(rc, detail.decode(errors="replace") if detail else "Model teardown failed")

    def __del__(self):
        try:
            self.close()
        except Exception:  # noqa: BLE001
            pass
