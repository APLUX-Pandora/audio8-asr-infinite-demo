"""Demonstrate zero-reload dynamic clock_ms switching (160 ms default and 80 ms) on one loaded model."""
import argparse
from pandora_audio8_asr_infinite import ASRModel

DEFAULT_MODEL = "models/targets/pnpu/Audio8-ASR-Infinite-Q4_K_M.pnpu"
DEFAULT_MMPROJ = "models/targets/pnpu/mmproj-Audio8-ASR-Infinite-Q8_0.pnpu"
DEFAULT_AUDIO = "examples/audio/speech.wav"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-file", default=DEFAULT_MODEL, help="Encrypted LM .pnpu path")
    parser.add_argument("--mmproj-file", default=DEFAULT_MMPROJ, help="Encrypted audio mmproj .pnpu path")
    parser.add_argument("--audio", default=DEFAULT_AUDIO, help="Input audio file")
    parser.add_argument("--language", default="en", choices=["zh", "en"], help="Recognition language (zh or en)")
    args = parser.parse_args()

    with ASRModel.from_pretrained(
        args.model_file,
        mmproj_file=args.mmproj_file,
    ) as model:
        # Default clock is 160 ms.
        r160 = model.transcribe(args.audio, language=args.language)
        print("[160 ms]", r160.text)

        # Switch to 80 ms per request without reloading weights.
        r80 = model.transcribe(args.audio, language=args.language, clock_ms=80)
        print("[80 ms]", r80.text)

        # Switch back to 160 ms explicitly.
        r160_again = model.transcribe(args.audio, language=args.language, clock_ms=160)
        print("[160 ms]", r160_again.text)


if __name__ == "__main__":
    main()
