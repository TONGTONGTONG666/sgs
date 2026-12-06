"""Recover the artwork crop from an approved portrait card."""
import argparse
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps


CARD_RATIO = 1098 / 1542


def grayscale(image, limit):
    scale = min(1.0, limit / max(image.size))
    size = tuple(max(1, round(side * scale)) for side in image.size)
    return np.asarray(image.convert("L").resize(size)), scale


def locate(source, reference):
    original, source_scale = grayscale(source, 1600)
    sample, ref_scale = grayscale(reference, 1100)
    height, width = sample.shape
    mask = np.zeros_like(sample)
    mask[int(.075*height):int(.72*height), int(.17*width):int(.98*width)] = 255
    sift = cv2.SIFT_create(nfeatures=4500)
    points, features = sift.detectAndCompute(original, None)
    targets, descriptors = sift.detectAndCompute(sample, mask)
    if features is None or descriptors is None:
        return None
    pairs = cv2.BFMatcher().knnMatch(features, descriptors, k=2)
    matches = [pair[0] for pair in pairs if len(pair) == 2 and pair[0].distance < .7 * pair[1].distance]
    if len(matches) < 14:
        return None
    origins = np.float32([points[match.queryIdx].pt for match in matches])
    destinations = np.float32([targets[match.trainIdx].pt for match in matches])
    transform, consensus = cv2.estimateAffinePartial2D(origins, destinations, method=cv2.RANSAC, ransacReprojThreshold=2.5)
    if transform is None or consensus is None:
        return None
    accepted = consensus.ravel().astype(bool)
    spread = np.ptp(destinations[accepted], axis=0) if accepted.any() else (0, 0)
    if accepted.sum() < max(12, len(matches)*.5) or spread[0] < width*.17 or spread[1] < height*.12:
        return None
    angle = math.degrees(math.atan2(transform[1, 0], transform[0, 0]))
    scale = (transform[0, 0] + transform[1, 1]) / 2
    if abs(angle) > 2 or scale <= 0:
        return None
    left, top = -transform[:, 2] / (scale * source_scale)
    box_width = reference.width * ref_scale / (scale * source_scale)
    box_height = box_width / CARD_RATIO
    right, bottom = left + box_width, top + box_height
    outside = max(0, -left) + max(0, -top) + max(0, right-source.width) + max(0, bottom-source.height)
    if outside > .1 * (box_width + box_height):
        return None
    return tuple(round(float(coord)) for coord in (left, top, right, bottom))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.resolve() in {args.source.resolve(), args.reference.resolve()}:
        parser.error("输出路径须与输入文件不同")
    with Image.open(args.source) as raw, Image.open(args.reference) as ref:
        source = ImageOps.exif_transpose(raw).convert("RGB")
        box = locate(source, ImageOps.exif_transpose(ref))
        if box is None:
            parser.exit(2, "参考卡与原画未能可靠配准，请人工确认。\n")
        source.crop(box).save(args.output)
        print("裁切框", box)


if __name__ == "__main__":
    main()
