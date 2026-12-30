"""원근 문서 스캐너와 조건별 검출 평가."""
import argparse
import csv
from collections import Counter
from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np


def order(points):
    """중심을 기준으로 시계 방향 정렬한 뒤 좌상단부터 시작한다."""
    points = np.asarray(points, np.float32).reshape(4, 2)
    x, y = (points - points.mean(axis=0)).T
    ordered = points[np.argsort(np.arctan2(y, x))]
    return np.roll(ordered, -np.argmin(ordered.sum(axis=1)), axis=0)


def scan(image, blur=5, low=50, high=150):
    """전처리부터 적응형 이진화까지 처리한다."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    smooth = cv2.GaussianBlur(gray, (blur | 1, blur | 1), 0)
    edges = cv2.Canny(smooth, min(low, high), max(low, high))
    outlines = image.copy()
    stages = dict(original=image, preprocessed=smooth, edges=edges, contours=outlines)
    contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    for contour in sorted(contours, key=cv2.contourArea, reverse=True):
        if cv2.contourArea(contour) < gray.size * .05:
            break
        quad = cv2.approxPolyDP(contour, .023 * cv2.arcLength(contour, True), True)
        if len(quad) != 4 or not cv2.isContourConvex(quad):
            continue
        a, b, c, d = points = order(quad)
        w = max(2, round(max(np.linalg.norm(b-a), np.linalg.norm(c-d))))
        h = max(2, round(max(np.linalg.norm(d-a), np.linalg.norm(c-b))))
        rectangle = np.float32([[0, 0], [w-1, 0], [w-1, h-1], [0, h-1]])
        warp = cv2.warpPerspective(gray, cv2.getPerspectiveTransform(points, rectangle), (w, h))
        stages['result'] = cv2.adaptiveThreshold(warp, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                                 cv2.THRESH_BINARY, 31, 10)
        cv2.polylines(outlines, [points.astype(np.int32)], True, (0, 0, 255), 4)
        return stages, points
    return stages, None


def read(path):
    """이미지 경로를 읽고 실패 원인을 표시한다."""
    image = cv2.imread(str(path))
    if image is None:
        raise ValueError(f'이미지를 읽을 수 없습니다: {path}')
    return image


def evaluate(manifest, out):
    """각 조건에서 세 가지 파라미터와 밝기 분포를 비교한다."""
    with manifest.open(encoding='utf-8-sig', newline='') as file:
        rows = list(csv.DictReader(file))
    if not rows:
        raise ValueError('평가 CSV에 이미지가 없습니다.')
    fig, axes = plt.subplots(len(rows), 1, squeeze=False, figsize=(6, len(rows)*1.6))
    summary = Counter()
    with (out/'evaluation.csv').open('w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(['image', 'condition', 'blur', 'low', 'high', 'status', 'normalized_error'])
        for i, row in enumerate(rows):
            image = read(manifest.parent/row['image'])
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            axes[i, 0].hist(gray.ravel(), bins=32, range=(0, 256), density=True)
            axes[i, 0].set_ylabel(str(i+1))
            for blur, low, high in [(5, 50, 150), (3, 25, 75), (9, 85, 220)]:
                stages, points = scan(image, blur, low, high)
                error = ''
                status = 'review' if not row.get('corners') else 'not_detected'
                if points is not None and row.get('corners'):
                    truth = order(np.fromstring(row['corners'], sep=' '))
                    distance = min(np.linalg.norm(truth-np.roll(points, shift, axis=0), axis=1).mean()
                                   for shift in range(4))
                    error = float(distance/np.hypot(*gray.shape))
                    status = 'success' if error <= .035 else 'wrong_quad'
                writer.writerow([row['image'], row['condition'], blur, low, high, status, error])
                summary[row['condition'], low, status] += 1
                for name in ('contours', 'result'):
                    path = out/f"{Path(row['image']).stem}_{low}_{name}.png"
                    if name in stages:
                        cv2.imwrite(str(path), stages[name])
                    else:
                        path.unlink(missing_ok=True)
    fig.tight_layout()
    fig.savefig(out/'histograms.png')
    print(dict(summary))


def main():
    """단일 이미지, GUI 또는 평가 모드를 실행한다."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', nargs='?', type=Path)
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--gui', action='store_true')
    parser.add_argument('--blur', type=int, choices=range(1, 22), default=5)
    parser.add_argument('--low', type=int, default=50)
    parser.add_argument('--high', type=int, default=150)
    args = parser.parse_args()
    out = Path('outputs')
    out.mkdir(exist_ok=True)
    if args.manifest:
        evaluate(args.manifest, out)
        return
    if not args.image:
        parser.error('이미지 경로 또는 --manifest가 필요합니다.')
    image = read(args.image)
    defaults = args.blur, args.low, args.high
    names = 'Blur', 'Canny Low', 'Canny High'
    if not args.gui:
        (out/'result.png').unlink(missing_ok=True)
        stages, points = scan(image, *defaults)
        for name, stage in stages.items():
            cv2.imwrite(str(out/f'{name}.png'), stage)
        if points is None:
            raise SystemExit('문서 경계 검출 실패')
        return
    cv2.namedWindow('Controls')
    for name, value, limit in zip(names, defaults, (21, 255, 255)):
        cv2.createTrackbar(name, 'Controls', value, limit, lambda _: None)
    previous = None
    stages = {}
    try:
        while True:
            values = tuple(cv2.getTrackbarPos(name, 'Controls') for name in names)
            if values != previous:
                stages, _ = scan(image, *values)
                for name, stage in stages.items():
                    cv2.imshow(name, stage)
                if 'result' not in stages:
                    cv2.imshow('result', np.zeros((100, 160), np.uint8))
                previous = values
            key = cv2.waitKey(30) & 255
            if key in (ord('q'), 27):
                break
            if key == ord('s') and 'result' in stages:
                cv2.imwrite(str(out/'result.png'), stages['result'])
    finally:
        cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
