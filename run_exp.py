# 실험 돌리는 코드
# 실행: python run_exp.py  (MovieLens 1M 의 ratings.dat 가 같은 폴더에 있어야 함)
# 결과는 results/ 폴더에 csv로 저장됨

import csv
import os
import random
import sys
import time
import tracemalloc

from sketch import BloomFilter, CountMinSketch, optimal_k

FILE = 'ratings.dat'
os.makedirs('results', exist_ok=True)
random.seed(42)


def stream():
    # ratings.dat 를 한 줄씩 읽어서 (bloom용 key, cms용 key) 넘겨줌 -> 전체를 메모리에 안 올림
    # 형식: UserID::MovieID::Rating::Timestamp
    with open(FILE, encoding='latin-1') as f:
        for line in f:
            p = line.strip().split('::')
            if len(p) < 4:
                continue  # 깨진 줄
            yield p[0] + '|' + p[1], p[1]  # (UserID|MovieID, MovieID)


def save_csv(name, rows):
    if not rows:
        return
    with open('results/' + name, 'w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)
    print('saved', name)


if not os.path.exists(FILE):
    print(FILE, '파일이 없음')
    sys.exit(1)

# ---------------- 1. Ground Truth ----------------
print('[1] ground truth 계산중...')
t = time.perf_counter()
N = 0
for a, b in stream():
    N += 1
t_parse = time.perf_counter() - t  # csv 읽기만 하는데 걸리는 시간 (비교 기준)

t = time.perf_counter()
truth_set = set()
truth_cnt = {}
for a, b in stream():
    truth_set.add(a)
    truth_cnt[b] = truth_cnt.get(b, 0) + 1
t_truth = time.perf_counter() - t

n = len(truth_set)
print('records', N, 'distinct pairs', n, 'distinct movies', len(truth_cnt))
print('parse only %.2fs, truth %.2fs' % (t_parse, t_truth))

# false positive 측정용 음성 쿼리 만들기 (실제 사용자 x 실제 영화 조합 중에 평가 안 한 것)
users = list(set(x.split('|')[0] for x in truth_set))
items = list(truth_cnt.keys())
users.sort()
items.sort()
neg = []
while len(neg) < 200000:
    q = random.choice(users) + '|' + random.choice(items)
    if q not in truth_set:
        neg.append(q)
pos = random.sample(sorted(truth_set), 100000)

# 정답 top-k
top_true = sorted(truth_cnt.items(), key=lambda x: -x[1])
top10 = set(k for k, v in top_true[:10])
top100 = [k for k, v in top_true[:100]]


def run_bloom(m, k):
    bf = BloomFilter(m, k)
    t0 = time.perf_counter()
    for a, b in stream():
        bf.add(a)
    t_ins = time.perf_counter() - t0

    # false negative 는 0 이어야 함 -> 전부 확인
    fn = 0
    for x in truth_set:
        if not bf.contains(x):
            fn += 1

    t0 = time.perf_counter()
    fp = 0
    for q in neg:
        if bf.contains(q):
            fp += 1
    t_q = time.perf_counter() - t0

    return {
        'm_bits': m, 'k': k, 'bits_per_elem': round(m / n, 2),
        'size_KB': round(bf.size_bytes() / 1024, 1),
        'fpr': fp / len(neg), 'fpr_theory': bf.theory_fpr(n), 'fn': fn,
        'fill': round(bf.fill_ratio(), 4),
        'insert_s': round(t_ins, 3), 'insert_per_s': int(N / t_ins),
        'query_us': round(t_q / len(neg) * 1e6, 3),
    }


def run_cms(w, d):
    cms = CountMinSketch(w, d)
    t0 = time.perf_counter()
    for a, b in stream():
        cms.add(b)
    t_ins = time.perf_counter() - t0

    eps = 2.718281828 / w
    bound = eps * N
    abs_sum = 0
    rel_sum = 0
    mx = 0
    over = 0
    est = {}
    for key, tv in truth_cnt.items():
        e = cms.estimate(key)
        est[key] = e
        err = e - tv
        if err < 0:
            print('언더카운트 발생?? 버그', key)  # CMS는 과대추정만 해야함
        abs_sum += err
        rel_sum += err / tv
        if err > mx:
            mx = err
        if err > bound:
            over += 1
    M = len(truth_cnt)

    # 상위 100개(평가 많은 영화)만 따로 상대오차
    hh = 0
    for key in top100:
        hh += (est[key] - truth_cnt[key]) / truth_cnt[key]

    # 추정값 기준 top10 이 실제 top10이랑 얼마나 겹치나
    top_est = sorted(est.items(), key=lambda x: -x[1])[:10]
    hit = 0
    for k2, v2 in top_est:
        if k2 in top10:
            hit += 1

    return {
        'w': w, 'd': d, 'size_KB': round(cms.size_bytes() / 1024, 1),
        'mae': round(abs_sum / M, 2), 'mre': round(rel_sum / M, 4),
        'max_err': mx, 'bound_eN': round(bound, 1), 'over_bound_ratio': round(over / M, 4),
        'top100_mre': round(hh / 100, 4), 'top10_prec': hit / 10,
        'insert_s': round(t_ins, 3), 'insert_per_s': int(N / t_ins),
    }


# ---------------- 2. 기본 설정 실험 ----------------
print('[2] 기본 설정')
m0 = 10 * n
k0 = optimal_k(m0, n)
w0, d0 = 2719, 5  # eps=0.001 -> w=e/eps, delta=0.01 -> d=ln(1/delta)

b0 = run_bloom(m0, k0)
c0 = run_cms(w0, d0)
print(b0)
print(c0)

# 실제 파이썬 메모리 (tracemalloc) - 오래걸려서 기본 설정만 측정
mem = []

tracemalloc.start()
base = tracemalloc.get_traced_memory()[0]
s = set()
for a, b in stream():
    s.add(a)
mem.append({'name': 'exact set (GT)', 'bytes': tracemalloc.get_traced_memory()[0] - base})
del s

base = tracemalloc.get_traced_memory()[0]
bf = BloomFilter(m0, k0)
for a, b in stream():
    bf.add(a)
mem.append({'name': 'Bloom Filter', 'bytes': tracemalloc.get_traced_memory()[0] - base})
del bf

base = tracemalloc.get_traced_memory()[0]
dct = {}
for a, b in stream():
    dct[b] = dct.get(b, 0) + 1
mem.append({'name': 'exact dict (GT)', 'bytes': tracemalloc.get_traced_memory()[0] - base})
del dct

base = tracemalloc.get_traced_memory()[0]
cms = CountMinSketch(w0, d0)
for a, b in stream():
    cms.add(b)
mem.append({'name': 'Count-Min Sketch', 'bytes': tracemalloc.get_traced_memory()[0] - base})
del cms
tracemalloc.stop()
for r in mem:
    print(r['name'], round(r['bytes'] / 1024, 1), 'KB')

# GT 조회 시간
t = time.perf_counter()
c = 0
for q in neg:
    if q in truth_set:
        c += 1
t_setq = time.perf_counter() - t

summary = [
    {'name': 'records', 'value': N},
    {'name': 'distinct_pairs', 'value': n},
    {'name': 'distinct_items', 'value': len(truth_cnt)},
    {'name': 'parse_only_s', 'value': round(t_parse, 3)},
    {'name': 'truth_build_s', 'value': round(t_truth, 3)},
    {'name': 'set_query_us', 'value': round(t_setq / len(neg) * 1e6, 3)},
    {'name': 'top1_item', 'value': top_true[0][0] + ':' + str(top_true[0][1])},
]
save_csv('summary.csv', summary)
save_csv('memory.csv', mem)
save_csv('bloom_default.csv', [b0])
save_csv('cms_default.csv', [c0])

# ---------------- 3. 파라미터 실험 ----------------
print('[3] bloom: m 바꾸기 (k는 최적값)')
rows = []
for bpe in [2, 4, 6, 8, 10, 12, 16, 20]:
    m = bpe * n
    r = run_bloom(m, optimal_k(m, n))
    print(r)
    rows.append(r)
save_csv('bloom_m.csv', rows)

print('[3] bloom: k 바꾸기 (m = 8n 고정)')
rows = []
for k in [1, 2, 3, 4, 5, 6, 8, 10, 12, 16]:
    r = run_bloom(8 * n, k)
    print(r)
    rows.append(r)
save_csv('bloom_k.csv', rows)

print('[3] cms: w x d')
rows = []
for d in [1, 2, 3, 5, 7]:
    for w in [100, 200, 500, 1000, 2000, 5000, 10000]:
        r = run_cms(w, d)
        print(r)
        rows.append(r)
save_csv('cms_wd.csv', rows)
print('끝')
