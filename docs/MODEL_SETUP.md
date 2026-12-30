# Model setup

## Device requirements

- A compatible Linux device with Aidlux LMS (`sudo lms check` returns true), drivers, DSP firmware and BSP/FastRPC support.
- Python 3.10–3.12 in the Demo environment (see [Install](../README.md#1-install)).
- The SDK bundles its PNPU runtime libraries and DSP skels. No separate NPU SDK installation or environment path is required.
- Supported SoCs: QCS8550, QCS8625, QCS8275 (IQ8) and QCS9075 (IQ9). QCS6490 is not supported.

## Targets

A single encrypted `.pnpu` model pair in `targets/pnpu` works across all supported SoCs:

| SoC | Target folder |
| --- | --- |
| QCS8550 | `targets/pnpu` |
| QCS9075 | `targets/pnpu` |
| QCS8625 | `targets/pnpu` |
| QCS8275 | `targets/pnpu` |

## Download

From the Demo root, in the activated environment, download the recommended `Q4_K_M` language model and `Q8_0` audio encoder pair:

```bash
hf download APLUX-Pandora/Audio8-ASR-Infinite --local-dir models \
  --include "targets/pnpu/Audio8-ASR-Infinite-Q4_K_M.pnpu" \
  --include "targets/pnpu/mmproj-Audio8-ASR-Infinite-Q8_0.pnpu"
```

Run `hf auth login` first if the repository is private. `hf download` verifies each large file's checksum.

## Folder layout

After the download, `models/` looks like this:

```text
models/
  targets/
    pnpu/
      Audio8-ASR-Infinite-Q4_K_M.pnpu
      mmproj-Audio8-ASR-Infinite-Q8_0.pnpu
```

## PNPU backend

Audio8-ASR-Infinite runs exclusively on the **PNPU** backend using encrypted `.pnpu` packages bound to live Aidlux LMS authorization. Plaintext model files or tampered packages are rejected at load time.

### Available variants

| Variant | LM file (`model_file`) | Audio encoder (`mmproj_file`) | Notes |
| --- | --- | --- | --- |
| **Q4_K_M** (recommended) | `targets/pnpu/Audio8-ASR-Infinite-Q4_K_M.pnpu` | `targets/pnpu/mmproj-Audio8-ASR-Infinite-Q8_0.pnpu` | Higher accuracy; default in all examples |

### Dynamic audio clock switching

A single loaded `.pnpu` pair supports both **160 ms** (default, higher throughput) and **80 ms** (lower latency) clocks without reloading weights. Set the default clock in `ASRModel.from_pretrained(..., clock_ms=160)` and override per request via `clock_ms=160` or `clock_ms=80` in `transcribe()`, `transcribe_stream()`, or `create_stream()`.

## Troubleshooting

| Message or symptom | What to do |
| --- | --- |
| `LMS model authorization denied or unavailable` | Run `sudo lms check` and ensure it returns `true`. |
| `model_file does not exist or is not a regular file` | Run the `hf download` command above from the Demo root and verify paths under `models/targets/pnpu/`. |
| `PNPU production build rejects non-.pnpu` | Download encrypted `.pnpu` packages from `APLUX-Pandora/Audio8-ASR-Infinite`; plaintext files are not accepted. |
| `Requested NPU device_id is not available` | Use `device_id=0` on single-NPU devices; `device_id=1` and `[0, 1]` require a dual-NPU device such as QCS9075. |
| Port 8765 already in use | Stop the previous Web Demo process or pass `--port <other-port>`. |
