# C ABI

`libaudio8_asr.so` exposes a C99 ABI (`sdk/include/audio8_asr.h`) for Audio8-ASR-Infinite on the PNPU backend.

## Build and link

Install the bundled Pandora Runtime wheel first so `libpandora_runtime.so.5` is available in your environment:

```bash
python -m pip install sdk/wheels/pandora_runtime-*.whl
```

Locate the installed Runtime library directory and compile against `sdk/include` and `sdk/lib/libaudio8_asr.so`:

```bash
mkdir -p .c-example
RUNTIME_DIR="$(python -c 'from importlib.util import find_spec; from pathlib import Path; print(Path(find_spec("pandora_runtime").origin).parent)')"
cc -std=c99 -O2 -I sdk/include examples/c/transcribe_pcm.c \
  -L sdk/lib -laudio8_asr -L "$RUNTIME_DIR" -Wl,--no-as-needed -l:libpandora_runtime.so.5 -lm \
  -Wl,-rpath,'$ORIGIN/../sdk/lib' -Wl,-rpath,"$RUNTIME_DIR" \
  -o .c-example/transcribe_pcm
```

Keep `sdk/lib/libaudio8_asr.so` alongside `sdk/lib/pnpu/` (which contains the 5-architecture DSP skels). The library automatically resolves `lib/pnpu/` relative to its own location.

## Lifecycle

1. Initialize options with `a8_default_options(&opt)`.
2. Create an engine with `a8_create_pnpu_with_runtime(model_file, mmproj_file, &opt, runtime, &engine)` or `a8_create_pnpu_with_runtime_ex(..., load_threads, &engine)`. Pass `NULL` for `runtime` to use the default Pandora Runtime.
3. For each utterance/session, call `a8_begin_request_clock(engine, lang, max_new_tokens, clock_ms)` (or `a8_begin_request`), feed 16 kHz mono float32 PCM with `a8_feed`, drain tokens with `a8_read_tokens` and `a8_token_bytes`, and complete with `a8_finish` (or `a8_finish_audio`).
4. Release the engine with `a8_destroy_owned(&engine)`.

## Functions

| Function | Purpose |
| --- | --- |
| `a8_version` | Returns the SDK version string (`A8_VERSION`) |
| `a8_default_options` | Populates default `a8_options` (`clock_ms=160`, `lang=A8_LANG_ZH`, `roll_s=28.8`) |
| `a8_create_pnpu_with_runtime` | Loads encrypted `.pnpu` LM + audio encoder pair (default 3 loader threads) |
| `a8_create_pnpu_with_runtime_ex` | Same as above with explicit `load_threads` (`0` = default 3, `1` = serial) |
| `a8_destroy_owned` / `a8_destroy` | Destroys engine and clears pointer slot |
| `a8_create_error` / `a8_last_error` | Returns last thread-local creation error or engine error string |
| `a8_get_info` / `a8_get_stats` | Reads active audio clock profile and timing/position statistics |
| `a8_begin_request` / `a8_begin_request_clock` | Starts a request with language, token limit, and dynamic `clock_ms` (`160` default, or `80`; `0` uses engine default) without reloading weights |
| `a8_set_hotwords` | Configures decode-time hotword prefix bias (`words_json` UTF-8 JSON array) |
| `a8_feed` / `a8_finish` / `a8_finish_audio` | Feeds 16 kHz mono float32 PCM and flushes trailing silence clocks |
| `a8_read_tokens` / `a8_token_bytes` | Pops queued tokens and reads UTF-8 token bytes |
| `a8_request_state` | `0` running, `1` normal EOF, `2` generation cap, `< 0` error |
| `a8_reset` / `a8_soft_reset` / `a8_eot_probs` | Resets session KV state or queries EOT buffer |

## Error codes

| Code | Value | Meaning |
| --- | --- | --- |
| `A8_OK` | `0` | Success |
| `A8_ERR_ARG` | `-1` | Invalid argument |
| `A8_ERR_MODEL` | `-2` | Missing, invalid, or unencrypted model file |
| `A8_ERR_NPU` | `-3` | NPU or LMS authorization failure |
| `A8_ERR_FULL` | `-4` | Context full (when rolling is disabled) |
| `A8_ERR_STATE` | `-5` | Invalid call in current state or after `fork()` |
| `A8_ERR_INTERNAL` | `-6` | Internal failure |
| `A8_ERR_UNSUPPORTED` | `-7` | Unsupported option, device, or clock |

## Threads and ownership

An `a8_engine *` handle is not thread-safe and belongs to the creating process PID; do not use an inherited handle after `fork()`. Always finish in-flight calls before calling `a8_destroy_owned(&engine)`.

## Example

See [examples/c/transcribe_pcm.c](../examples/c/transcribe_pcm.c) and [examples/README.md](../examples/README.md).
