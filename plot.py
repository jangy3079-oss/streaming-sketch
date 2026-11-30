# 결과 그래프 그리기 (run_exp.py 먼저 돌려야 함)
import csv
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams['font.family'] = ['AppleGothic', 'Noto Sans CJK KR']  # 맥은 AppleGothic
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['mathtext.fontset'] = 'dejavusans'  # 로그축 10^-1 마이너스 깨짐 방지
plt.rcParams['axes.spines.top'] = False
plt.rcParams['axes.spines.right'] = False
plt.rcParams['axes.grid'] = True
plt.rcParams['grid.color'] = '#e6e6e6'
plt.rcParams['grid.linewidth'] = 0.8
plt.rcParams['axes.edgecolor'] = '#999999'
plt.rcParams['font.size'] = 10

C = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac']  # 시리즈 색 순서 고정
GRAY = '#666666'
os.makedirs('figs', exist_ok=True)


def load(name):
    with open('results/' + name) as f:
        return list(csv.DictReader(f))


# 1. bloom - 비트/원소 vs FPR (실측 vs 이론)
r = load('bloom_m.csv')
x = [float(a['bits_per_elem']) for a in r]
fig, ax = plt.subplots(figsize=(6, 3.6))
ax.plot(x, [float(a['fpr']) for a in r], '-o', color=C[0], lw=2, ms=6, label='실측 FPR')
ax.plot(x, [float(a['fpr_theory']) for a in r], '--', color=C[1], lw=2, label='이론값 (1-e^(-kn/m))^k')
for a in r:
    ax.annotate('k=' + a['k'], (float(a['bits_per_elem']), float(a['fpr'])), textcoords='offset points',
                xytext=(4, 6), fontsize=8, color=GRAY)
ax.set_yscale('log')
ax.set_xlabel('원소당 비트 수 (m/n)')
ax.set_ylabel('False Positive Rate (log)')
ax.set_title('Bloom Filter: 비트 배열 크기에 따른 FPR (k는 최적값)')
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig('figs/bloom_m.png', dpi=200)

# 2. bloom - k vs FPR (m=8n 고정)
r = load('bloom_k.csv')
x = [int(a['k']) for a in r]
fig, ax = plt.subplots(figsize=(6, 3.6))
ax.plot(x, [float(a['fpr']) * 100 for a in r], '-o', color=C[0], lw=2, ms=6, label='실측 FPR')
ax.plot(x, [float(a['fpr_theory']) * 100 for a in r], '--', color=C[1], lw=2, label='이론값')
best = min(r, key=lambda a: float(a['fpr']))
ax.annotate('최소 k=%s (%.2f%%)' % (best['k'], float(best['fpr']) * 100),
            (int(best['k']), float(best['fpr']) * 100), xytext=(int(best['k']) + 2, 6),
            arrowprops=dict(arrowstyle='->', color=GRAY), fontsize=9, color='#191919')
ax.set_xlabel('해시 함수 개수 k')
ax.set_ylabel('FPR (%)')
ax.set_title('Bloom Filter: m = 8n 고정, k만 변경')
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig('figs/bloom_k.png', dpi=200)

# 3. bloom - k vs 삽입 처리량
fig, ax = plt.subplots(figsize=(6, 3.2))
ax.plot(x, [int(a['insert_per_s']) / 1000 for a in r], '-o', color=C[0], lw=2, ms=6)
ax.set_xlabel('해시 함수 개수 k')
ax.set_ylabel('삽입 처리량 (천 건/초)')
ax.set_title('Bloom Filter: k 증가에 따른 처리량 (m = 8n)')
ax.set_ylim(bottom=0)
fig.tight_layout()
fig.savefig('figs/bloom_k_time.png', dpi=200)

# 4. cms - w vs MAE (d별)
r = load('cms_wd.csv')
ds = [1, 2, 3, 5, 7]
fig, ax = plt.subplots(figsize=(6.4, 3.8))
for i in range(len(ds)):
    rr = [a for a in r if int(a['d']) == ds[i]]
    xs = [int(a['w']) for a in rr]
    ys = [max(float(a['mae']), 0.01) for a in rr]  # 0이면 로그축에 안찍혀서
    ax.plot(xs, ys, '-o', color=C[i], lw=2, ms=5, label='d=%d' % ds[i])
ax.set_xscale('log')
ax.set_yscale('log')
ax.set_xlabel('width w (log)')
ax.set_ylabel('평균 절대오차 MAE (log)')
ax.set_title('Count-Min Sketch: w, d에 따른 평균 절대오차')
ax.legend(frameon=False, ncol=5, loc='lower left')
fig.tight_layout()
fig.savefig('figs/cms_mae.png', dpi=200)

# 5. cms - 메모리 vs MAE (같은 메모리일때 비교)
fig, ax = plt.subplots(figsize=(6.4, 3.8))
for i in range(len(ds)):
    rr = [a for a in r if int(a['d']) == ds[i]]
    ax.plot([float(a['size_KB']) for a in rr], [max(float(a['mae']), 0.01) for a in rr], '-o',
            color=C[i], lw=2, ms=5, label='d=%d' % ds[i])
ax.set_xscale('log')
ax.set_yscale('log')
ax.set_xlabel('sketch 크기 KB = w x d x 4byte (log)')
ax.set_ylabel('MAE (log)')
ax.set_title('Count-Min Sketch: 같은 메모리에서의 오차 비교')
ax.legend(frameon=False, ncol=5, loc='lower left')
fig.tight_layout()
fig.savefig('figs/cms_mem.png', dpi=200)

# 6. cms - d vs 처리량 (w=2000 기준)
rr = [a for a in r if int(a['w']) == 2000]
fig, ax = plt.subplots(figsize=(6, 3.2))
ax.bar([str(a['d']) for a in rr], [int(a['insert_per_s']) / 1000 for a in rr], color=C[0], width=0.5)
for a in rr:
    ax.text(str(a['d']), int(a['insert_per_s']) / 1000 + 8, str(int(a['insert_per_s']) // 1000) + 'k',
            ha='center', fontsize=9, color='#191919')
ax.set_xlabel('depth d')
ax.set_ylabel('삽입 처리량 (천 건/초)')
ax.set_title('Count-Min Sketch: depth에 따른 처리량 (w = 2000)')
ax.grid(axis='x', visible=False)
fig.tight_layout()
fig.savefig('figs/cms_time.png', dpi=200)

# 7. 메모리 비교 (tracemalloc 실측)
mem = load('memory.csv')
names = [a['name'] for a in mem]
kb = [int(a['bytes']) / 1024 for a in mem]
col = [GRAY, C[0], GRAY, C[0]]
fig, ax = plt.subplots(figsize=(6.4, 3.2))
ax.barh(names, kb, color=col, height=0.5)
for i in range(len(kb)):
    ax.text(kb[i] * 1.15, i, '%.1f KB' % kb[i], va='center', fontsize=9, color='#191919')
ax.set_xscale('log')
ax.set_xlim(right=max(kb) * 8)
ax.invert_yaxis()
ax.set_xlabel('파이썬 실제 메모리 (tracemalloc, KB, log)')
ax.set_title('정확한 자료구조(회색) vs 스트리밍 자료구조(파랑)')
ax.grid(axis='y', visible=False)
fig.tight_layout()
fig.savefig('figs/memory.png', dpi=200)
print('그래프 저장 완료')
