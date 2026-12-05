"""사례 마크다운을 '## 섹션' 단위 청크로 분할한다. 청크 ID는 `사례ID#섹션`."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Chunk:
    id: str
    doc: str
    heading: str
    text: str
    title: str = ""


def split_case(doc: str, text: str) -> list[Chunk]:
    chunks: list[Chunk] = []
    heading, buf, title = "개요", [], ""

    # 섹션 제목이 바뀌기 직전에 이전 본문을 확정하고, 파일 끝에서 마지막 본문도 확정한다. 사례 ID와 제목을 결합해 근거를 원문 섹션 단위로 다시 찾을 수 있다.
    def flush() -> None:
        body = "\n".join(buf).strip()
        if body:
            chunks.append(Chunk(f"{doc}#{heading}", doc, heading, body, title))

    for line in text.splitlines():
        if line.startswith("## "):
            flush()
            heading, buf[:] = line[3:].strip(), []
        elif line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("> "):
            continue  # '가상 사례' 안내문은 색인하지 않는다
        else:
            buf.append(line)
    flush()
    return chunks


def load_chunks(root: str | Path) -> list[Chunk]:
    out: list[Chunk] = []
    for p in sorted(Path(root).glob("*.md")):
        doc = p.stem.split("_")[0]
        out.extend(split_case(doc, p.read_text(encoding="utf-8")))
    return out
