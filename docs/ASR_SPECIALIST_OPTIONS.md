# ASR Specialist Options

Advanced recognition options for `pandora_audio8_asr_infinite.ASRModel`.

## `HotwordConfig`

```python
from pandora_audio8_asr_infinite import HotwordConfig

hints = HotwordConfig(
    words=("quick brown fox", "speech recognition"),
    top_k=50,
    start_boost=6.0,
    continuation_boost=8.0,
)
result = model.transcribe("examples/audio/speech.wav", language="en", hotwords=hints)
```

- `words`: up to 256 nonempty UTF-8 strings, each at most 1024 bytes; encoded JSON at most 65536 bytes.
- `top_k`: candidate logit gate (`0` disables gate; `1..151936`).
- `start_boost`, `continuation_boost`: finite logit biases in `[0, 100]`.
- Passing `hotwords=None` or `hotwords=[]` disables hotwords for that call.

## Parallel initialization (`async_init`, `load_threads`)

`ASRModel.from_pretrained(model_file, mmproj_file=..., async_init=True, load_threads=3)` loads encrypted `.pnpu` tensors in parallel across 3 threads by default. Pass `async_init=False` (or `load_threads=1`) for single-threaded initialization.

## Dynamic audio clock (`clock_ms`)

Audio8-ASR-Infinite supports `clock_ms=160` (default, higher throughput) and `clock_ms=80` (lower latency) from the same loaded `.pnpu` weights. Override `clock_ms` per request on `transcribe()`, `transcribe_stream()`, or `create_stream()` without reloading.
