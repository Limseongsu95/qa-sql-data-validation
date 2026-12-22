import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Ensure project root is importable when running `streamlit run dashboard/app.py`
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from database.seed_data import DB_PATH, init_and_seed
from validators.engine import DataQualityEngine

st.set_page_config(
    page_title="E-Commerce Data Quality (DQ) 관제 대시보드",
    page_icon="🛡️",
    layout="wide",
)

st.title("🛡️ E-Commerce Data Quality (DQ) 관제 대시보드")
st.caption(
    "정규화 이커머스 DB(5개 테이블, 1,000건+)를 대상으로 6대 SQL 정합성 룰을 자동 검증하고, "
    "결함 건수·추정 손실액·위반 레코드를 실시간 모니터링하는 품질 관제 시스템입니다."
)

# Sidebar controls
st.sidebar.header("⚙️ 제어 패널")
if not DB_PATH.exists():
    with st.spinner("초기 데이터베이스 생성 및 시드 데이터 주입 중..."):
        init_and_seed(DB_PATH, inject_defects=True)

if st.sidebar.button("🔄 데이터 리셋 & 6대 결함 재주입", use_container_width=True):
    with st.spinner("DB 초기화 및 결함 데이터 생성 중..."):
        counts = init_and_seed(DB_PATH, inject_defects=True)
    st.sidebar.success(f"재주입 완료! 총 {sum(counts.values())}건 결함 생성")

engine = DataQualityEngine(DB_PATH)
report = engine.run_all(persist_audit=False)
summary = report["summary"]
rules_df = pd.DataFrame(
    [
        {
            "Rule ID": r["rule_id"],
            "Rule Name": r["name"],
            "Severity": r["severity"],
            "Status": r["status"],
            "Violations": r["violation_count"],
            "Impact (KRW)": r["impact_amount"],
            "Description": r["description"],
        }
        for r in report["rules"]
    ]
)

severity_filter = st.sidebar.multiselect(
    "심각도(Severity) 필터",
    options=["CRITICAL", "MAJOR", "MINOR"],
    default=["CRITICAL", "MAJOR", "MINOR"],
)
filtered_df = rules_df[rules_df["Severity"].isin(severity_filter)]

# KPI Cards
col1, col2, col3, col4 = st.columns(4)
col1.metric("감사 대상 주문 수", f"{summary['total_orders']:,} 건")
col2.metric(
    "감지된 결함 총계",
    f"{summary['total_violations']} 건",
    delta=f"Critical {summary['critical_violations']}건",
    delta_color="inverse",
)
col3.metric(
    "추정 금전적 손실액",
    f"{summary['total_impact_amount']:,} 원",
    delta="즉시 조치 필요" if summary["total_impact_amount"] > 0 else "정상",
    delta_color="inverse",
)
col4.metric(
    "데이터 건전성 점수 (Health Score)",
    f"{summary['health_score_percent']}%",
)

st.divider()

# Charts
chart_col1, chart_col2 = st.columns(2)
with chart_col1:
    st.subheader("📊 룰별 위반 건수")
    if not filtered_df.empty:
        st.bar_chart(filtered_df.set_index("Rule ID")["Violations"], color="#FF4B4B")
    else:
        st.info("선택된 심각도 필터에 해당하는 룰이 없습니다.")

with chart_col2:
    st.subheader("💸 룰별 추정 손실액 (KRW)")
    if not filtered_df.empty:
        st.bar_chart(filtered_df.set_index("Rule ID")["Impact (KRW)"], color="#FFA421")
    else:
        st.info("선택된 심각도 필터에 해당하는 룰이 없습니다.")

st.divider()

# Summary Table
st.subheader("📋 SQL 검증 룰 실행 요약")
st.dataframe(
    filtered_df,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Impact (KRW)": st.column_config.NumberColumn(format="%d 원"),
        "Violations": st.column_config.NumberColumn(format="%d 건"),
    },
)

st.divider()

# Detailed Drill-down & CSV Export
st.subheader("🔍 위반 레코드 상세 탐색 & 추출")
rule_options = {f"{r['rule_id']} — {r['name']} ({r['violation_count']}건)": r for r in report["rules"]}
selected_label = st.selectbox("상세 내역을 확인할 검증 룰을 선택하세요:", list(rule_options.keys()))
selected_rule = rule_options[selected_label]

st.write(f"**설명:** {selected_rule['description']}")
st.write(f"**심각도:** `{selected_rule['severity']}` | **상태:** `{selected_rule['status']}` | **영향 금액:** `{selected_rule['impact_amount']:,} 원`")

if selected_rule["sample_rows"]:
    sample_df = pd.DataFrame(selected_rule["sample_rows"])
    st.dataframe(sample_df, use_container_width=True, hide_index=True)
    csv_bytes = sample_df.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label=f"⬇️ {selected_rule['rule_id']} 위반 레코드 CSV 다운로드",
        data=csv_bytes,
        file_name=f"{selected_rule['rule_id']}_violations.csv",
        mime="text/csv",
    )
else:
    st.success("해당 룰을 위반한 레코드가 없습니다!")

st.caption(f"마지막 검증 실행 시각: {report['run_timestamp']} | DB 경로: {DB_PATH}")
