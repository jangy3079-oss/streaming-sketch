# 스트리밍 알고리즘 2종 구현 (Bloom Filter, Count-Min Sketch)

알고리즘 02분반 과제 / 2243035 장연수

## 파일
- `sketch.py` : Bloom Filter, Count-Min Sketch 구현
- `run_exp.py` : ground truth 계산 + 기본 실험 + 파라미터 실험 → `results/*.csv`
- `plot.py` : 그래프 생성 → `figs/*.png`

## 데이터
MovieLens 1M (https://grouplens.org/datasets/movielens/1m/)
ml-1m.zip 받아서 압축 풀고 `ratings.dat` 를 이 폴더에 넣으면 됨 (용량 때문에 repo에는 안 올림)

## 실행
```
python run_exp.py   # 약 2~3분
python plot.py
```
Python 3.13, 표준 라이브러리만 씀 (그래프만 matplotlib)
