"""의존성 없는 BM25. 한글은 글자 bigram + 질문 어미 stop-bigram 제거."""
from __future__ import annotations
import math
import re
from collections import Counter

_TOKEN = re.compile(r"[A-Za-z0-9_\-.]+|[가-힣]+")
STOP = frozenset(
    "어떻 떻게 하나 나요 되면 인가 가요 있으 으면 알려 려줘 얼마 마인 언제 며칠 안에 "
    "먼저 하죠 해야 야 하 무엇 엇이 이었 었나 가능 능한 한가 에서 에는 하면 하는 는지 지요 "
    "주세 세요 해줘 대해 에게 어디 어느 무슨 뭘 뭐 왜 하나요 는데 은데 때문 문에 이유 "
    "있나 있는 있다 한다 했다 해서 하고 에도 으로 로는 에게서 인지 건가 한가요 면서 "
    "고치 치나 쓰면 려지 지고 라졌 졌나 빨라 바꾸 꾸면 바꿔 꿔야 느려 쓰는 쓰나".split()
)


def tokenize(text: str) -> list[str]:
    out: list[str] = []
    # SQL 관용구 정규화: 'SELECT *'를 하나의 용어로 취급 (그냥 select는 거의 모든 사례에 나온다)
    text = re.sub(r"select\s*\*", " select-star ", text.lower())
    for m in _TOKEN.findall(text):
        if "가" <= m[0] <= "힣":
            # 한 글자 한글 런은 조사 조각(를, 은 등)이라 버린다
            out.extend([m[i:i + 2] for i in range(len(m) - 1)])
        else:
            out.append(m)
    return [t for t in out if t not in STOP]


class BM25:
    def __init__(self, docs: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(tokenize(d)) for d in docs]
        self.len = [sum(c.values()) for c in self.tf]
        self.avg = (sum(self.len) / len(docs)) if docs else 0.0
        self.n = len(docs)
        df: Counter = Counter()
        for c in self.tf:
            # 문서 빈도는 같은 문서에서 한 단어가 몇 번 나왔는지가 아니라 그 단어를 볼 수 있는 문서의 개수다. Counter의 키만 넘겨 문서별 중복을 제거한다.
            df.update(c.keys())
        self.df = df

    def idf(self, term: str) -> float:
        # 인덱스에 없는 용어는 df=0 -> 가장 희귀한 용어로 취급
        d = self.df.get(term, 0)
        return math.log(1 + (self.n - d + 0.5) / (d + 0.5))

    def score(self, q_tokens: list[str], i: int) -> float:
        s, tf, dl = 0.0, self.tf[i], self.len[i]
        for t in set(q_tokens):
            f = tf.get(t, 0)
            if f:
                s += self.idf(t) * f * (self.k1 + 1) / (
                    f + self.k1 * (1 - self.b + self.b * dl / self.avg))
        return s

    def search(self, query: str, k: int = 3) -> list[tuple[int, float]]:
        q = tokenize(query)
        ranked = sorted(((i, self.score(q, i)) for i in range(self.n)),
                        key=lambda x: -x[1])
        return [r for r in ranked[:k] if r[1] > 0]
