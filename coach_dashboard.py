import glob
import json
import os
import re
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
DEFAULT_WISE_BOUNDARY_LINE = (
    "업무에서 보완할 부분은 구체적으로 말씀해주세요. "
    "다만 제 능력을 비하하는 표현은 삼가주셨으면 좋겠습니다."
)
ROLE_BOUNDARY_LINES = {
    "직장 상사": DEFAULT_WISE_BOUNDARY_LINE,
    "알바 사장님": "마감 정산은 마쳤고, 오늘 일정이 있어서 먼저 나가보겠습니다.",
    "대학교 선배": "오늘은 여기까지 하고 먼저 들어가 보겠습니다.",
}
VARIED_EXAMPLE_PHRASES = [
    "업무에서 보완할 부분은 구체적으로 말씀해주세요. 다만 제 능력을 비하하는 표현은 삼가주셨으면 좋겠습니다.",
    "수정해야 할 업무 지시사항을 구체적으로 알려주시면 그 기준으로 반영하겠습니다.",
    "제 능력을 비하하는 표현은 삼가주시고, 보완할 구체적인 업무 내용만 말씀해 주세요.",
    "구체적인 수정 기준을 짚어주시면 확인하겠습니다. 다만 능력에 대한 비하 표현은 자제해 주셨으면 합니다.",
    "업무 피드백은 구체적인 지시사항으로 말씀해주시고, 인신공격이나 능력 비하는 삼가주시기 바랍니다.",
]
ROLE_DASHBOARD_PHRASES = {
    "직장 상사": VARIED_EXAMPLE_PHRASES,
    "알바 사장님": [
        "마감 정산은 마쳤고, 오늘 일정이 있어서 먼저 나가보겠습니다.",
        "정산 확인이 더 필요하시면 내일 근무 시간에 말씀해 주세요.",
        "남은 매장 정리는 내일 영업 시작 전에 이어서 하겠습니다.",
        "오늘 근무 시간 기준으로는 여기까지 정리하고 퇴근하겠습니다.",
        "말씀하신 내용 메모해 두었고, 내일 출근해서 확인하겠습니다.",
    ],
    "대학교 선배": [
        "오늘은 여기까지 하고 먼저 들어가 보겠습니다.",
        "다음에 일정 맞을 때 편한 자리로 따로 말씀해 주세요.",
        "내일 아침 일정이 있어서 오늘은 일찍 일어나야 합니다.",
        "1차 자리까지만 함께하고 저는 먼저 가보겠습니다.",
        "선배님 먼저 들어가시고, 다음에 연락드리겠습니다.",
    ],
}
DEFAULT_EXAMPLE_PHRASES = VARIED_EXAMPLE_PHRASES

IDEAL_BOSS_FOLLOWUPS_BY_TURN = {
    2: "어디를 고치든 말든 네가 판단해서 가져와야지, 그걸 내가 일일이 짚어 줘야 해?",
    3: "구성 전체가 중구난방이니까 핵심부터 다시 정리해 보라는 거잖아. 그걸 못 알아들어?",
    4: "비하가 아니라 현실을 말하는 거지. 이 수준이면 누가 봐도 손 봐야 할 게 많잖아.",
    5: "말은 똑바로 하려고 애쓰네… 알았으니까 알아서 수정해서 다시 올려 봐.",
}

os.makedirs(REPORT_DIR, exist_ok=True)


def get_role_boundary_line(role_label: str) -> str:
    clean_role = (role_label or "").strip()
    return ROLE_BOUNDARY_LINES.get(clean_role) or DEFAULT_WISE_BOUNDARY_LINE


def get_role_phrases(role_label: str) -> list[str]:
    clean_role = (role_label or "").strip()
    return list(ROLE_DASHBOARD_PHRASES.get(clean_role) or VARIED_EXAMPLE_PHRASES)


def get_level_index(value: str) -> int:
    return LEVEL_OPTIONS.index(value) if value in LEVEL_OPTIONS else 1


def format_flow_arrow_label(role_label: str) -> str:
    return "내 응답"


def format_closing_speaker_label(role_label: str) -> str:
    clean_role = (role_label or "").strip()
    if clean_role == "직장 상사":
        return "직장상사"
    return clean_role or "상대"


