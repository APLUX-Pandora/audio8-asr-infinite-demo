# Audio8-ASR-Infinite SDK

The SDK transcribes Chinese and English audio on the PNPU backend using encrypted `.pnpu` models, supporting both 160 ms (default) and 80 ms clocks from a single loaded model pair.

## What's included

The Python package directory is under `python/`.

| Path | Content |
| --- | --- |
| `pandora_audio8_asr_infinite/` | Python package (`from pandora_audio8_asr_infinite import ASRModel`) |
| `include/` | C headers (`audio8_asr.h`, `pandora_runtime.h`) |
| `lib/` | Prebuilt native library (`libaudio8_asr.so`) and `lib/pnpu/` DSP skels |
| `wheels/` | Shared Pandora Runtime wheel for offline installation |
| `SHA256SUMS` | Checksums of the shipped files |

## Install

In your application's activated Python 3.10–3.12 environment, from the Demo root:

```bash
python -m pip install sdk/wheels/pandora_runtime-*.whl
python -m pip install ./sdk
```

The device must pass `sudo lms check`. The SDK does not install LMS or drivers and does not download models; see [Get the model](../README.md#2-get-the-model).

## Usage

```python
from pandora_audio8_asr_infinite import ASRModel

with ASRModel.from_pretrained(
    "models/targets/pnpu/Audio8-ASR-Infinite-Q4_K_M.pnpu",
    mmproj_file="models/targets/pnpu/mmproj-Audio8-ASR-Infinite-Q8_0.pnpu",
) as model:
    result = model.transcribe("examples/audio/speech.wav", language="en")
    print(result.text, result.finish_reason)
```

Complete transcription defaults to Chinese (`language="zh"`). For streaming, choose `language="zh"` or `language="en"` when opening the stream so its language is set before processing starts.

## Documentation

- [Python API](PYTHON_API.md)
- [C ABI](../docs/C_ABI.md)
- [Examples](../examples/README.md)
- [Runtime](RUNTIME_API.md)
- [Licensing](../LICENSING.md)
