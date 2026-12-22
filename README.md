# E-Commerce SQL Data Quality (DQ) Validation Platform

정규화된 5개 테이블 구조의 이커머스 DB(1,000건+)에 **실무 6대 데이터 결함(중복 결제, 금액 불일치, 고아 레코드 등)**을 시뮬레이션하고, **SQL 검증 엔진 → Streamlit 관제 대시보드 → pytest & GitHub Actions CI**까지 풀스택으로 구축한 데이터 품질 검증 플랫폼입니다.

## 🎯 Key Engineering Highlights
- **Normalized RDBMS Schema (`database/schema.sql`):** `users`, `products`, `orders`, `order_items`, `payments`, `dq_audit_results` 6개 테이블 및 분석 성능용 인덱스 설계
- **Defect Injection Simulator (`database/seed_data.py`):** 재현 가능한 랜덤 시드(`seed=42`) 기반 1,000건 주문 생성 및 실무 6대 결함 자동 주입
- **6 Core SQL Validation Rules (`validators/rules.py`):** `JOIN`, `GROUP BY/HAVING`, `WITH (CTE)`, `COALESCE` 등을 활용한 심각도(`CRITICAL`/`MAJOR`/`MINOR`) 및 손실액(KRW) 자동 산출
- **Interactive DQ Dashboard (`dashboard/app.py`):** Streamlit 기반 KPI 카드, 심각도 필터링, 시각화 차트 2종, 위반 레코드 탐색기 및 CSV 다운로드 제공
- **Automated CI & Verification (`tests/` & `.github/workflows/`):** `pytest`로 정상 DB(0건) / 결함 주입 DB(100% 탐지) 검증 후 리포트 JSON 및 SQLite DB 아티팩트 자동 저장

## 📂 Project Structure
```text
qa-sql-data-validation/
├── database/
│   ├── schema.sql              # 5개 핵심 테이블 + 감사 로그 테이블 + 인덱스
│   └── seed_data.py            # 1,000건+ 대량 데이터 & 6대 결함 시뮬레이터
├── validators/
│   ├── rules.py                # 실무 SQL 검증 룰 6종 (DQ-01 ~ DQ-06)
│   └── engine.py               # 검증 실행, 손실액 집계, Health Score 산출 엔진
├── dashboard/
│   └── app.py                  # Streamlit 실시간 데이터 품질(DQ) 관제 대시보드
├── tests/
│   └── test_dq_engine.py       # pytest 기반 검증 엔진 단위/통합 테스트
├── .github/workflows/
│   └── dq_pipeline.yml         # pytest -> DB 시딩 -> 검증 -> 아티팩트 저장 CI
├── requirements.txt
└── README.md
