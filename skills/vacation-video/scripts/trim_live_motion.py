#!/usr/bin/env python3
"""Suggest Live Photo edge trims using optical flow; never update the edit manifest."""

import argparse
from pathlib import Path

from video_common import number, protect, sources, write


def analyze(path, step, margin, minimum):
    import cv2
    import numpy as np

    cap = cv2.VideoCapture(path)
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0:
            raise ValueError(f"Cannot read frame rate: {path}")
        duration = cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps
        images = []
        for t in np.arange(0, duration, step):
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, frame = cap.read()
            if not ok:
                continue
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            h, w = gray.shape
            images.append(
                cv2.resize(
                    gray,
                    (
                        max(1, int(w * 320 / max(w, h))),
                        max(1, int(h * 320 / max(w, h))),
                    ),
                )
            )
    finally:
        cap.release()
    if len(images) < 3:
        raise ValueError(f"Too few readable frames: {path}")
    scores = []
    for a, b in zip(images, images[1:]):
        score = None
        points = cv2.goodFeaturesToTrack(a, 160, 0.015, 8)
        if points is not None:
            nxt, status, _ = cv2.calcOpticalFlowPyrLK(a, b, points, None)
            if nxt is not None and status is not None:
                good = status[:, 0] == 1
                if good.sum() >= 6:
                    mat, _ = cv2.estimateAffinePartial2D(
                        points[good],
                        nxt[good],
                        method=cv2.RANSAC,
                        ransacReprojThreshold=2,
                    )
                    if mat is not None:
                        h, w = a.shape
                        center = np.array([w / 2, h / 2, 1])
                        shift = np.linalg.norm(mat @ center - center[:2])
                        rotation = abs(np.arctan2(mat[1, 0], mat[0, 0]))
                        scale = abs(np.hypot(mat[0, 0], mat[1, 0]) - 1)
                        score = float(
                            (shift + (rotation + scale) * np.hypot(w, h) * 0.3) / step
                        )
        scores.append(score)
    center = [
        s for s in scores[len(scores) // 3 : 2 * len(scores) // 3] if s is not None
    ]
    threshold = max(12, min(40, float(np.median(center)) * 2.5 + 5)) if center else 12
    start, end = min(margin, duration / 4), duration - min(margin, duration / 4)
    # Missing flow is uncertain, not evidence of stable motion.
    stable = lambda i: scores[i] is not None and scores[i] <= threshold
    for i in range(min(len(scores) // 3, max(0, int(0.8 / step)))):
        if i + 1 < len(scores) and stable(i) and stable(i + 1):
            break
        start = (i + 1) * step + margin
    for i in range(
        len(scores) - 1,
        max(2 * len(scores) // 3, len(scores) - 1 - int(0.8 / step)),
        -1,
    ):
        if i > 0 and stable(i) and stable(i - 1):
            break
        end = min(end, i * step)
    if end - start < min(minimum, duration):
        kept = min(minimum, duration)
        start, end = (duration - kept) / 2, (duration + kept) / 2
    return dict(
        sourceDuration=duration,
        trim=[round(start, 4), round(end - start, 4)],
        motion_threshold=threshold,
        motion_scores=scores,
        review="draft suggestion; visual verification required",
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sources", type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--step", type=float, default=0.1)
    p.add_argument("--margin", type=float, default=0.1)
    p.add_argument("--minimum", type=float, default=1.1)
    a = p.parse_args()
    try:
        for value, name in [(a.step, "step"), (a.minimum, "minimum")]:
            number(value, name, 0.001)
        number(a.margin, "margin")
        items = sources(a.sources)
        protect(a.output, [a.sources, *[v["path"] for v in items.values()]])
        result = {
            k: analyze(v["path"], a.step, a.margin, a.minimum) for k, v in items.items()
        }
        write(a.output, result)
    except (ValueError, ImportError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
