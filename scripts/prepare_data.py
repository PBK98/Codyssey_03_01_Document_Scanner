"""표준 ZIP 안의 원본 이미지와 평가 좌표를 로컬로 배치한다."""
import argparse
from pathlib import Path
import shutil
from zipfile import ZipFile


def main():
    """ZIP의 내부 이름으로 경로를 만들지 않고 순서만 사용한다."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip', type=Path)
    parser.add_argument('--out', type=Path, default=Path('local_data'))
    args = parser.parse_args()
    with ZipFile(args.zip) as archive:
        members = [name for name in archive.namelist() if name.lower().endswith('.png')]
        if len(members) != 20:
            parser.error('공식 표준 ZIP에는 PNG 20장이 필요합니다.')
        args.out.mkdir(parents=True, exist_ok=True)
        for i, member in enumerate(members, start=1):
            (args.out/f'doc_{i:02}.png').write_bytes(archive.read(member))
    shutil.copyfile(Path(__file__).resolve().parents[1]/'data/annotations.csv', args.out/'manifest.csv')


if __name__ == '__main__':
    main()
