# 스트리밍 알고리즘 2종 구현 (Bloom Filter, Count-Min Sketch)

알고리즘 02분반 과제 / 2243035 장연수

## 파일
- `sketch.py` : Bloom Filter, Count-Min Sketch 직접 구현
- `run_exp.py` : ground truth 계산 + 기본 실험 + 파라미터 실험 → `results/*.csv`
- `plot.py` : 그래프 생성 → `figs/*.png`

## 데이터
UCI Online Retail (https://archive.ics.uci.edu/dataset/352/online+retail)
xlsx를 받아서 csv로 한번 변환해서 씀 (용량 때문에 repo에는 안 올림)

```
python -c "import pandas as pd; pd.read_excel('Online Retail.xlsx', dtype={'InvoiceNo':str,'StockCode':str,'CustomerID':str}).to_csv('online_retail.csv', index=False)"
```

## 실행
```
python run_exp.py   # 약 2~3분
python plot.py
```
Python 3.13, 표준 라이브러리만 씀 (그래프만 matplotlib)
