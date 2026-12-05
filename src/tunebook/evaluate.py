"""골든셋 평가: hit@1/hit@3(정답 사례), 기권 정확도, 오기권율."""
from __future__ import annotations
import json
from pathlib import Path

from .rag import TuneBook

_bundled_golden = Path(__file__).resolve().parent / "_eval" / "golden.json"
DEFAULT_GOLDEN = _bundled_golden if _bundled_golden.is_file() else Path(__file__).resolve().parents[2] / "eval" / "golden.json"


def run_eval(mate: TuneBook, golden_path: str | Path = DEFAULT_GOLDEN) -> dict:
    items = json.loads(Path(golden_path).read_text(encoding="utf-8"))
    ans = [i for i in items if i["expect_doc"]]
    una = [i for i in items if not i["expect_doc"]]
    h1 = h3 = false_abstain = correct_abstain = 0
    misses = []
    for it in ans:
        a = mate.ask(it["question"])
        docs: list[str] = []
        # 지표의 순위 단위는 인용 문장 수가 아니라 문서다. 같은 문서를 여러 번 인용해도 순위 한 자리만 차지한다.
        for c in a.citations:
            if c.doc not in docs:
                docs.append(c.doc)
        if a.abstained:
            false_abstain += 1
        if docs[:1] == [it["expect_doc"]]:
            h1 += 1
        if it["expect_doc"] in docs[:3]:
            h3 += 1
        else:
            misses.append(it["question"])
    # 근거가 없는 사례는 문서 적중률 대신 기권 여부를 평가한다. 답할 수 있는 질문의 오기권율과는 분모가 다르다.
    for it in una:
        if mate.ask(it["question"]).abstained:
            correct_abstain += 1
    n = max(len(ans), 1)
    return {
        "answerable": len(ans), "unanswerable": len(una),
        "hit@1": round(h1 / n, 3),
        "hit@3": round(h3 / n, 3),
        "false_abstain_rate": round(false_abstain / n, 3),
        "abstain_accuracy": round(correct_abstain / max(len(una), 1), 3),
        "misses": misses,
    }
