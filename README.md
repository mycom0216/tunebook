# TuneBook

SQL 슬로우쿼리 튜닝 사례 RAG + SQL 린트 — **근거 인용 + 근거 없으면 기권**. 외부 의존성 없음(Python 표준 라이브러리).

> ⚠️ 코퍼스의 튜닝 사례 9건과 그 속 수치는 **학습용으로 직접 꾸며 낸 가상 데이터**입니다. 실제 성능 근거로 쓰면 안 됩니다.

## 실행
```powershell
cd tunebook
$env:PYTHONPATH = "src"
python -m tunebook ask "OFFSET이 큰 페이징이 느린 이유는?"
python -m tunebook lint "SELECT * FROM orders WHERE DATE(created_at) = '2026-03-01'"
python -m tunebook eval     # 골든셋 평가
python -m tunebook serve    # http://127.0.0.1:8000 (미검증)
python -I -m unittest discover -s tests
```
`lint`는 HIGH 심각도가 있으면 종료코드 1을 반환합니다.

설치 후에는 `python -m pip install .`을 실행하고, 다른 디렉터리에서도 `tunebook eval`로 내장 예제의 평가를 실행할 수 있습니다.

## 구조
```
data/cases/      가상 튜닝 사례 9개 (TB-01 ~ TB-09)
src/tunebook/    chunker · bm25 · rag · lint · evaluate · cli · server
eval/golden.json 골든셋 (답변 12 + 기권 6)
docs/            요구사항 분석서·명세서, 개발일정표, 포트폴리오, 순서도, 데이터 정의서
```

## 린트 규칙
L001 `SELECT *` · L002 WHERE 컬럼에 함수 · L003 선행 와일드카드 LIKE · L004 OR 3개 이상 · L005 큰 OFFSET · L006 문자열 컬럼과 숫자 비교 · L007 WHERE 없는 COUNT(*)

## 현재 평가 (가상 코퍼스, 회귀 방지용)
hit@1 1.00 · hit@3 1.00 · 오기권 0.00 · 기권 정확도 1.00 · 테스트 9개 통과

한계(stop 목록을 골든셋을 보며 보강, 정규식 린트의 오탐 등)는 [포트폴리오](docs/04_포트폴리오.md)를 참고하세요.
