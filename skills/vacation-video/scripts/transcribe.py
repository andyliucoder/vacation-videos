#!/usr/bin/env python3
"""Transcribe local clips with faster-whisper; write fallible word-timed review notes."""

import argparse
from pathlib import Path

from video_common import protect, sources, write


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sources", type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument(
        "--model",
        default="small",
        help="Model name (may download weights), or local model directory",
    )
    p.add_argument("--model-cache", type=Path)
    p.add_argument("--language")
    p.add_argument("--device", default="cpu")
    p.add_argument("--compute-type", default="int8")
    p.add_argument("--threads", type=int, default=4)
    a = p.parse_args()
    try:
        if a.threads < 1:
            raise ValueError("threads must be positive")
        items = sources(a.sources)
        protect(a.output, [a.sources, *[v["path"] for v in items.values()]])
        from faster_whisper import WhisperModel

        model = WhisperModel(
            a.model,
            device=a.device,
            compute_type=a.compute_type,
            cpu_threads=a.threads,
            download_root=str(a.model_cache) if a.model_cache else None,
        )
        result = {}
        for key, item in items.items():
            segments, info = model.transcribe(
                item["path"],
                language=a.language,
                beam_size=3,
                vad_filter=True,
                word_timestamps=True,
                condition_on_previous_text=False,
            )
            result[key] = dict(
                language=info.language,
                review="machine transcript; verify by listening",
                segments=[
                    dict(
                        start=s.start,
                        end=s.end,
                        text=s.text,
                        no_speech_prob=s.no_speech_prob,
                        words=[
                            dict(
                                start=w.start,
                                end=w.end,
                                word=w.word,
                                probability=w.probability,
                            )
                            for w in s.words or []
                        ],
                    )
                    for s in segments
                ],
            )
            write(a.output, result)
            print("Transcribed", key, flush=True)
        write(a.output, result)
    except (ValueError, ImportError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