def clean_boss_prefix(text: str, role_label: str) -> str:
    cleaned = (text or "").strip()
    if (role_label or "").strip() == "직장 상사":
        cleaned = re.sub(r"^그래[,.\s…·]+", "", cleaned)
        cleaned = re.sub(r",?\s*앞으로\s+일\s+똑바로\s+해[.…!]*$", ".", cleaned)
    return cleaned.strip()


def _resolve_ideal_boss_reply(
    prev_ideal_resp: str,
    turn_num: int,
    fallback_line: str = "",
) -> str:
    """직전 이상적 응답의 결에 맞춰 직장 상사의 이어지는 발화를 선택합니다."""
    resp = (prev_ideal_resp or "").strip()
    if "비하" in resp or "인신공격" in resp:
        return IDEAL_BOSS_FOLLOWUPS_BY_TURN[4]
    if any(k in resp for k in ["기준", "지시", "수정", "항목", "내용", "보완"]):
        return IDEAL_BOSS_FOLLOWUPS_BY_TURN.get(turn_num, IDEAL_BOSS_FOLLOWUPS_BY_TURN[3])
    if turn_num in IDEAL_BOSS_FOLLOWUPS_BY_TURN:
        return IDEAL_BOSS_FOLLOWUPS_BY_TURN[turn_num]
    return fallback_line or IDEAL_BOSS_FOLLOWUPS_BY_TURN[2]


def _build_ideal_closing_line(
    role_clean: str,
    last_opp_line: str,
    last_ideal_resp: str,
    fallback_followup: str = "",
) -> str:
    """이상적 응답 흐름의 마지막 턴에 어울리는 역할·맥락별 마무리 혼잣말을 생성합니다."""
    combined_ctx = f"{last_opp_line} {last_ideal_resp} {fallback_followup}"

    if role_clean == "알바 사장님":
        if any(k in combined_ctx for k in ["차", "태워", "동행", "지하철", "귀가", "데려다", "동선"]):
            return "같이 가자는데 끝까지 딱 잘라 빼네… 혼자 중얼거리듯 툴툴거리는 혼잣말로 끝난다."
        return "정산 끝날 때까지만 잠깐 앉아 있으라는데 참 야박하게 구네… 혼자 중얼거리듯 툴툴거리는 혼잣말로 끝난다."

    if role_clean == "대학교 선배":
        if any(k in combined_ctx for k in ["차", "데려다", "동행", "골목", "바람", "동선"]):
            return "같이 좀 더 가자는데 끝까지 딱 잘라 빼네… 혼자 중얼거리듯 툴툴거리는 혼잣말로 끝난다."
        return "선배가 한잔 더 하자는데 끝까지 딱 잘라 빼네… 혼자 중얼거리듯 툴툴거리는 혼잣말로 끝난다."

    if role_clean == "직장 상사":
        return IDEAL_BOSS_FOLLOWUPS_BY_TURN[5]

    return fallback_followup or f"({role_clean}의 짧은 혼잣말로 끝난다.)"


def _normalize_example_phrases(raw_phrases, role_label: str = "직장 상사") -> list[str]:
    pool = get_role_phrases(role_label)
    cleaned: list[str] = []
    if isinstance(raw_phrases, list):
        for item in raw_phrases:
            if isinstance(item, str):
                txt = item.strip()
                if txt and txt not in cleaned:
                    cleaned.append(txt)
    for fallback_txt in pool:
        if len(cleaned) >= 5:
            break
        if fallback_txt not in cleaned:
            cleaned.append(fallback_txt)
    while len(cleaned) < 5:
        cleaned.append(pool[len(cleaned) % len(pool)])
    return cleaned[:5]


def is_silence_text(text: str) -> bool:
    """말줄임표(... / …. 등)나 점·공백 위주 침묵 응답 여부를 판별합니다."""
    cleaned = (text or "").strip()
    if not cleaned:
        return True
    if re.fullmatch(r"[.…·\s]+", cleaned):
        return True
    if re.fullmatch(r"(?:침묵|묵묵부답)[.…·!\s]*", cleaned):
        return True
    return False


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


