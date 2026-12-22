import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from validators.rules import DQ_RULES, DQRule

DB_PATH = Path("data/ecommerce_dq.db")
REPORT_JSON_PATH = Path("reports/dq_report.json")


class DataQualityEngine:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def run_rule(self, conn: sqlite3.Connection, rule: DQRule) -> Dict[str, Any]:
        cur = conn.execute(rule.sql)
        rows = [dict(r) for r in cur.fetchall()]
        impact_amount = 0
        if rule.impact_col and rows:
            impact_amount = int(sum((r.get(rule.impact_col) or 0) for r in rows))

        return {
            "rule_id": rule.rule_id,
            "name": rule.name,
            "severity": rule.severity,
            "description": rule.description,
            "violation_count": len(rows),
            "impact_amount": impact_amount,
            "status": "FAIL" if rows else "PASS",
            "sample_rows": rows[:50],  # 대시보드/리포트용 최대 50건 샘플
        }

    def run_all(self, persist_audit: bool = True) -> Dict[str, Any]:
        run_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = self._connect()

        try:
            total_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            total_payments = conn.execute("SELECT COUNT(*) FROM payments").fetchone()[0]

            results: List[Dict[str, Any]] = []
            for rule in DQ_RULES:
                res = self.run_rule(conn, rule)
                results.append(res)

                if persist_audit:
                    conn.execute(
                        """
                        INSERT INTO dq_audit_results
                        (run_timestamp, rule_id, rule_name, severity, violation_count, impact_amount)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            run_ts,
                            res["rule_id"],
                            res["name"],
                            res["severity"],
                            res["violation_count"],
                            res["impact_amount"],
                        ),
                    )

            if persist_audit:
                conn.commit()
        finally:
            conn.close()

        total_violations = sum(r["violation_count"] for r in results)
        total_impact = sum(r["impact_amount"] for r in results)
        critical_violations = sum(
            r["violation_count"] for r in results if r["severity"] == "CRITICAL"
        )
        health_score = max(
            0.0, round((1.0 - (total_violations / max(total_orders, 1))) * 100.0, 2)
        )

        report = {
            "run_timestamp": run_ts,
            "summary": {
                "total_orders": total_orders,
                "total_users": total_users,
                "total_payments": total_payments,
                "total_rules": len(results),
                "total_violations": total_violations,
                "critical_violations": critical_violations,
                "total_impact_amount": total_impact,
                "health_score_percent": health_score,
            },
            "rules": results,
        }
        return report

    def save_report(self, report: Dict[str, Any], out_path: Path = REPORT_JSON_PATH) -> None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    engine = DataQualityEngine()
    report = engine.run_all(persist_audit=True)
    engine.save_report(report)
    s = report["summary"]
    print("=" * 60)
    print("  SQL DATA QUALITY (DQ) AUDIT SUMMARY")
    print("=" * 60)
    print(f"  Orders Audited       : {s['total_orders']:,}")
    print(f"  Total Violations     : {s['total_violations']} (Critical: {s['critical_violations']})")
    print(f"  Estimated Impact KRW : {s['total_impact_amount']:,} KRW")
    print(f"  DQ Health Score      : {s['health_score_percent']}%")
    print("-" * 60)
    for r in report["rules"]:
        print(
            f"  [{r['status']}] {r['rule_id']} ({r['severity']:8s}) "
            f"{r['name']}: {r['violation_count']} rows | Impact: {r['impact_amount']:,} KRW"
        )
    print("=" * 60)
