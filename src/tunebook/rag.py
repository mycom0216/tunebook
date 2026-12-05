"""검색 -> 근거 문장 추출 -> 인용 포함 답변. 근거가 약하면 기권한다."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from pathlib import Path

from .bm25 import BM25, tokenize
from .chunker import Chunk, load_chunks

# The wheel includes resources alongside the module; source checkouts
# keep the original dataset location.
_bundled_corpus = Path(__file__).resolve().parent / "_docs"
DEFAULT_DATA = _bundled_corpus if _bundled_corpus.is_dir() else Path(__file__).resolve().parents[2] / "data" / "cases"
ABSTAIN_MSG = "보유한 튜닝 사례에서 근거를 찾지 못했습니다. 실행 계획(EXPLAIN)과 함께 DBA에게 문의하세요."
DISCLAIMER = "※ 코퍼스는 학습용 가상 사례입니다. 수치는 실제 성능이 아닙니다."


@dataclass
class Citation:
    chunk_id: str
    doc: str
    heading: str
    score: float


@dataclass
class Answer:
    question: str
    abstained: bool
    text: str
    coverage: float
    citations: list[Citation] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


class TuneBook:
    def __init__(self, chunks: list[Chunk], min_coverage: float = 0.15, top_k: int = 3):
        self.chunks, self.min_coverage, self.top_k = chunks, min_coverage, top_k
        self.index = BM25([f"{c.doc} {c.title} {c.heading} {c.text}" for c in chunks])

    @classmethod
    def from_dir(cls, path: str | Path = DEFAULT_DATA, **kw) -> "TuneBook":
        return cls(load_chunks(path), **kw)

    def _coverage(self, q_tokens: list[str], chunk_idx: int) -> float:
        """질의 용어 중 이 청크가 덮는 IDF 가중 비율. 코퍼스에 없는 용어는 미충족으로 계산."""
        uniq = set(q_tokens)
        total = sum(self.index.idf(t) for t in uniq)
        hit = sum(self.index.idf(t) for t in uniq if t in self.index.tf[chunk_idx])
        return hit / total if total else 0.0

    def ask(self, question: str) -> Answer:
        hits = self.index.search(question, self.top_k)
        if not hits:
            return Answer(question, True, ABSTAIN_MSG, 0.0)
        q = tokenize(question)
        cov = self._coverage(q, hits[0][0])
        # 검색 점수는 어떤 청크가 더 가까운지 정하고, 커버리지는 질의의 중요한 단어 중 실제 근거가 채운 비율이다. 상대 순위가 1위라도 기준 미만이면 답하지 않는다.
        if cov < self.min_coverage:
            return Answer(question, True, ABSTAIN_MSG, round(cov, 3))
        cites = [Citation(self.chunks[i].id, self.chunks[i].doc,
                          self.chunks[i].heading, round(s, 3)) for i, s in hits]
        return Answer(question, False, self._compose(q, hits[:2]) + "\n\n" + DISCLAIMER,
                      round(cov, 3), cites)

    def _compose(self, q: list[str], hits: list[tuple[int, float]]) -> str:
        qs, parts = set(q), []
        for i, _ in hits:
            c = self.chunks[i]
            cand = [(len(qs & set(tokenize(l))), n, l.strip())
                    for n, l in enumerate(c.text.splitlines()) if l.strip()]
            top = sorted(cand, key=lambda x: (-x[0], x[1]))[:3]
            # 관련도 순으로 문장을 고른 뒤 원래 줄 순서로 다시 정렬한다. 일부만 인용해도 원문 설명의 순서가 뒤집히지 않는다.
            picked = [l for ov, _, l in sorted(top, key=lambda x: x[1]) if ov > 0]
            if picked:
                parts.append(f"[{c.id}]\n" + "\n".join(picked))
        return "\n\n".join(parts) or ABSTAIN_MSG