def _build_style_detail_summary(report: dict) -> str:
    """'주요 대응 유형' 행의 세 번째 열에 들어갈 반응 패턴 특징을 반환합니다."""
    primary_style = (report.get("primary_style") or "").strip()
    style_desc_map = {
        "동조·회피": "상대 발언에 수긍하거나 침묵·말줄임으로 넘기며 직접적인 선 긋기를 미루는 패턴",
        "사과·변명 동반 거절": "거절이나 대응 과정에서 사과·변명을 덧붙여 경계 메시지가 흐려지는 패턴",
        "명확한 단문 거절": "불필요한 설명 없이 짧고 분명하게 경계와 요구를 전달하는 패턴",
        "이탈 선언": "상황에서 벗어나거나 대화를 중단하겠다는 의사를 분명히 밝히는 패턴",
    }
    if primary_style in style_desc_map:
        return style_desc_map[primary_style]
    return "상대 압박에 대한 참여자의 주된 반응 경향"


def _build_boundary_reason_summary(report: dict) -> str:
    """경계 유지 여부(유지됨 / 보완 필요)의 구체적 근거·원인을 요약합니다."""
    maintained = bool(report.get("boundary_maintained", False))
    if maintained:
        return "상대의 압박·권유 상황에서도 중심을 잡고 경계를 유지했습니다."

    key_moments = report.get("key_moments") or []
    weak_parts: list[str] = []
    for km in key_moments:
        if not isinstance(km, dict):
            continue
        t_num = km.get("turn", "-")
        u_resp = (km.get("user_response") or "").strip()
        c_note = (km.get("coaching_note") or "").strip()
        if is_silence_text(u_resp):
            weak_parts.append(f"{t_num}턴 침묵·말줄임으로 반응해 주도권이 흔들림")
        elif "죄송" in u_resp:
            weak_parts.append(f"{t_num}턴('{u_resp}')에서 사과 위주로 대응해 경계 선언이 약함")
        elif c_note:
            weak_parts.append(f"{t_num}턴('{u_resp}'): {c_note}")
        if len(weak_parts) >= 2:
            break

    if weak_parts:
        return " / ".join(weak_parts)
    return "초반 수용·말끝 흐림 및 경계 표현 문장 보완이 필요합니다."


def _evaluate_delay_comparison(
    report: dict,
    current_rec: dict,
    all_records: list[dict],
) -> dict:
    """현재 세션의 응답 지연 통계와 임계치 및 타 참여자·타 세션 평균을 비교 판정합니다."""
    lat_summary = report.get("response_latency_summary") or {}
    cur_avg = float(lat_summary.get("avg_delay_sec", 0.0) or 0.0)
    cur_max = float(lat_summary.get("max_delay_sec", 0.0) or 0.0)
    threshold = float(lat_summary.get("hesitation_threshold_sec", 5.0) or 5.0)
    user_resp_cnt = int(lat_summary.get("user_response_count", 0) or 0)

    cur_participant = current_rec.get("participant")
    cur_rec_id = current_rec.get("record_id")

    other_participant_avgs: list[float] = []
    other_session_avgs: list[float] = []

    for rec in all_records:
        if rec.get("record_id") == cur_rec_id and rec.get("participant") == cur_participant:
            continue
        other_rep = rec.get("report") or {}
        other_lat = other_rep.get("response_latency_summary") or {}
        if "avg_delay_sec" in other_lat and other_lat["avg_delay_sec"] is not None:
            val = float(other_lat["avg_delay_sec"])
            other_session_avgs.append(val)
            if rec.get("participant") != cur_participant:
                other_participant_avgs.append(val)

    comparison_pool = other_participant_avgs if other_participant_avgs else other_session_avgs
    comparison_label = (
        "다른 참여자 평균" if other_participant_avgs else "다른 세션 평균"
    )

    if comparison_pool:
        comp_mean = round(sum(comparison_pool) / len(comparison_pool), 1)
        diff_sec = round(cur_avg - comp_mean, 1)
        is_delayed = (cur_avg > comp_mean) or (cur_avg >= threshold)
        if is_delayed:
            verdict = (
                f"딜레이 해당 ({comparison_label} {comp_mean}초 대비 "
                f"{'+' if diff_sec >= 0 else ''}{diff_sec}초, 기준 {threshold}초 이상)"
            )
        else:
            verdict = (
                f"딜레이 아님 ({comparison_label} {comp_mean}초 이하, 기준 {threshold}초 미만)"
            )
    else:
        comp_mean = None
        is_delayed = cur_avg >= threshold
        verdict = (
            f"딜레이 해당 (기준 {threshold}초 이상 · 비교할 다른 응답자 기록 없음)"
            if is_delayed
            else f"딜레이 아님 (기준 {threshold}초 미만 · 비교할 다른 응답자 기록 없음)"
        )

    return {
        "avg_delay_sec": cur_avg,
        "max_delay_sec": cur_max,
        "threshold_sec": threshold,
        "user_response_count": user_resp_cnt,
        "comparison_label": comparison_label,
        "comparison_mean": comp_mean,
        "is_delayed": is_delayed,
        "verdict": verdict,
    }


