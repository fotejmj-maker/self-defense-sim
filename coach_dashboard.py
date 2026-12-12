import glob
import json
import os
from datetime import datetime
import pandas as pd
import streamlit as st

st.set_page_config(page_title="자기방어 오프라인 코칭 대시보드", layout="wide")

REPORT_DIR = "reports"
NOTES_FILE = "coaching_notes.json"
LEVEL_OPTIONS = [
    "Level 1 유지",
    "Level 2 유지",
    "Level 2 상향",
    "Level 3 도전",
    "동일 강도 재연습",
]

os.makedirs(REPORT_DIR, exist_ok=True)


def get_level_index(value: str) -> int:
    return LEVEL_OPTIONS.index(value) if value in LEVEL_OPTIONS else 1


# 1. 코치 메모 저장/불러오기/삭제 함수
def load_notes() -> dict:
    if os.path.exists(NOTES_FILE):
        try:
            with open(NOTES_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                return loaded if isinstance(loaded, dict) else {}
        except Exception as e:
            st.warning(f"코치 메모 파일 읽기 오류 ({NOTES_FILE}): {e}")
    return {}


def save_notes(notes_data: dict) -> None:
    with open(NOTES_FILE, "w", encoding="utf-8") as f:
        json.dump(notes_data, f, ensure_ascii=False, indent=2)


def delete_note(notes_data: dict, key: str) -> bool:
    if key in notes_data:
        del notes_data[key]
        save_notes(notes_data)
        return True
    return False


def _normalize_record(data: dict, source_label: str, fallback_name: str) -> dict:
    participant_id = (
        data.get("participant_code")
        or data.get("participant_name")
        or fallback_name.replace(".json", "")
    )
    rec_id = data.get("record_id") or fallback_name
    return {
        "record_id": rec_id,
        "source": source_label,
        "participant": str(participant_id),
        "role": data.get("role", "미지정"),
        "preset": data.get("scenario_preset", "미지정"),
        "max_level": data.get("max_level", "-"),
        "created_at": data.get("created_at", "날짜 미기재"),
        "report": data,
    }


def _format_note_status(note_entry: dict) -> str:
    if not note_entry:
        return "미저장"
    updated = note_entry.get("updated_at")
    coach = (note_entry.get("coach_name") or "").strip()
    if updated and coach:
        return f"저장됨 ({coach}, {updated})"
    if updated:
        return f"저장됨 ({updated})"
    return "저장됨"


# 2. 리포트 파일 로딩 함수 (폴더 내 JSON + 사이드바 업로드 파일)
def load_reports(uploaded_files) -> list[dict]:
    records: list[dict] = []
    seen_keys: set[tuple[str, str]] = set()

    for filepath in sorted(glob.glob(os.path.join(REPORT_DIR, "*.json"))):
        filename = os.path.basename(filepath)
        if filename == os.path.basename(NOTES_FILE):
            continue
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and "session_summary" in data:
                rec = _normalize_record(data, f"폴더 ({filename})", filename)
                dedup_key = (rec["source"], rec["record_id"])
                if dedup_key not in seen_keys:
                    seen_keys.add(dedup_key)
                    records.append(rec)
        except Exception as e:
            st.warning(f"파일 읽기 오류 ({filepath}): {e}")

    if uploaded_files:
        for up in uploaded_files:
            try:
                raw_text = up.getvalue().decode("utf-8")
                data = json.loads(raw_text)
                if isinstance(data, dict) and "session_summary" in data:
                    rec = _normalize_record(data, f"업로드 ({up.name})", up.name)
                    dedup_key = (rec["source"], rec["record_id"])
                    if dedup_key not in seen_keys:
                        seen_keys.add(dedup_key)
                        records.append(rec)
            except Exception as e:
                st.warning(f"업로드 파일 오류 ({up.name}): {e}")

    return records


# 3. 사이드바: 리포트 업로드 및 참여자 필터
with st.sidebar:
    st.header("📂 리포트 불러오기")
    st.caption(f"`{REPORT_DIR}/` 폴더의 JSON 파일을 자동 인식합니다.")
    uploaded_files = st.file_uploader(
        "coaching_report.json 추가 업로드",
        type=["json"],
        accept_multiple_files=True,
    )

notes_db = load_notes()
records = load_reports(uploaded_files)

st.title("🧭 오프라인 코칭 대시보드")
st.caption("시뮬레이션 JSON 리포트를 바탕으로 참여자별 반응 패턴을 조회하고 대면 코칭 메모를 기록합니다.")

if not records:
    st.info(
        f"불러온 리포트가 없습니다. 시뮬레이션에서 내려받은 `coaching_report.json` 파일을 "
        f"`{REPORT_DIR}/` 폴더에 넣거나 왼쪽 사이드바에서 업로드해 주세요."
    )
    st.stop()

participants = sorted(list({r["participant"] for r in records}))
with st.sidebar:
    st.divider()
    st.header("👤 참여자 선택")
    selected_participant = st.selectbox("조회할 참여자", participants)

participant_records = [r for r in records if r["participant"] == selected_participant]

# 4. 참여자별 세션 이력 요약 표
st.subheader(f"참여자: {selected_participant} (총 {len(participant_records)}회 기록)")

saved_note_count = sum(
    1
    for r in participant_records
    if notes_db.get(f"{selected_participant}::{r['record_id']}")
)
maintained_count = sum(
    1
    for r in participant_records
    if (r.get("report") or {}).get("boundary_maintained", False)
)

st.caption(
    f"경계 유지 회차: **{maintained_count} / {len(participant_records)}회** | "
    f"코치 메모 저장 완료: **{saved_note_count} / {len(participant_records)}회**"
)

history_rows = []
for idx, r in enumerate(participant_records):
    rep = r.get("report") or {}
    rec_key = f"{selected_participant}::{r['record_id']}"
    note_entry = notes_db.get(rec_key, {})
    hes_list = rep.get("hesitation_turns") or []

    history_rows.append({
        "회차": f"{idx + 1}회차",
        "생성 시각": r.get("created_at", "날짜 미기재"),
        "역할": r.get("role", "미지정"),
        "프리셋": r.get("preset", "미지정"),
        "허용 강도": f"Level {r.get('max_level', '-')}",
        "주요 대응 유형": rep.get("primary_style", "-"),
        "망설임 턴": ", ".join(map(str, hes_list)) if hes_list else "없음",
        "경계 유지 여부": "유지됨" if rep.get("boundary_maintained", False) else "보완 필요",
        "코치 메모 상태": _format_note_status(note_entry),
        "기록 ID": r.get("record_id", ""),
    })

df_history = pd.DataFrame(history_rows)
st.dataframe(df_history, use_container_width=True, hide_index=True)

history_csv_bytes = df_history.to_csv(index=False).encode("utf-8-sig")
history_csv_filename = (
    f"session_history_{selected_participant}_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
)
st.download_button(
    label=f"📥 {selected_participant} 세션 이력 표 CSV 다운로드",
    data=history_csv_bytes,
    file_name=history_csv_filename,
    mime="text/csv",
)

# 5. 세부 조회할 세션 선택
session_labels = [
    f"[{idx+1}회차] {r['created_at']} | 역할: {r['role']} | "
    f"경계: {'유지됨' if (r.get('report') or {}).get('boundary_maintained', False) else '보완 필요'} | "
    f"메모: {'저장됨' if notes_db.get(f'{selected_participant}::{r[\"record_id\"]}') else '미저장'} ({r['source']})"
    for idx, r in enumerate(participant_records)
]
selected_idx = st.selectbox(
    "상세 보기 / 메모 작성할 세션 선택",
    range(len(participant_records)),
    format_func=lambda i: session_labels[i],
)

current_rec = participant_records[selected_idx]
report = current_rec["report"]
record_key = f"{selected_participant}::{current_rec['record_id']}"
existing_note = notes_db.get(record_key, {})

st.divider()

# 6. 시뮬레이션 요약 지표
col1, col2, col3, col4 = st.columns(4)
col1.metric("주요 대응 유형", report.get("primary_style", "-"))
hes_turns = report.get("hesitation_turns", [])
col2.metric("망설임(지연) 턴", ", ".join(map(str, hes_turns)) if hes_turns else "없음")
maintained = report.get("boundary_maintained", False)
col3.metric("경계 유지 여부", "유지됨" if maintained else "보완 필요")
col4.metric("허용 강도", f"Level {current_rec['max_level']}")

latency_summary = report.get("response_latency_summary")
if isinstance(latency_summary, dict) and latency_summary:
    st.caption(
        f"응답 지연 요약 — 평균: **{latency_summary.get('avg_delay_sec', 0)}초** | "
        f"최대: **{latency_summary.get('max_delay_sec', 0)}초** | "
        f"참여자 발화 수: **{latency_summary.get('user_response_count', 0)}회**"
    )

st.markdown("#### 📝 시뮬레이션 요약")
st.write(report.get("session_summary", ""))

# 7. 좌우 분할: 핵심 전환점 & 코칭 포커스 / 우측: 코치 메모 입력 및 삭제
left_col, right_col = st.columns([1.15, 1])

with left_col:
    st.markdown("#### 🔍 핵심 전환점 (Key Moments)")
    key_moments = report.get("key_moments", [])
    if not key_moments:
        st.write("기록된 핵심 전환점이 없습니다.")
    else:
        for km in key_moments:
            st.info(
                f"**{km.get('turn', '-')}턴** | 압박 요인: {km.get('trigger', '')}\n\n"
                f"- 참여자 발화: \"{km.get('user_response', '')}\"\n"
                f"- 분석 메모: {km.get('coaching_note', '')}"
            )

    st.markdown("#### 🎯 AI 제안 오프라인 코칭 포커스")
    focus_list = report.get("offline_coaching_focus", [])
    if focus_list:
        for item in focus_list:
            st.write(f"- {item}")
    else:
        st.write("제안된 오프라인 코칭 항목이 없습니다.")

with right_col:
    st.markdown("#### ✍️ 오프라인 코칭 메모 및 다음 과제")
    draft_nonce_key = f"draft_nonce_{record_key}"
    if draft_nonce_key not in st.session_state:
        st.session_state[draft_nonce_key] = 0

    nonce = st.session_state[draft_nonce_key]
    form_key = f"note_form_{record_key}_{nonce}"

    with st.form(key=form_key):
        coach_name = st.text_input(
            "담당 코치명",
            value=existing_note.get("coach_name", ""),
            placeholder="예: 김코치",
        )
        physical_notes = st.text_area(
            "신체·발성·거리 코칭 메모",
            value=existing_note.get("physical_notes", ""),
            height=110,
            placeholder="예: '죄송한데' 대신 단문 거절 연습 완료, 출입구 방향 반걸음 이동 안정화",
        )
        next_action = st.text_area(
            "다음 시뮬레이션 과제 / '나만의 1문장'",
            value=existing_note.get("next_action", ""),
            height=90,
            placeholder="예: 사과 표현 0회 유지하며 4턴 이내 이탈 선언하기",
        )
        recommended_level = st.selectbox(
            "다음 권장 강도",
            LEVEL_OPTIONS,
            index=get_level_index(existing_note.get("recommended_level", "Level 2 유지")),
        )

        submitted = st.form_submit_button("💾 코칭 메모 저장", use_container_width=True)
        if submitted:
            notes_db[record_key] = {
                "participant": selected_participant,
                "record_id": current_rec["record_id"],
                "coach_name": coach_name.strip(),
                "physical_notes": physical_notes.strip(),
                "next_action": next_action.strip(),
                "recommended_level": recommended_level,
                "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            }
            save_notes(notes_db)
            st.success("코칭 메모가 저장되었습니다.")
            st.rerun()

    action_c1, action_c2 = st.columns(2)
    with action_c1:
        if st.button("↩️ 입력 폼 초기화", use_container_width=True, key=f"reset_draft_{record_key}"):
            st.session_state[draft_nonce_key] += 1
            st.rerun()

    with action_c2:
        if st.button(
            "🗑️ 저장된 코치 메모 삭제",
            use_container_width=True,
            disabled=not bool(existing_note),
            key=f"delete_note_{record_key}",
        ):
            if delete_note(notes_db, record_key):
                st.session_state[draft_nonce_key] += 1
                st.success("선택한 세션의 저장된 코치 메모가 삭제되었습니다.")
                st.rerun()

    if existing_note:
        st.caption(
            f"최근 저장: {existing_note.get('updated_at', '-')} "
            f"(코치: {existing_note.get('coach_name') or '미기재'})"
        )
    else:
        st.caption("아직 저장된 코치 메모가 없습니다.")

# 8. 실제 대화 로그 및 턴별 지연 시간 확인
conv_logs = report.get("conversation_logs")
if isinstance(conv_logs, list) and conv_logs:
    with st.expander("💬 턴별 대화 로그 및 응답 지연(delay_sec) 보기"):
        for entry in conv_logs:
            t_num = entry.get("turn", "-")
            spk = entry.get("speaker", "")
            txt = entry.get("text", "")
            d_sec = entry.get("delay_sec")
            delay_badge = (
                f" (`응답 지연: {d_sec}초`)"
                if (entry.get("speaker_role") == "user" or spk == "참여자") and d_sec is not None
                else ""
            )
            st.markdown(f"- **{t_num}턴 | {spk}**{delay_badge}: {txt}")

# 9. 코칭 기록 통합 내보내기
st.divider()
st.markdown("#### 📦 코칭 기록 통합 내보내기")
export_payload = {
    "participant": selected_participant,
    "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "sessions": [
        {
            "record_id": r["record_id"],
            "created_at": r["created_at"],
            "role": r["role"],
            "preset": r["preset"],
            "max_level": r["max_level"],
            "report": r["report"],
            "coach_note": notes_db.get(f"{selected_participant}::{r['record_id']}", {}),
        }
        for r in participant_records
    ],
}
st.download_button(
    label=f"{selected_participant} 전체 코칭 기록 JSON 다운로드",
    data=json.dumps(export_payload, ensure_ascii=False, indent=2),
    file_name=f"coaching_bundle_{selected_participant}.json",
    mime="application/json",
)
