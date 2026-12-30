# Examples

Runnable Python examples for Audio8-ASR-Infinite on the PNPU backend.

## Overview

| Example | Language | What it demonstrates |
| --- | --- | --- |
| `examples/python/transcribe_file.py` | Python | Transcribe a local audio file (`160` ms default, or `80` ms) |
| `examples/python/transcribe_clock_switch.py` | Python | Zero-reload dynamic `clock_ms` switching (`160` ms and `80` ms) on one loaded model |
| `examples/python/transcribe_file_stream.py` | Python | Stream incremental text updates from a complete file |
| `examples/python/transcribe_hotwords.py` | Python | Transcribe with decode-time hotword hints |
| `examples/python/transcribe_pcm.py` | Python | Transcribe a float32 PCM array with explicit sample rate |
| `examples/python/transcribe_realtime.py` | Python | Live chunked PCM streaming via `create_stream()` |

## Before you run

Complete [Install](../README.md#1-install) and [Get the model](../README.md#2-get-the-model). Run every command from the Demo root in the activated environment. Stop the Web Demo first; examples and the Web Demo share the NPU.

### Supported languages (`--language`)

Audio8-ASR-Infinite does not support automatic language detection (`--language auto` is not supported).

| `--language` value | Meaning |
| --- | --- |
| `zh` | Chinese |
| `en` | English |

## Python examples

### Transcribe a file

```bash
python examples/python/transcribe_file.py \
  --model-file models/targets/pnpu/Audio8-ASR-Infinite-Q4_K_M.pnpu \
  --mmproj-file models/targets/pnpu/mmproj-Audio8-ASR-Infinite-Q8_0.pnpu \
  --audio examples/audio/speech.wav \
  --language en
```

Output:

```text
Welcome to the speech recognition. I'm the quick round. Fox jumps over the lazy dog. You can play this sample again, or select a different recording.
```

Pass `--clock-ms 80` to run the same script at the 80 ms audio clock.

### Dynamic clock switching (`160` ms and `80` ms)

```bash
python examples/python/transcribe_clock_switch.py \
  --model-file models/targets/pnpu/Audio8-ASR-Infinite-Q4_K_M.pnpu \
  --mmproj-file models/targets/pnpu/mmproj-Audio8-ASR-Infinite-Q8_0.pnpu \
  --audio examples/audio/speech.wav \
  --language en
```

Output:

```text
[160 ms] Welcome to the speech recognition. I'm the quick round. Fox jumps over the lazy dog. You can play this sample again, or select a different recording.
[80 ms] Welcome to this speech recognition, the quick round. Fox jumps over the lazy dog. You can play this sample again, or select a different recording.
[160 ms] Welcome to the speech recognition. I'm the quick round. Fox jumps over the lazy dog. You can play this sample again, or select a different recording.
```

### Stream updates from a file

```bash
python examples/python/transcribe_file_stream.py \
  --model-file models/targets/pnpu/Audio8-ASR-Infinite-Q4_K_M.pnpu \
  --mmproj-file models/targets/pnpu/mmproj-Audio8-ASR-Infinite-Q8_0.pnpu \
  --audio examples/audio/speech.wav \
  --language en
```

Output:

```text
Welcome to this speech recognition. I'm Mo. The quick round. Fox jumps over the lazy dog. You can play this sample again or select a different recording.
Final transcript: Welcome to this speech recognition. I'm Mo. The quick round. Fox jumps over the lazy dog. You can play this sample again or select a different recording.
```

### Transcribe with hotwords

```bash
python examples/python/transcribe_hotwords.py \
  --model-file models/targets/pnpu/Audio8-ASR-Infinite-Q4_K_M.pnpu \
  --mmproj-file models/targets/pnpu/mmproj-Audio8-ASR-Infinite-Q8_0.pnpu \
  --audio examples/audio/speech.wav \
  --language en
```

Output:

```text
Welcome to the speech recognition. I'm the quick brown fox jumps over the lazy dog. You can play this sample again, or select a different recording.
```

### Transcribe float32 PCM

```bash
python examples/python/transcribe_pcm.py \
  --model-file models/targets/pnpu/Audio8-ASR-Infinite-Q4_K_M.pnpu \
  --mmproj-file models/targets/pnpu/mmproj-Audio8-ASR-Infinite-Q8_0.pnpu \
  --audio examples/audio/speech.wav \
  --language en
```

Output:

```text
Welcome to the speech recognition. I'm the quick round. Fox jumps over the lazy dog. You can play this sample again, or select a different recording.
```

### Live chunked streaming

```bash
python examples/python/transcribe_realtime.py \
  --model-file models/targets/pnpu/Audio8-ASR-Infinite-Q4_K_M.pnpu \
  --mmproj-file models/targets/pnpu/mmproj-Audio8-ASR-Infinite-Q8_0.pnpu \
  --audio examples/audio/speech.wav \
  --language en
```

Output:

```text
Welcome to this speech recognition. I'm Mo. The quick round. Fox jumps over the lazy dog. You can play this sample again or select a different
Final transcript: Welcome to this speech recognition. I'm Mo. The quick round. Fox jumps over the lazy dog. You can play this sample again or select a different recording.
```
