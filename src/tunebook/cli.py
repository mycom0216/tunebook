from __future__ import annotations
import argparse
import json
import sys

from .evaluate import run_eval
from .lint import lint_sql
from .rag import TuneBook
from .server import serve


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="tunebook")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ask")
    a.add_argument("question")
    l = sub.add_parser("lint")
    l.add_argument("sql")
    sub.add_parser("eval")
    s = sub.add_parser("serve")
    s.add_argument("--port", type=int, default=8000)
    args = p.parse_args(argv)
    mate = TuneBook.from_dir()
    if args.cmd == "ask":
        r = mate.ask(args.question)
        print(r.text)
        print("\n(기권)" if r.abstained else "\n근거: " + ", ".join(c.chunk_id for c in r.citations))
    elif args.cmd == "lint":
        findings = lint_sql(args.sql)
        if not findings:
            print("발견된 안티패턴 없음")
        for f in findings:
            print(f"[{f.severity}] {f.rule} {f.message}")
            # 관련 사례의 '조치' 섹션 첫 줄을 함께 보여 준다
            for c in mate.chunks:
                if c.doc in f.cases and c.heading == "조치":
                    print(f"  추천 [{c.id}] " + c.text.splitlines()[0].lstrip("- "))
        return 1 if any(f.severity == "HIGH" for f in findings) else 0
    elif args.cmd == "eval":
        print(json.dumps(run_eval(mate), ensure_ascii=False, indent=2))
    else:
        serve(mate, args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