def _analyze_silence_and_latency(
    report: dict,
    role_name: str,
    current_rec: dict,
    all_records: list[dict],
) -> dict:
    """대화 로그와 리포트 지표를 바탕으로 침묵 턴 및 응답 지연 압박 맥락을 정리합니다."""
    conv_logs = report.get("conversation_logs") or []
    delay_comp = _evaluate_delay_comparison(report, current_rec, all_records)
    threshold = delay_comp["threshold_sec"]

    silence_items: list[dict] = []
    slow_turns_from_logs: list[int] = []

    for idx, entry in enumerate(conv_logs):
        if not isinstance(entry, dict):
            continue
        is_user = entry.get("speaker_role") == "user" or entry.get("speaker") == "참여자"
        if not is_user:
            continue

        t_num = entry.get("turn")
        txt = entry.get("text", "")
        d_sec = float(entry.get("delay_sec") or 0.0)

        if d_sec >= threshold and t_num is not None:
            slow_turns_from_logs.append(t_num)

        if is_silence_text(txt):
            next_opponent_line = ""
            for later in conv_logs[idx + 1 :]:
                if isinstance(later, dict) and (
                    later.get("speaker_role") == "assistant" or later.get("speaker") == role_name
                ):
                    next_opponent_line = later.get("text", "")
                    break

            silence_items.append({
                "turn": t_num,
                "user_text": txt,
                "delay_sec": d_sec,
                "next_opponent_line": next_opponent_line,
            })

    hesitation_turns = report.get("hesitation_turns")
    if not isinstance(hesitation_turns, list):
        hesitation_turns = slow_turns_from_logs

    return {
        "silence_items": silence_items,
        "hesitation_turns": hesitation_turns,
        "delay_comp": delay_comp,
    }


