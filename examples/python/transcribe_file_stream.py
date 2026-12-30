"""Submit a complete audio file and print incremental text updates."""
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
    parser.add_argument("--clock-ms", type=int, default=160, choices=[80, 160], help="Audio clock in ms (160 default, or 80)")
    args = parser.parse_args()

    with ASRModel.from_pretrained(
        args.model_file,
        mmproj_file=args.mmproj_file,
        clock_ms=args.clock_ms,
    ) as model:
        with model.transcribe_stream(args.audio, language=args.language) as stream:
            for update in stream:
                print(update.delta, end="", flush=True)
            result = stream.result
            print("\nFinal transcript:", result.text)


if __name__ == "__main__":
    main()
