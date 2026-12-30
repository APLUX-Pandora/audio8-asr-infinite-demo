# Python API

`pandora_audio8_asr_infinite` · Complete public Python interface for Audio8-ASR-Infinite on the PNPU backend.

## Quick start

```python
from pandora_audio8_asr_infinite import ASRModel

with ASRModel.from_pretrained(
    "models/targets/pnpu/Audio8-ASR-Infinite-Q4_K_M.pnpu",
    mmproj_file="models/targets/pnpu/mmproj-Audio8-ASR-Infinite-Q8_0.pnpu",
) as model:
    result = model.transcribe("examples/audio/speech.wav", language="en")
    print(result.text, result.duration_s, result.finish_reason)
```

## API overview

```python
class ASRModel:
    @classmethod
    def from_pretrained(
        cls,
        model_file,
        *,
        mmproj_file=None,
        clock_ms=160,
        async_init: bool = True,
        load_threads: int = 3,
        runtime=None,
    ) -> ASRModel: ...

    def transcribe(
        self,
        audio,
        *,
        sample_rate=None,
        channel=None,
        language=None,
        prompt=None,
        hotwords=None,
        max_new_tokens=None,
        clock_ms=None,
    ) -> TranscriptionResult: ...

    def transcribe_stream(
        self,
        audio,
        *,
        sample_rate=None,
        channel=None,
        language="zh",
        hotwords=None,
        max_new_tokens=None,
        clock_ms=None,
    ) -> FileTranscriptionStream: ...

    def create_stream(
        self,
        *,
        sample_rate,
        channels=1,
        channel=None,
        language="zh",
        prompt=None,
        hotwords=None,
        max_new_tokens=None,
        clock_ms=None,
    ) -> ASRStream: ...

    def close(self) -> None: ...
```

Exported runtime symbols: `Runtime`, `CpuOptions`, `PnpuOptions`, `RuntimeNativeError`.
Exported data and error types: `ASRCapabilities`, `HotwordConfig`, `TranscriptionResult`, `TranscriptionUpdate`, `ASRError`, `ASRLoadError`, `ASRLoadCleanupError`, `ASRInferenceError`, `ASRStateError`, `ASRUnsupportedError`, `UnsupportedFeatureError`, `InputError`.

## Parameters

### Loading (`ASRModel.from_pretrained`)

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `model_file` | `str \| os.PathLike` | required | Path to encrypted LM `.pnpu` model file. |
| `mmproj_file` | `str \| os.PathLike` | required | Path to encrypted audio encoder `.pnpu` file. |
| `clock_ms` | `int` | `160` | Default audio clock in milliseconds: `160` (default) or `80`. |
| `async_init` | `bool` | `True` | Enable parallel multi-threaded model initialization (`load_threads` threads when `True`, `1` thread when `False`). |
| `load_threads` | `int` | `3` | Number of loader threads when `async_init=True` (must be `>= 1`). |
| `runtime` | `Runtime \| None` | `None` | Optional hardware settings; see [Runtime API](RUNTIME_API.md). |

### Supported languages (`language`)

Audio8-ASR-Infinite does **not** support automatic language detection (`"auto"` raises `ASRUnsupportedError`).

| Value | Behavior |
| --- | --- |
| `None` | Uses model default: Chinese (`"zh"`). |
| `"zh"` | Chinese speech recognition. |
| `"en"` | English speech recognition. |
| `"auto"` or other | Raises `ASRUnsupportedError`. |

### Recognition options

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `audio` | `str \| os.PathLike \| np.ndarray` | required | Audio file path or floating-point PCM array (`(samples,)` or `(samples, channels)`). Integer PCM is rejected. |
| `sample_rate` | `int \| None` | `None` | Source sample rate in Hz (required for PCM arrays; decoded automatically for files). Non-16 kHz audio is resampled cleanly. |
| `channel` | `int \| None` | `None` | Channel index for multi-channel audio (`None` averages stereo; required for >2 channels). |
| `clock_ms` | `int \| None` | `None` | Per-request audio clock override (`160` or `80`) with zero model reload; `None` uses the model's default clock (`160`). Invalid values raise `InputError`. |
| `hotwords` | `list[str] \| HotwordConfig \| None` | `None` | Optional decode-time prefix bias (max 256 words, 1024 UTF-8 bytes/word, 65536 bytes total JSON). `None` or `[]` disables hotwords. |
| `max_new_tokens` | `int \| None` | `None` | Optional upper limit on emitted tokens; `None` uses the model's native unlimited-clock policy. |
| `prompt` | `None` | `None` | Not supported; passing a non-`None` string raises `ASRUnsupportedError`. |