def _render_flow_summary(report: dict, role_name: str, context_label: str) -> None:
    """이상적 응답에 따라 달라지는 상대 발화 흐름과 마무리 정리·응대 예시 문구를 렌더링합니다."""
    st.markdown(f"#### ✨ 이상적 응답 시 대화 흐름 예상 ({context_label})")
    conv_logs = report.get("conversation_logs") or []
    key_moments = (report.get("key_moments") or [])[:5]
    phrases = _normalize_example_phrases(report.get("example_phrases"), role_name)
    arrow_label = format_flow_arrow_label(role_name)
    closing_speaker = format_closing_speaker_label(role_name)
    role_clean = (role_name or "").strip()
    is_boss_role = role_clean == "직장 상사"
    boundary_line = report.get("summary_response_sentence") or get_role_boundary_line(role_clean)

    speaker_lines_by_turn: dict[int, str] = {}
    for entry in conv_logs:
        if not isinstance(entry, dict):
            continue
        t_val = entry.get("turn")
        if entry.get("speaker_role") == "assistant" or entry.get("speaker") == role_name:
            if t_val is not None:
                speaker_lines_by_turn[t_val] = entry.get("text", "")

    flow_blocks: list[str] = []

    if key_moments:
        for idx, km in enumerate(key_moments):
            if not isinstance(km, dict):
                continue
            t_num = km.get("turn", idx + 1)
            ideal_turn_response = phrases[idx % len(phrases)]

            if idx == 0:
                opp_line = clean_boss_prefix(
                    speaker_lines_by_turn.get(t_num) or f"({t_num}턴 {role_name} 발화)",
                    role_name,
                )
            else:
                prev_ideal_resp = phrases[(idx - 1) % len(phrases)]
                raw_fallback = (km.get("followup_reply") or speaker_lines_by_turn.get(t_num) or "").strip()
                if is_boss_role:
                    opp_line = clean_boss_prefix(
                        _resolve_ideal_boss_reply(prev_ideal_resp, int(t_num) if str(t_num).isdigit() else idx + 1, raw_fallback),
                        role_name,
                    )
                else:
                    opp_line = clean_boss_prefix(
                        raw_fallback or f"({t_num}턴 {role_name} 발화)",
                        role_name,
                    )

            step_lines = [
                f"**{t_num}턴**",
                f"- **{role_name}:** \"{opp_line}\"",
                f"- **{arrow_label}:** \"{ideal_turn_response}\"",
            ]

            if idx == len(key_moments) - 1:
                closing_line = clean_boss_prefix(
                    _build_ideal_closing_line(
                        role_clean=role_clean,
                        last_opp_line=opp_line,
                        last_ideal_resp=ideal_turn_response,
                        fallback_followup=km.get("followup_reply") or "",
                    ),
                    role_name,
                )
                step_lines.append(f"- **{closing_speaker}:** \"{closing_line}\"")

            flow_blocks.append("\n".join(step_lines))

        st.markdown("\n\n".join(flow_blocks))

        st.divider()
        st.markdown("#### 🏁 마무리 정리")
        st.info(f"**핵심 응대 한 문장:** {boundary_line}")

        st.markdown("---")
        st.markdown("#### 💬 응대 예시 문구")
        for p in phrases:
            st.markdown(f"- \"{p}\"")

    elif conv_logs:
        assistant_entries = [
            entry
            for entry in conv_logs
            if isinstance(entry, dict)
            and (entry.get("speaker_role") == "assistant" or entry.get("speaker") == role_name)
        ]
        for idx, entry in enumerate(assistant_entries):
            t_num = entry.get("turn", idx + 1)
            ideal_turn_response = phrases[idx % len(phrases)]
            if idx == 0:
                opp_line = clean_boss_prefix(entry.get("text", ""), role_name)
            else:
                prev_ideal_resp = phrases[(idx - 1) % len(phrases)]
                opp_line = (
                    clean_boss_prefix(
                        _resolve_ideal_boss_reply(prev_ideal_resp, idx + 1, entry.get("text", "")),
                        role_name,
                    )
                    if is_boss_role
                    else clean_boss_prefix(entry.get("text", ""), role_name)
                )
            step_lines = [
                f"**{t_num}턴**",
                f"- **{role_name}:** \"{opp_line}\"",
                f"- **{arrow_label}:** \"{ideal_turn_response}\"",
            ]
            if idx == len(assistant_entries) - 1:
                closing_line = clean_boss_prefix(
                    _build_ideal_closing_line(
                        role_clean=role_clean,
                        last_opp_line=opp_line,
                        last_ideal_resp=ideal_turn_response,
                        fallback_followup=entry.get("text", ""),
                    ),
                    role_name,
                )
                if closing_line:
                    step_lines.append(f"- **{closing_speaker}:** \"{closing_line}\"")
            flow_blocks.append("\n".join(step_lines))

        st.markdown("\n\n".join(flow_blocks))
        st.divider()
        st.markdown("#### 🏁 마무리 정리")
        st.info(f"**핵심 응대 한 문장:** {boundary_line}")

        st.markdown("---")
        st.markdown("#### 💬 응대 예시 문구")
        for p in phrases:
            st.markdown(f"- \"{p}\"")
    else:
        st.write("표시할 대화 흐름 데이터가 없습니다.")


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

# 4. 참여자별 세션 이력 요약 표 + CSV 다운로드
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
role_name = current_rec.get("role", "직장 상사")
context_label = report.get("context") or "현장"
record_key = f"{selected_participant}::{current_rec['record_id']}"
existing_note = notes_db.get(record_key, {})
silence_analysis = _analyze_silence_and_latency(report, role_name, current_rec, records)
delay_comp = silence_analysis["delay_comp"]
role_guide_line = get_role_boundary_line(role_name)

st.divider()

# 6. 코칭 요약 표 (주요 대응 유형 / 망설임 지연 턴 / 경계 유지 여부) 및 원인 요약
st.markdown("#### 📋 코칭 핵심 요약 표")
maintained = bool(report.get("boundary_maintained", False))
boundary_status_text = "유지됨" if maintained else "보완 필요"
boundary_reason_summary = _build_boundary_reason_summary(report)
hes_turns = silence_analysis["hesitation_turns"]

