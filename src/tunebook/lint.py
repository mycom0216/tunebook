"""SQL 한 줄에서 안티패턴을 정규식으로 찾아 관련 사례(TB-xx)를 추천한다. 결정적 규칙 기반."""
from __future__ import annotations
import re
from dataclasses import dataclass, asdict

_FUNCS = r"(?:date|year|month|day|lower|upper|substr|substring|trim|cast|ifnull|coalesce|to_char|date_format)"


@dataclass
class Finding:
    rule: str
    severity: str
    message: str
    cases: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def _where_part(sql: str) -> str:
    m = re.search(r"\bwhere\b(.*?)(?:\bgroup\s+by\b|\border\s+by\b|\blimit\b|\boffset\b|;|$)",
                  sql, re.S)
    return m.group(1) if m else ""


# 이 함수는 SQL 문자열에서 검토할 신호를 찾는 정적 검사입니다.
# 경고가 없다고 실행 계획이 효율적이라고 볼 수는 없으므로 실제 후보 쿼리는 데이터베이스에서 별도로 검증하세요.
def lint_sql(sql: str) -> list[Finding]:
    s = " ".join(sql.strip().lower().split())
    # 조건절에 해당하는 패턴만 보려는 간이 분리다. 문자열 리터럴·중첩 쿼리·DB 방언을 모두 파싱하지 않으므로 결과는 실제 실행 계획이 아니라 검토 후보로 해석한다.
    where = _where_part(s)
    out: list[Finding] = []

    if re.search(r"\bselect\s+(?:distinct\s+)?(?:[a-z_]+\.)?\*", s):
        out.append(Finding("TB-L001", "MEDIUM",
                           "SELECT *: 필요한 컬럼만 지정해야 커버링 인덱스를 쓸 수 있습니다.", ["TB-01"]))
    if re.search(rf"\b{_FUNCS}\s*\(\s*[a-z_][a-z0-9_.]*", where):
        out.append(Finding("TB-L002", "HIGH",
                           "WHERE의 컬럼에 함수 적용: 인덱스를 못 타 풀스캔이 될 수 있습니다.", ["TB-02"]))
    if re.search(r"\blike\s+'%", where):
        out.append(Finding("TB-L003", "HIGH",
                           "선행 와일드카드 LIKE: B-tree 인덱스를 사용할 수 없습니다.", ["TB-03"]))
    if len(re.findall(r"\bor\b", where)) >= 2:
        out.append(Finding("TB-L004", "MEDIUM",
                           "OR 조건 3개 이상: UNION ALL 분리를 검토하세요.", ["TB-04"]))
    if re.search(r"\boffset\s+\d{4,}\b", s) or re.search(r"\blimit\s+\d{4,}\s*,", s):
        out.append(Finding("TB-L005", "HIGH",
                           "큰 OFFSET: 키셋 페이지네이션을 검토하세요.", ["TB-05"]))
    if re.search(r"\b(?:phone|tel|zip|[a-z_]*_code|[a-z_]*_no)\s*=\s*\d+", where):
        out.append(Finding("TB-L006", "MEDIUM",
                           "문자열 성격 컬럼을 숫자 리터럴과 비교: 암묵적 형변환 위험이 있습니다.", ["TB-06"]))
    if re.search(r"\bcount\s*\(\s*\*\s*\)", s) and not where.strip():
        out.append(Finding("TB-L007", "LOW",
                           "조건 없는 COUNT(*): 대용량이면 요약 테이블/근사값을 검토하세요.", ["TB-09"]))
    return out
