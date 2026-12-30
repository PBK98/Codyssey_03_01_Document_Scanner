"""표준 ZIP 안의 원본 이미지와 평가 좌표를 로컬로 배치한다."""
import argparse
import csv
import hashlib
from pathlib import Path
import shutil
from zipfile import ZipFile


def main():
    """ZIP의 내부 이름으로 경로를 만들지 않고 순서만 사용한다."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip', type=Path)
    parser.add_argument('--out', type=Path, default=Path('local_data'))
    args = parser.parse_args()
    annotations = Path(__file__).resolve().parents[1]/'data/annotations.csv'
    with annotations.open(newline='', encoding='utf-8') as file:
        expected = {row['sha256']: row['image'] for row in csv.DictReader(file)}
    with ZipFile(args.zip) as archive:
        found = {}
        for member in archive.infolist():
            path = Path(member.filename)
            if path.suffix.lower() != '.png' or '__MACOSX' in path.parts or path.name.startswith('._'):
                continue
            image = archive.read(member)
            checksum = hashlib.sha256(image).hexdigest()
            if checksum in expected:
                found[expected[checksum]] = image
        if len(found) != len(expected):
            parser.error(f'공식 이미지 {len(expected)}개 중 {len(found)}개만 일치합니다.')
    args.out.mkdir(parents=True, exist_ok=True)
    for name, image in found.items():
        (args.out/name).write_bytes(image)
    shutil.copyfile(annotations, args.out/'manifest.csv')


if __name__ == '__main__':
    main()