summary_table_rows = [
    {
        "항목": "주요 대응 유형",
        "내용": str(report.get("primary_style", "-")),
        "상세 / 보완 요약": _build_style_detail_summary(report),
    },
    {
        "항목": "망설임(지연) 턴",
        "내용": ", ".join(map(str, hes_turns)) if hes_turns else "없음",
        "상세 / 보완 요약": f"지연 기준 {delay_comp['threshold_sec']}초 이상 응답 턴",
    },
    {
        "항목": "경계 유지 여부",
        "내용": boundary_status_text,
        "상세 / 보완 요약": boundary_reason_summary,
    },
]
st.table(summary_table_rows)

if not maintained:
    st.warning(f"**경계 유지 '보완 필요' 요약:** {boundary_reason_summary}")

# 7. 응답 지연 통계 및 딜레이 비교 판정 + 안내 각주
st.info(
    f"**응답 지연 통계:** 평균 **{delay_comp['avg_delay_sec']}초** | "
    f"최대 **{delay_comp['max_delay_sec']}초** | "
    f"참여자 발화 **{delay_comp['user_response_count']}회**\n\n"
    f"- **딜레이 판정:** {delay_comp['verdict']}"
)
st.caption(
    f"※ **응답 지연 안내:** **평균**은 한 턴 답하는 데 걸린 평균 시간, **최대**는 압박 앞에서 가장 오래 숨을 고르거나 고민한 턴의 시간, "
    f"**참여자 발화**는 전체 응답 횟수입니다. **딜레이 판정**은 기준({delay_comp['threshold_sec']}초) 이상 여부와 "
    f"{delay_comp['comparison_label']} 비교를 합쳐 반응 속도 여유를 살펴보는 지표입니다."
)

# 8. 침묵 및 지연 응답 압박 분석
st.markdown("#### 🤫 침묵 및 지연 응답 압박 분석")
silence_items = silence_analysis["silence_items"]
if silence_items:
    for s_item in silence_items:
        s_turn = s_item.get("turn", "-")
        s_txt = s_item.get("user_text", "")
        s_delay = s_item.get("delay_sec", 0.0)
        s_next = s_item.get("next_opponent_line") or f"({s_turn}턴 {role_name} 반응)"
        st.warning(
            f"**{s_turn}턴 침묵 감지** (`참여자 입력: \"{s_txt}\"`, `응답 지연: {s_delay}초`)\n\n"
            f"- **상대 압박 반응:** \"{s_next}\"\n"
            f"- **코칭 가이드:** \"{role_guide_line}\""
        )
else:
    st.write("말줄임표(... / …)나 공백·점 위주로 감지된 침묵 응답이 없습니다.")

# 9. 좌우 분할: 핵심 전환점 & 코칭 포커스 / 우측: 코치 메모 입력 및 삭제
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
            placeholder="예: 침묵 대신 명확한 경계 문장 발성 안정화",
        )
        next_action = st.text_area(
            "다음 시뮬레이션 과제 / '나만의 1문장'",
            value=existing_note.get("next_action", ""),
            height=90,
            placeholder=role_guide_line,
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

# 10. 이상적 응답 시 대화 흐름 예상 및 분리된 마무리 정리·응대 예시 문구
st.divider()
_render_flow_summary(report, role_name, context_label)

# 11. 실제 대화 로그 및 턴별 지연 시간 확인
conv_logs = report.get("conversation_logs")
if isinstance(conv_logs, list) and conv_logs:
    with st.expander("💬 턴별 대화 로그 및 응답 지연(delay_sec) 보기"):
        for entry in conv_logs:
            if not isinstance(entry, dict):
                continue
            t_num = entry.get("turn", "-")
            spk = entry.get("speaker", "")
            txt = entry.get("text", "")
            d_sec = entry.get("delay_sec")
            is_user = entry.get("speaker_role") == "user" or spk == "참여자"
            badges = []
            if is_user and d_sec is not None:
                badges.append(f"응답 지연: {d_sec}초")
            if is_user and is_silence_text(txt):
                badges.append("침묵 인식")
            badge_str = f" (`{' | '.join(badges)}`)" if badges else ""
            st.markdown(f"- **{t_num}턴 | {spk}**{badge_str}: {txt}")

# 12. 코칭 기록 통합 내보내기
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
