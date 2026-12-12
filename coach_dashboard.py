import json
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="코치 대시보드 - 참여자 리포트 집계", layout="wide")
st.title("📊 코치 대시보드 (참여자 리포트 일괄 집계)")

report_dir_str = st.text_input("리포트 JSON 폴더 경로", value="./reports")
report_dir = Path(report_dir_str)

uploaded_files = st.file_uploader(
    "또는 JSON 리포트 파일 직접 선택",
    type=["json"],
    accept_multiple_files=True,
)

records: list[dict] = []

if report_dir.exists() and report_dir.is_dir():
    for p in sorted(report_dir.glob("*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "participant_code" in data:
                data["_source_name"] = p.name
                records.append(data)
        except Exception as e:
            st.warning(f"파일 읽기 실패 ({p.name}): {e}")

for uf in uploaded_files or []:
    try:
        data = json.loads(uf.getvalue().decode("utf-8"))
        if isinstance(data, dict) and "participant_code" in data:
            data["_source_name"] = uf.name
            records.append(data)
    except Exception as e:
        st.warning(f"업로드 파일 파싱 실패 ({uf.name}): {e}")

if not records:
    st.info("`./reports` 폴더에 리포트 JSON을 넣거나 파일을 업로드하면 집계가 표시됩니다.")
    st.stop()

# 1. 참여자/세션 요약 테이블 구성
summary_rows = []
for r in records:
    lat = r.get("response_latency_summary") or {}
    summary_rows.append({
        "기록 ID": r.get("record_id", ""),
        "참여자 코드": r.get("participant_code", ""),
        "역할": r.get("role", ""),
        "프리셋": r.get("scenario_preset", ""),
        "강도": f"Level {r.get('max_level', '-')}",
        "최대 턴": r.get("max_turn", "-"),
        "주요 대응 유형": r.get("primary_style", ""),
        "경계 유지": "유지됨" if r.get("boundary_maintained") else "보완 필요",
        "평균 지연(초)": lat.get("avg_delay_sec", 0.0),
        "최대 지연(초)": lat.get("max_delay_sec", 0.0),
        "망설임 턴": ", ".join(map(str, r.get("hesitation_turns") or [])),
        "생성 시각": r.get("created_at", ""),
    })

df_summary = pd.DataFrame(summary_rows)

col_m1, col_m2, col_m3 = st.columns(3)
col_m1.metric("집계된 세션 수", f"{len(df_summary)}건")
col_m2.metric(
    "경계 유지 비율",
    f"{sum(1 for r in records if r.get('boundary_maintained'))} / {len(records)}건",
)
col_m3.metric(
    "전체 평균 응답 지연",
    f"{round(df_summary['평균 지연(초)'].mean(), 1)}초",
)

st.subheader("1) 전체 세션 요약표")
st.dataframe(df_summary, use_container_width=True)

# 2. 턴별 참여자 응답 지연 시간(delay_sec) 추이
delay_rows = []
for r in records:
    p_code = r.get("participant_code", "UNKNOWN")
    rec_id = r.get("record_id", "")
    for log in r.get("conversation_logs") or []:
        if log.get("speaker_role") == "user" or log.get("speaker") == "참여자":
            delay_rows.append({
                "기록 ID": rec_id,
                "참여자 코드": p_code,
                "턴": log.get("turn"),
                "응답 지연(초)": log.get("delay_sec", 0),
                "참여자 발화": log.get("text", ""),
            })

if delay_rows:
    st.subheader("2) 턴별 응답 지연 시간(delay_sec) 추이")
    df_delay = pd.DataFrame(delay_rows)
    pivot_delay = df_delay.pivot_table(
        index="턴",
        columns="기록 ID",
        values="응답 지연(초)",
        aggfunc="mean",
    )
    st.line_chart(pivot_delay)

# 3. 개별 리포트 상세 보기
st.subheader("3) 개별 세션 상세 로그 & 코칭 포인트")
selected_rec_id = st.selectbox(
    "상세 확인할 기록 선택",
    [r.get("record_id", f"idx_{i}") for i, r in enumerate(records)],
)
chosen = next((r for r in records if r.get("record_id") == selected_rec_id), records[0])

st.write(f"**요약:** {chosen.get('session_summary', '')}")
st.write("**오프라인 대면 코칭 집중 항목:**")
for focus in chosen.get("offline_coaching_focus") or []:
    st.write(f"- {focus}")

st.write("**대화 전체 로그:**")
st.dataframe(pd.DataFrame(chosen.get("conversation_logs") or []), use_container_width=True)
