from pathlib import Path

import pytest

from database.seed_data import init_and_seed
from validators.engine import DataQualityEngine


def test_clean_database_passes_all_rules(tmp_path: Path):
    """결함을 주입하지 않은 정상 DB에서는 6개 검증 룰이 모두 PASS(0건)여야 합니다."""
    db_file = tmp_path / "clean_ecommerce.db"
    init_and_seed(db_path=db_file, inject_defects=False)

    engine = DataQualityEngine(db_path=db_file)
    report = engine.run_all(persist_audit=True)

    assert report["summary"]["total_violations"] == 0
    assert report["summary"]["critical_violations"] == 0
    assert report["summary"]["health_score_percent"] == 100.0
    for rule in report["rules"]:
        assert rule["status"] == "PASS"
        assert rule["violation_count"] == 0


def test_seeded_defects_are_detected_accurately(tmp_path: Path):
    """6대 의도적 결함이 주입된 DB에서 각 룰이 정확한 건수를 탐지하는지 검증합니다."""
    db_file = tmp_path / "dirty_ecommerce.db"
    injected = init_and_seed(db_path=db_file, inject_defects=True)

    engine = DataQualityEngine(db_path=db_file)
    report = engine.run_all(persist_audit=True)

    detected_map = {r["rule_id"]: r["violation_count"] for r in report["rules"]}
    assert detected_map == injected
    assert report["summary"]["total_violations"] == sum(injected.values())
    assert report["summary"]["total_impact_amount"] > 0


def test_audit_results_persisted(tmp_path: Path):
    """검증 실행 결과가 dq_audit_results 감사 이력 테이블에 6건 적재되는지 확인합니다."""
    import sqlite3

    db_file = tmp_path / "audit_check.db"
    init_and_seed(db_path=db_file, inject_defects=True)

    engine = DataQualityEngine(db_path=db_file)
    engine.run_all(persist_audit=True)

    conn = sqlite3.connect(db_file)
    count = conn.execute("SELECT COUNT(*) FROM dq_audit_results").fetchone()[0]
    conn.close()

    assert count == 6