## Results and cleanup

### `TranscriptionResult` and `TranscriptionUpdate`

| Type / Field | Type | Meaning |
| --- | --- | --- |
| `TranscriptionResult.text` | `str` | Final transcribed text. |
| `TranscriptionResult.language` | `str` | Language used (`"zh"` or `"en"`). |
| `TranscriptionResult.duration_s` | `float` | Original input audio duration in seconds. |
| `TranscriptionResult.finish_reason` | `str` | `"stop"` when completed normally, or `"length"` when stopped at `max_new_tokens`. |
| `TranscriptionResult.is_complete` | `bool` | `True` when `finish_reason == "stop"`. |
| `TranscriptionUpdate.text` | `str` | Accumulated text so far during streaming. |
| `TranscriptionUpdate.delta` | `str` | Newly emitted text since the previous update. |
| `TranscriptionUpdate.finish_reason` | `str \| None` | `None` while streaming, `"stop"` or `"length"` on the final update. |
| `TranscriptionUpdate.is_final` | `bool` | `True` on the final update. |

### Errors

| Exception | When |
| --- | --- |
| `InputError` | Invalid input arguments (for example integer PCM, invalid `clock_ms`, bad sample rate/channel, or invalid hotword config). |
| `ASRLoadError` | Missing, unreadable, plaintext, tampered, or unauthorized model files, or failed native initialization. |
| `ASRLoadCleanupError` | Native resource cleanup failed while recovering from a load error. |
| `ASRInferenceError` | Native inference or decoding failure during transcription or streaming. |
| `ASRStateError` | Invalid call order, such as using a closed model/stream or opening a second concurrent request on the same model. |
| `ASRUnsupportedError` | Unsupported ASR option (for example `language="auto"` or non-`None` `prompt`). |
| `UnsupportedFeatureError` | Unsupported runtime option (for example passing unsupported hardware backend options). |
| `RuntimeNativeError` | Underlying hardware runtime configuration error; see [Runtime API](RUNTIME_API.md). |

### Lifecycle

- `ASRModel`, `ASRStream`, and `FileTranscriptionStream` support context managers (`with`) and idempotent `close()`.
- Returned `TranscriptionResult` and `TranscriptionUpdate` objects are pure Python values owned by the caller and remain valid after the stream or model is closed.
- Close active streams (either by finishing or exiting their `with` block early) before closing the parent `ASRModel`. One `ASRModel` serves one active request or stream at a time.

```python
with ASRModel.from_pretrained(model_file, mmproj_file=mmproj_file) as model:
    with model.create_stream(sample_rate=16000, channels=1, language="en") as stream:
        stream.feed(pcm_chunk)
        result = stream.finish()
# Stream is closed first, then model; `result` remains valid.
```

## Advanced

- **Zero-reload clock switching**: Call `model.transcribe(..., clock_ms=80)` or `model.create_stream(..., clock_ms=80)` (and switch back with `clock_ms=160`) on a model loaded with the default `clock_ms=160` without reloading weights.
- **File streaming**: `with model.transcribe_stream(path, language="en") as stream:` yields `TranscriptionUpdate` items and exposes `stream.result`.
- **Live PCM streaming**: `with model.create_stream(sample_rate=16000, channels=1, language="en") as stream:` accepts `stream.feed(pcm)` chunks and finalizes with `stream.finish()`.
- **Hardware control**: Pass `Runtime(cpu=CpuOptions(...), pnpu=PnpuOptions(...))` to `from_pretrained`; see [Runtime API](RUNTIME_API.md).
- **Specialist options**: See [ASR specialist options](../docs/ASR_SPECIALIST_OPTIONS.md).
