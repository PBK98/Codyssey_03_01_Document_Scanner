# 3-1 문서 스캐너

OpenCV와 NumPy로 촬영 이미지에서 문서 외곽을 찾고 투시 왜곡을 보정합니다.

## 설치 및 실행

Python 3.10 이상을 사용합니다. 프로젝트 루트에서 실행합니다.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

과제 표준 ZIP은 [Codyssey에서 다운로드](https://download.codyssey.kr/cv19_test_images.zip)할 수 있습니다.

```sh
python scripts/prepare_data.py /path/to/cv19_test_images.zip
python -m src.main local_data/doc_09.png --gui
python -m src.main --manifest local_data/manifest.csv
```

평가 이미지와 스캔 단계 PNG는 로컬에서 재생성됩니다. GUI에서 Blur와 Canny Low/High를 조절합니다. `s`는 스캔 저장, `q`는 종료입니다. GUI 옵션을 생략하면 단계별 PNG를 저장합니다. CSV 열은 `image,condition,corners`이고 꼭짓점 8개 좌표는 공백으로 구분합니다.

## 실험 결과와 한계

표준 ZIP 20장을 육안으로 조건 분류했습니다. 하나의 목표 사각형을 지정할 수 없는 콜라주와 배경 없는 이미지는 좌표 미지정입니다. 이미지 대각선 대비 평균 꼭짓점 거리 3.5% 이내를 성공으로 판정했습니다. 기준 설정은 블러 5, Canny 50/150입니다.

| 조건 | 장수 | 성공 | 오검출 | 미검출 | 판정 보류 | 성공률 |
|---|---:|---:|---:|---:|---:|---:|
| multiple_documents | 1 | 0 | 0 | 0 | 1 | — |
| glare | 1 | 0 | 0 | 1 | 0 | 0% |
| wrinkled | 3 | 0 | 3 | 0 | 0 | 0% |
| simple | 4 | 4 | 0 | 0 | 0 | 100% |
| complex_background | 2 | 0 | 0 | 2 | 0 | 0% |
| shadow | 3 | 0 | 1 | 2 | 0 | 0% |
| perspective | 4 | 0 | 2 | 2 | 0 | 0% |
| occlusion | 1 | 0 | 1 | 0 | 0 | 0% |
| borderless | 1 | 0 | 0 | 0 | 1 | — |

기준 설정에서 20장 중 2장은 좌표가 없어 보류했고, 평가 대상 18장 중 4장은 성공(22.2%), 14장은 실패했습니다. 25/75에서 성공 4장, 85/220에서 2장이었습니다. 그림자가 있는 doc_14는 조명 경계가 종이 경계를 끊을 수 있고, 반사가 있는 doc_02는 반사광과 화면 끝의 잘린 문서가 후보를 왜곡합니다. doc_03의 구김은 하나의 볼록한 사각형 가정을 깨뜨립니다. doc_01은 여러 문서가 한 장에 배치돼 단일 후보 선택의 적용 범위를 벗어납니다. 어두운 영역에서는 배경과 종이의 국소 명암 차이가 줄어 임계값을 넘는 기울기가 감소합니다.

[평가 CSV](outputs/evaluation.csv) · [밝기 히스토그램](outputs/histograms.png). 사각형 검출 성공과 원근 보정 품질은 서로 다른 평가 항목입니다. 라벨이 있는 문서 경계 데이터를 사용한 분할 모델은 질감과 형상 문맥을 함께 사용할 수 있다는 가설을 후속 실험으로 검증할 수 있습니다.

[학습 노트](doc/학습_가이드.md) · [교차 검증 기록](PROJECT_REVIEW.md)
