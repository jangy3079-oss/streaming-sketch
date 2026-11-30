# 알고리즘 과제 - 스트리밍 알고리즘 (Bloom Filter, Count-Min Sketch)
# 02분반 2243035 장연수
#
# 두 자료구조 모두 직접 구현함 (외부 라이브러리 X, 해시는 hashlib 만 사용)

import hashlib
import math


def hash2(s):
    # md5 한번 돌려서 64비트 두개로 쪼갬 -> double hashing 에 씀
    d = hashlib.md5(s.encode()).digest()
    h1 = int.from_bytes(d[:8], 'little')
    h2 = int.from_bytes(d[8:], 'little') | 1  # 짝수면 m이 짝수일때 같은 칸만 돌아서 홀수로 만듬
    return h1, h2


class BloomFilter:
    # m: 비트 배열 크기, k: 해시 함수 개수
    # g_i(x) = h1 + i*h2 (mod m) 로 k개 해시 흉내냄 (Kirsch-Mitzenmacher)
    def __init__(self, m, k):
        if m <= 0 or k <= 0:
            raise ValueError("m, k는 양수여야 함")
        self.m = m
        self.k = k
        self.bits = bytearray((m + 7) // 8)
        self.n = 0

    def add(self, x):
        h1, h2 = hash2(x)
        for i in range(self.k):
            p = (h1 + i * h2) % self.m
            self.bits[p >> 3] |= (1 << (p & 7))
        self.n += 1

    def contains(self, x):
        h1, h2 = hash2(x)
        for i in range(self.k):
            p = (h1 + i * h2) % self.m
            if not (self.bits[p >> 3] >> (p & 7)) & 1:
                return False  # 하나라도 0이면 확실히 없음
        return True  # 다 1이면 "아마" 있음 (false positive 가능)

    def size_bytes(self):
        return len(self.bits)

    def fill_ratio(self):
        cnt = 0
        for b in self.bits:
            cnt += bin(b).count('1')
        return cnt / self.m

    def theory_fpr(self, n):
        # (1 - e^(-kn/m))^k
        return (1 - math.exp(-self.k * n / self.m)) ** self.k


class CountMinSketch:
    # w: 열 개수(width), d: 행 개수(depth)
    # 행마다 다른 해시로 칸 하나씩 +1, 조회는 d개 칸 중 최솟값
    def __init__(self, w, d):
        if w <= 0 or d <= 0:
            raise ValueError("w, d는 양수여야 함")
        self.w = w
        self.d = d
        self.table = [[0] * w for _ in range(d)]
        self.total = 0

    def add(self, x, c=1):
        h1, h2 = hash2(x)
        for i in range(self.d):
            self.table[i][(h1 + i * h2) % self.w] += c
        self.total += c

    def estimate(self, x):
        h1, h2 = hash2(x)
        res = None
        for i in range(self.d):
            v = self.table[i][(h1 + i * h2) % self.w]
            if res is None or v < res:
                res = v
        return res

    def size_bytes(self):
        # 카운터 하나를 4바이트(int32)로 잡았을때 크기 (C/numpy로 구현했다고 치면 이만큼)
        return self.w * self.d * 4


def optimal_k(m, n):
    # 최적 해시 개수 k = (m/n) ln2
    k = round(m / n * math.log(2))
    if k < 1:
        k = 1
    return k
