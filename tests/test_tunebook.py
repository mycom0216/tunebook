import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tunebook.bm25 import tokenize
from tunebook.chunker import split_case
from tunebook.evaluate import run_eval
from tunebook.lint import lint_sql
from tunebook.rag import TuneBook


class TestTuneBook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mate = TuneBook.from_dir()

    def test_corpus_has_nine_cases_and_marks_fictional(self):
        docs = {c.doc for c in self.mate.chunks}
        self.assertGreaterEqual(len(docs), 8)
        for p in (Path(__file__).resolve().parents[1] / "data" / "cases").glob("*.md"):
            self.assertIn("가상 사례", p.read_text(encoding="utf-8"), p.name)

    def test_tokenize_korean_bigrams(self):
        self.assertEqual(tokenize("인덱스"), ["인덱", "덱스"])
        self.assertEqual(tokenize("SELECT *"), ["select-star"])
        self.assertEqual(tokenize("select id from t"), ["select", "id", "from", "t"])
        self.assertEqual(tokenize("를"), [])  # 한 글자 조사 조각은 버린다

    def test_chunk_id_is_case_and_section(self):
        cs = split_case("TB-99", "# T\n> 가상\n## 원인\nx\n## 조치\ny")
        self.assertEqual([c.id for c in cs], ["TB-99#원인", "TB-99#조치"])

    def test_answer_cites_case_section(self):
        a = self.mate.ask("OFFSET이 큰 페이징이 느린 이유는?")
        self.assertFalse(a.abstained)
        self.assertEqual(a.citations[0].doc, "TB-05")
        self.assertIn("가상 사례", a.text)

    def test_abstains_out_of_scope(self):
        self.assertTrue(self.mate.ask("점심 메뉴 추천해줘").abstained)

    def test_lint_rules(self):
        cases = {
            "select * from orders where id = 1": "TB-L001",
            "select id from orders where date(created_at) = '2026-03-01'": "TB-L002",
            "select id from users where name like '%길동'": "TB-L003",
            "select id from u where a=1 or b=2 or c=3": "TB-L004",
            "select id from posts order by id limit 20 offset 2000000": "TB-L005",
            "select id from users where phone = 1012345678": "TB-L006",
            "select count(*) from logs": "TB-L007",
        }
        for sql, rule in cases.items():
            self.assertIn(rule, [f.rule for f in lint_sql(sql)], sql)

    def test_lint_clean_query_has_no_findings(self):
        self.assertEqual(lint_sql("select id, status from orders where user_id = 1 and created_at >= '2026-03-01'"), [])

    def test_lint_leading_wildcard_not_triggered_by_suffix(self):
        self.assertNotIn("TB-L003", [f.rule for f in lint_sql("select id from u where name like '길동%'")])

    def test_golden_quality_gate(self):
        r = run_eval(self.mate)
        self.assertGreaterEqual(r["answerable"], 12)
        self.assertGreaterEqual(r["unanswerable"], 4)
        self.assertGreaterEqual(r["hit@3"], 0.9, r["misses"])
        self.assertGreaterEqual(r["abstain_accuracy"], 0.75)


if __name__ == "__main__":
    unittest.main()
