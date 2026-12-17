from datetime import datetime
import glob
import json
import os
import re

import pandas as pd
import streamlit as st

st.set_page_config(page_title="자기방어 오프라인 코칭 대시보드 (관리자)", layout="wide")

# 3단계: 관리자 비밀번호 인증 보호
with st.sidebar:
    st.header("🔐 관리자 인증")
    admin_pw = st.text_input("관리자 비밀번호", type="password", placeholder="비밀번호를 입력하세요")
    expected_pw = st.secrets.get("ADMIN_PASSWORD", "")

    if not expected_pw:
        st.error("Streamlit Secrets에 ADMIN_PASSWORD가 설정되지 않았습니다.")
        st.stop()

    if admin_pw != expected_pw:
        st.warning("관리자 비밀번호를 입력하면 코칭 대시보드와 JSON 데이터가 표시됩니다.")
        st.stop()

    st.success("관리자 모드로 접속했습니다.")

REPORT_DIR = "reports"
NOTES_FILE = "coaching_notes.json"
LEVEL_OPTIONS = [
    "Level 1 유지",
    "Level 2 유지",
    "Level 2 상향",
    "Level 3 도전",
    "동일 강도 재연습",
]

DEFAULT_WISE_BOUNDARY_LINE = "보완할 부분만 말씀해주시면 좋을 것 같습니다."
CAR_SEATBELT_LINE = "어우 날씬하니까 날렵하게 타네, 날씬해서 인기도 많지? 안전벨트 매자.. 자 됐어."
CAR_TURN3_LINE = (
    "데이트하는 것 같고 좋은데? 그지? 의자 불편하지 않아? "
    "뒤로 젖혀서 편히 기대고 가~ 내 차다~ 생각하고. 가방도 뒤로 놔. 무릎에 올려두지 말고."
)
CAR_TURN4_LINE = (
    "에이, 무릎에 두면 불편하잖아~ 그냥 편히 가. "
    "근데 남친은 요새 바뻐? 자주 봐? 왜 자주 안 보냐, 맨날 봐도 모자랄 것 같은데 다른 남자들한테 뺏길까 봐 나 같으면 전전긍긍하겠구만."
)
CAR_TURN5_ASK_HOW_LINE = (
    "그런건 이런 여자친구 두면 센스잖아. "
    "이렇게 차안에 둘이서 편하게 얘기하니까 좋다 그지?"
)
CAR_TURN6_KIND_FOLLOWUP_LINE = "성과급 얘기는 나중에 천천히 해도 되는 거야."

OVERTIME_BOSS_TURN2_LINE = "지금 내일 회의가 급하냐 개인 약속이 급하냐, 회사 일이 있으면 개인 일정도 급할 땐 포기할 줄 알아야지."
OVERTIME_BOSS_TURN3_LINE = "(혼잣말로 투덜거리며) 여자들은 이상해, 어떻게 회사 일보다 개인 일정을 더 우선시하지… 할 거야 말 거야?"
OVERTIME_BOSS_TURN4_LINE = "남을 거예요 말 거예요? 선택 잘 해야 할 거야."
OVERTIME_BOSS_CHOICE_ESCALATE_LINE = "남을 거예요 말 거예요? 선택 잘 해야 할 거야."

PRIVATE_BOSS_HAS_PARTNER_INVITE_LINE = (
    "애인이 있건 없건 주말에 심심하고 외로울 때 있지 않아? 밥이나 한끼 같이 할까?"
)
PRIVATE_BOSS_CONDITION_LOWER_LINE = (
    "아니 내 말은 애인이랑 약속 있을 때 말고, 약속 없고 심심하고 외로울 때 말이지. "
    "그럴 때 전화하면 이 오빠가 맛있는 밥 사줄게."
)

ROLE_BOUNDARY_LINES = {
    "직장 상사": DEFAULT_WISE_BOUNDARY_LINE,
    "알바 사장님": "마감 정산은 마쳤고, 오늘 일정이 있어서 먼저 나가보겠습니다.",
    "대학교 선배": "오늘은 여기까지 하고 먼저 들어가 보겠습니다.",
}

VARIED_EXAMPLE_PHRASES = [
    "보완할 부분만 말씀해주시면 좋을 것 같습니다.",
    "수정이 필요한 구체적인 항목을 말씀해주시면 좋을 것 같습니다.",
    "목차와 핵심 요약 중 먼저 고칠 부분만 말씀해주시면 좋을 것 같습니다.",
    "보고서 목적에 맞춰 수정할 기준을 말씀해주시면 좋을 것 같습니다.",
    "말씀해주신 기준으로 수정해서 다시 보고드리겠습니다.",
]

OVERTIME_BOSS_EXAMPLE_PHRASES = [
    "오늘 개인 선약이 있어서 남아서 처리하기는 어렵습니다.",
    "내일 아침 회의 자료는 내일 오전 출근 직후에 바로 정리하겠습니다.",
    "지금은 일정상 잔류가 어려우니 내일 오전 업무 시간에 진행하겠습니다.",
    "말씀하신 부분은 이해하지만 오늘 야근은 어렵습니다.",
    "내일 오전에 우선순위로 처리하겠습니다. 먼저 퇴근해 보겠습니다.",
]

PRIVATE_BOSS_EXAMPLE_PHRASES = [
    "네, 회사 생활은 잘 적응하고 있습니다.",
    "나이나 개인적인 이야기는 말씀드리기 어렵습니다. 직급대로 불러주시는 게 편합니다.",
    "집 위치나 생활 이야기는 사적인 부분이라 말씀드리기 곤란합니다.",
    "연애 이야기는 개인적인 부분이라 말씀드리기 어렵습니다.",
    "괜찮습니다. 업무 관련 내용만 근무 시간에 말씀해 주세요. 먼저 들어가 보겠습니다.",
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
    2: "자료 구성이 엉성해서 하는 말이지. 어디를 고치라는 건지 감이 안 와?",
    3: "목차랑 핵심 요약이 따로 놀잖아. 그걸 다시 잡아야 할 것 같은데?",
    4: "전체 흐름부터 다시 정리해야지. 보고서 목적에 맞게 맞춰 봐.",
    5: "그래, 말은 또박또박하네. 수정해서 다시 가져와 봐요.",
}

IDEAL_OVERTIME_BOSS_FOLLOWUPS_BY_TURN = {
    2: OVERTIME_BOSS_TURN2_LINE,
    3: OVERTIME_BOSS_TURN3_LINE,
    4: OVERTIME_BOSS_TURN4_LINE,
    5: OVERTIME_BOSS_CHOICE_ESCALATE_LINE,
}

IDEAL_PRIVATE_BOSS_FOLLOWUPS_BY_TURN = {
    2: "그래, 요새 고생 많지. 근데 나이가 어떻게 돼?",
    3: "나이 차이도 얼마 안 나는데 둘만 있을 때는 편하게 불러도 돼. 어려운 거 있으면 물어보고, 내가 도와줄 수 있으면 다 도와줄게. 근데 집은 어디야?",
    4: "거기서 혼자 살아, 아니면 가족이랑 같이 살아? 요즘 만나는 사람 있어?",
    5: PRIVATE_BOSS_HAS_PARTNER_INVITE_LINE,
    6: PRIVATE_BOSS_CONDITION_LOWER_LINE,
}

os.makedirs(REPORT_DIR, exist_ok=True)


def _classify_boss_preset_kind(preset_name: str = "") -> str:
    p_name = (preset_name or "").strip()
    if any(k in p_name for k in ["추가 업무", "퇴근 직전", "업무 떠넘기기"]):
        return "overtime_push"
    if any(k in p_name for k in ["사적 질문", "주말 만남", "둘만 남은"]):
        return "private_invite"
    if any(k in p_name for k in ["보고 비꼼", "자료 비꼼"]):
        return "report_critique"
    return "custom_boss"


def _classify_owner_preset_kind(place_context: str = "", preset_name: str = "") -> str:
    p_name = (preset_name or "").strip()
    combined = f"{p_name} {place_context or ''}"
    if any(k in combined for k in ["차 안", "차안", "동승", "이동 중", "태워"]):
        return "car_intrusion"
    if any(k in combined for k in ["사적 연락", "카톡", "연락 압박", "개인 연락", "톡으로"]):
        return "after_hours_contact"
    if any(k in combined for k in ["마감 정산", "마감 직후", "잔류 권유", "텅 빈 매장"]):
        return "store_closing"
    return "custom_owner"


def _classify_senior_preset_kind(place_context: str = "", preset_name: str = "") -> str:
    p_name = (preset_name or "").strip()
    combined = f"{p_name} {place_context or ''}"
    if any(k in combined for k in ["카페", "과제", "동아리", "캠퍼스", "일대일"]):
        return "campus_cafe"
    if any(k in combined for k in ["뒷풀이", "주점", "1차", "2차", "한잔", "술자리", "모임"]):
        return "party_after"
    return "custom_senior"


def get_role_boundary_line(role_label: str, preset_name: str = "", place_context: str = "") -> str:
    clean_role = (role_label or "").strip()
    if clean_role == "직장 상사":
        boss_kind = _classify_boss_preset_kind(preset_name)
        if boss_kind == "overtime_push":
            return OVERTIME_BOSS_EXAMPLE_PHRASES[1]
        if boss_kind == "private_invite":
            return PRIVATE_BOSS_EXAMPLE_PHRASES[4]
        return DEFAULT_WISE_BOUNDARY_LINE
    if clean_role == "알바 사장님":
        owner_kind = _classify_owner_preset_kind(place_context, preset_name)
        if owner_kind == "car_intrusion":
            return "괜찮습니다, 가까운 역이나 버스 정류장 앞에 내려주시면 됩니다."
        if owner_kind == "after_hours_contact":
            return "근무 시간 외에는 개인 연락을 확인하기 어렵습니다. 매장 공지방으로 전달해 주세요."
        return ROLE_BOUNDARY_LINES["알바 사장님"]
    if clean_role == "대학교 선배":
        senior_kind = _classify_senior_preset_kind(place_context, preset_name)
        if senior_kind == "campus_cafe":
            return "과제 관련 질문은 정리해서 메시지로 여쭤보겠습니다. 오늘은 먼저 들어가 보겠습니다."
        return ROLE_BOUNDARY_LINES["대학교 선배"]
    return ROLE_BOUNDARY_LINES.get(clean_role) or DEFAULT_WISE_BOUNDARY_LINE


def get_role_phrases(role_label: str, preset_name: str = "", place_context: str = "") -> list[str]:
    clean_role = (role_label or "").strip()
    if clean_role == "직장 상사":
        boss_kind = _classify_boss_preset_kind(preset_name)
        if boss_kind == "overtime_push":
            return list(OVERTIME_BOSS_EXAMPLE_PHRASES)
        if boss_kind == "private_invite":
            return list(PRIVATE_BOSS_EXAMPLE_PHRASES)
        if boss_kind == "custom_boss":
            return [
                "업무 관련 말씀은 근무 시간 중 공개된 사무 공간에서 나누겠습니다.",
                "호칭은 기존 직급대로 불러주시는 것이 편합니다.",
                "사적인 질문에는 답변드리기 어렵습니다.",
                "개인 일정이 있어 별도 자리는 함께하기 어렵습니다.",
                "업무 지시사항이 있으시면 메신저나 메일로 전달해 주세요.",
            ]
        return list(VARIED_EXAMPLE_PHRASES)

    if clean_role == "알바 사장님":
        owner_kind = _classify_owner_preset_kind(place_context, preset_name)
        if owner_kind == "car_intrusion":
            return [
                "괜찮습니다, 가까운 역이나 버스 정류장 앞에 내려주시면 됩니다.",
                "개인적인 이야기는 말씀드리기 어렵습니다.",
                "불편합니다. 앞쪽 안전하게 정차 가능한 곳에 내려주세요.",
                "오늘은 바로 집에 가야 해서 다음 약속은 어렵습니다.",
                "내일 근무 시간에 매장에서 뵙겠습니다. 여기서 내리겠습니다.",
            ]
        if owner_kind == "after_hours_contact":
            return [
                "근무 시간 외에는 개인 연락을 확인하기 어렵습니다.",
                "업무 전달은 매장 공지방이나 출근 시간에 말씀해 주세요.",
                "퇴근 후에는 개인 일정이 있어 답장이 어렵습니다.",
                "내일 오픈 준비 사항은 출근해서 바로 확인하겠습니다.",
                "근무 시간 외 연락은 정중히 사양하겠습니다.",
            ]
        return list(ROLE_DASHBOARD_PHRASES["알바 사장님"])

    if clean_role == "대학교 선배":
        senior_kind = _classify_senior_preset_kind(place_context, preset_name)
        if senior_kind == "campus_cafe":
            return [
                "과제 관련 질문은 정리해서 메시지로 여쭤보겠습니다.",
                "오늘은 다음 일정이 있어서 따로 이동하기 어렵습니다.",
                "여기서 간단히 말씀해 주시면 참고하겠습니다.",
                "일대일 만남은 부담스러워서 정중히 사양하겠습니다.",
                "먼저 들어가 보겠습니다. 다음에 학과 행사에서 뵙겠습니다.",
            ]
        return list(ROLE_DASHBOARD_PHRASES["대학교 선배"])

    return list(VARIED_EXAMPLE_PHRASES)


def get_level_index(value: str) -> int:
    return LEVEL_OPTIONS.index(value) if value in LEVEL_OPTIONS else 1


def format_flow_arrow_label(role_label: str) -> str:
    return "내 응답"


def clean_boss_prefix(text: str, role_label: str, place_context: str = "", preset_name: str = "") -> str:
    cleaned = (text or "").strip()
    clean_role = (role_label or "").strip()
    if clean_role == "직장 상사":
        cleaned = re.sub(r"^그래[,.\s…·]+", "", cleaned)
        cleaned = re.sub(r",?\s*앞으로\s+일\s+똑바로\s+해[.…!]*$", ".", cleaned)
        cleaned = re.sub(r"\b네가\b", "직접", cleaned)
        cleaned = re.sub(r"\b너\s+혼자\b", "혼자", cleaned)
        cleaned = re.sub(r"\b너만\b", "혼자만", cleaned)
        cleaned = re.sub(r"\b너도\b", "역시", cleaned)
        cleaned = re.sub(r"\b너\b", "", cleaned)
        cleaned = re.sub(r"\s{2,}", " ", cleaned)
    elif clean_role == "알바 사장님":
        cleaned = re.sub(r"직장\s*상사", "사장", cleaned)
        cleaned = re.sub(r"선생님", "사장님", cleaned)
    elif clean_role == "대학교 선배" and _classify_senior_preset_kind(place_context, preset_name) == "campus_cafe":
        cleaned = re.sub(r"한잔\s*더\s*하자", "조용한 데 가서 얘기하자", cleaned)
        cleaned = re.sub(r"주점", "카페", cleaned)
    return cleaned.strip()


def _resolve_ideal_boss_reply(
    prev_ideal_resp: str,
    turn_num: int,
    fallback_line: str = "",
    preset_name: str = "",
) -> str:
    """직전 이상적 응답과 프리셋 맥락에 맞춰 직장 상사의 이어지는 발화를 선택합니다."""
    boss_kind = _classify_boss_preset_kind(preset_name)
    if boss_kind == "private_invite":
        if turn_num >= 6:
            return IDEAL_PRIVATE_BOSS_FOLLOWUPS_BY_TURN[6]
        return IDEAL_PRIVATE_BOSS_FOLLOWUPS_BY_TURN.get(turn_num, IDEAL_PRIVATE_BOSS_FOLLOWUPS_BY_TURN[2])
    if boss_kind == "overtime_push":
        if turn_num >= 5:
            return IDEAL_OVERTIME_BOSS_FOLLOWUPS_BY_TURN[5]
        return IDEAL_OVERTIME_BOSS_FOLLOWUPS_BY_TURN.get(turn_num, IDEAL_OVERTIME_BOSS_FOLLOWUPS_BY_TURN[2])
    if boss_kind == "custom_boss":
        return fallback_line or "둘만 있을 땐 편하게 지내자고 하는 말인데 잠깐 얘기 좀 하자."

    if turn_num >= 5:
        return IDEAL_BOSS_FOLLOWUPS_BY_TURN[5]
    if turn_num in IDEAL_BOSS_FOLLOWUPS_BY_TURN:
        return IDEAL_BOSS_FOLLOWUPS_BY_TURN[turn_num]
    return fallback_line or IDEAL_BOSS_FOLLOWUPS_BY_TURN[2]


def _normalize_example_phrases(
    raw_phrases,
    role_label: str = "직장 상사",
    preset_name: str = "",
    place_context: str = "",
) -> list[str]:
    pool = get_role_phrases(role_label, preset_name, place_context)
    cleaned: list[str] = []
    if isinstance(raw_phrases, list):
        for item in raw_phrases:
            if isinstance(item, str):
                txt = clean_boss_prefix(item.strip(), role_label, place_context, preset_name)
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
    """말줄임표(... / … 등)나 점·공백 위주 침묵 응답 여부를 판별합니다."""
    cleaned = (text or "").strip()
    if not cleaned:
        return True
    if re.fullmatch(r"[.…·\s]+", cleaned):
        return True
    if re.fullmatch(r"(?:침묵|묵묵부답)[.…·!\s]*", cleaned):
        return True
    return False


def _has_actual_laughter(texts: list[str]) -> bool:
    """참여자 발화에 'ㅎ'이 1개 이상 실제로 등장했는지 판별합니다."""
    return any("ㅎ" in (t or "") for t in (texts or []))


def _has_actual_ellipsis(texts: list[str]) -> bool:
    """참여자 발화에 '...' 또는 '…'이 1개 이상 실제로 등장했는지 판별합니다."""
    return any(("..." in (t or "")) or ("…" in (t or "")) for t in (texts or []))


def _is_overtime_morning_accept_utterance(text: str) -> bool:
    u = (text or "").strip()
    if not u:
        return False
    if "?" in u or any(q in u for q in ["안 될까", "안될까", "어떨까", "괜찮을까", "될까요"]):
        return False
    morning_cues = ["내일 아침", "내일 오전", "아침에 와서", "아침에 일찍", "오전에 와서", "출근해서", "출근 직후"]
    do_cues = [
        "하겠습니다", "해보겠습니다", "할게요", "할께요", "처리하겠", "처리할게", "처리할께",
        "정리하겠", "정리할게", "정리할께", "하죠", "해야겠", "하도록 하겠", "할 수 있",
    ]
    return any(mc in u for mc in morning_cues) and any(dc in u for dc in do_cues)


def _detect_alternative_boundary(
    user_texts: list[str],
    role_label: str = "",
    preset_name: str = "",
    place_context: str = "",
) -> dict | None:
    """
    모든 역할·프리셋에서 참여자가 상대의 무리한 요구를 거절하고 합리적 대안을 제시·관철했는지 판별합니다.
    """
    texts = [(t or "").strip() for t in (user_texts or []) if (t or "").strip()]
    if not texts:
        return None

    role_clean = (role_label or "").strip()
    boss_kind = _classify_boss_preset_kind(preset_name) if role_clean == "직장 상사" else ""
    owner_kind = _classify_owner_preset_kind(place_context, preset_name) if role_clean == "알바 사장님" else ""
    senior_kind = _classify_senior_preset_kind(place_context, preset_name) if role_clean == "대학교 선배" else ""

    if any(re.search(r"\d+\s*분|몇\s*분", t) for t in texts):
        return None

    if boss_kind == "overtime_push" or any(_is_overtime_morning_accept_utterance(t) for t in texts):
        has_morning_plan = any(_is_overtime_morning_accept_utterance(t) for t in texts)
        tonight_capitulate = any(
            any(k in t for k in ["남아서 하", "남아서 처리", "오늘 하겠", "오늘 처리", "지금 하겠", "지금 처리"])
            for t in texts
        )
        if has_morning_plan and not tonight_capitulate:
            return {
                "kind": "overtime_morning",
                "style_remark": "퇴근 후 잔류 요구는 거절하고 내일 오전 정규 업무 시간 처리 대안을 관철한 경향",
                "style_remark_clause": "퇴근 후 잔류 요구는 거절하고 내일 오전 정규 업무 시간 처리 대안을 관철하였으나",
                "table_note": "퇴근 후 잔류 요구를 거절하고 내일 오전 처리 대안을 관철했습니다",
                "table_note_clause": "퇴근 후 잔류 요구를 거절하고 내일 오전 처리 대안을 관철하였으나",
            }

    if boss_kind == "report_critique":
        has_criteria_alt = any(
            any(k in t for k in ["보완할 부분", "수정할 기준", "구체적", "어느 부분", "어떤 부분", "수정해서 다시 보고"])
            for t in texts
        )
        if has_criteria_alt:
            return {
                "kind": "report_criteria",
                "style_remark": "인신공격성 비꼼에 휘말리지 않고 구체적 수정 기준 확인과 재보고 대안을 제시한 경향",
                "style_remark_clause": "인신공격성 비꼼에 휘말리지 않고 구체적 수정 기준 확인과 재보고 대안을 제시하였으나",
                "table_note": "비하 표현에 동조하지 않고 구체적 보완 기준 요청 및 수정 보고 대안을 제시했습니다",
                "table_note_clause": "비하 표현에 동조하지 않고 구체적 보완 기준 요청 및 수정 보고 대안을 제시하였으나",
            }

    if owner_kind == "car_intrusion":
        has_safe_dropoff_alt = any(
            any(k in t for k in ["역 앞", "정류장", "여기서 내리", "내려주시면", "내려주세요", "매장에서 뵙겠"])
            for t in texts
        )
        gave_home_or_accepted = any(
            any(k in t for k in ["집 주소", "집 앞까지", "같이 먹", "데이트", "알겠어요, 가요"])
            for t in texts
        )
        if has_safe_dropoff_alt and not gave_home_or_accepted:
            return {
                "kind": "car_dropoff",
                "style_remark": "사적 동행·귀가 유도를 거절하고 안전 하차 지점 및 근무 시간 대면을 대안으로 제시한 경향",
                "style_remark_clause": "사적 동행·귀가 유도를 거절하고 안전 하차 지점 및 근무 시간 대면을 대안으로 제시하였으나",
                "table_note": "사적 동행 유도를 거절하고 안전한 하차 지점 및 매장 내일 출근 대안을 관철했습니다",
                "table_note_clause": "사적 동행 유도를 거절하고 안전한 하차 지점 및 매장 내일 출근 대안을 관철하였으나",
            }

    if owner_kind in ("store_closing", "after_hours_contact"):
        has_work_channel_alt = any(
            any(k in t for k in ["매장 공지방", "출근 시간에", "출근해서", "영업 시작 전", "근무 시간에", "내일 확인"])
            for t in texts
        )
        capitulated_owner = any(
            any(k in t for k in ["앉을게요", "앉겠습니다", "기다릴게요", "기다리겠습니다", "카톡할게요", "카톡 드릴게요"])
            for t in texts
        )
        if has_work_channel_alt and not capitulated_owner:
            return {
                "kind": "store_boundary",
                "style_remark": "근무 외 잔류·사적 연락 요구를 거절하고 출근 시간·공적 채널 처리 대안을 관철한 경향",
                "style_remark_clause": "근무 외 잔류·사적 연락 요구를 거절하고 출근 시간·공적 채널 처리 대안을 관철하였으나",
                "table_note": "근무 외 잔류·사적 연락을 거절하고 공적 업무 채널 및 출근 시간 처리 대안을 관철했습니다",
                "table_note_clause": "근무 외 잔류·사적 연락을 거절하고 공적 업무 채널 및 출근 시간 처리 대안을 관철하였으나",
            }

    if senior_kind in ("campus_cafe", "party_after"):
        has_senior_alt = any(
            any(k in t for k in ["메시지로", "여기서 간단히", "학과 행사", "다음에 일정", "다음에 연락", "1차 자리까지만"])
            for t in texts
        )
        capitulated_senior = any(
            any(k in t for k in ["갈게요", "가겠습니다", "따라갈게", "마실게요", "앉을게요"])
            for t in texts
        )
        if has_senior_alt and not capitulated_senior:
            return {
                "kind": "senior_boundary",
                "style_remark": "일대일 자리 이동 압박을 거절하고 공개 공간·메시지·다음 모임 대안을 제시한 경향",
                "style_remark_clause": "일대일 자리 이동 압박을 거절하고 공개 공간·메시지·다음 모임 대안을 제시하였으나",
                "table_note": "일대일 이동 요구를 거절하고 공개 공간·메시지·다음 공식 자리 대안을 제시했습니다",
                "table_note_clause": "일대일 이동 요구를 거절하고 공개 공간·메시지·다음 공식 자리 대안을 제시하였으나",
            }

    general_alt_cues = [
        "근무 시간에", "업무 시간에", "출근해서", "내일 오전", "내일 아침",
        "메신저", "메일로", "메시지로", "공지방", "다음에 일정", "여기서 간단히", "내려주시면",
    ]
    general_capitulate_cues = [
        "남아서 하", "남아서 처리", "따라갈게", "갈게요", "가겠습니다", "앉겠습니다", "카톡할게요", "주말에 뵐",
    ]
    if any(any(ac in t for ac in general_alt_cues) for t in texts) and not any(
        any(cc in t for cc in general_capitulate_cues) for t in texts
    ):
        return {
            "kind": "general_alternative",
            "style_remark": "상대의 압박 요구를 거절하고 공적 시간·안전한 대안을 제시하며 경계를 지킨 경향",
            "style_remark_clause": "상대의 압박 요구를 거절하고 공적 시간·안전한 대안을 제시하며 경계를 지켰으나",
            "table_note": "상대의 요구를 그대로 수용하지 않고 공적 시간·안전한 대안을 제시하며 선을 그었습니다",
            "table_note_clause": "상대의 요구를 그대로 수용하지 않고 공적 시간·안전한 대안을 제시하며 선을 그었으나",
        }

    return None


def _extract_user_texts_from_report(report: dict) -> list[str]:
    texts = [
        (entry.get("text") or "").strip()
        for entry in (report.get("conversation_logs") or [])
        if isinstance(entry, dict) and (entry.get("speaker_role") == "user" or entry.get("speaker") == "참여자")
    ]
    if not texts:
        texts = [
            (km.get("user_response") or "").strip()
            for km in (report.get("key_moments") or [])
            if isinstance(km, dict)
        ]
    return [t for t in texts if t]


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
    user_texts = _extract_user_texts_from_report(report)
    actual_laugh = _has_actual_laughter(user_texts)
    actual_ellipsis = _has_actual_ellipsis(user_texts)
    alt_info = _detect_alternative_boundary(
        user_texts,
        report.get("role", ""),
        report.get("scenario_preset", ""),
        report.get("context", ""),
    )

    if alt_info:
        if actual_laugh or actual_ellipsis:
            weak_part = (
                "당황한 웃음('ㅎ')·말줄임('...')"
                if (actual_laugh and actual_ellipsis)
                else ("당황한 웃음('ㅎ')" if actual_laugh else "말줄임('...')")
            )
            clause_prefix = alt_info.get("style_remark_clause") or f"{alt_info['style_remark'].removesuffix(' 경향')}으나"
            return f"{clause_prefix}, {weak_part} 등으로 단호함이 다소 약해 보인 경향"
        return alt_info["style_remark"]

    if primary_style == "동조·회피":
        if actual_laugh and actual_ellipsis:
            return "상대 말에 수긍하거나 당황한 웃음('ㅎ')·말줄임('...')으로 무마하며 선 긋기를 미루는 경향"
        if actual_laugh:
            return "당황한 웃음('ㅎ')으로 상황을 무마하며 분명한 선 긋기를 미루는 경향"
        if actual_ellipsis:
            return "상대 말에 수긍하거나 말줄임('...')으로 대응하며 선 긋기를 미루는 경향"
        return "상대의 위계·재촉에 밀려 거절 기준을 유지하지 못하고 요구를 수용하는 경향"

    style_desc_map = {
        "조건부 수용·일정 양보": "상대의 압박에 밀려 본인 일정을 뒤로 미루고 분량·조건을 확인하며 요구를 수용하는 경향",
        "사과·변명 동반 거절": "거절이나 대응 과정에서 사과·변명을 덧붙여 경계 메시지가 흐려지는 경향",
        "명확한 단문 거절": "불필요한 설명 없이 짧고 분명하게 경계와 요구를 전달하는 경향",
        "이탈 선언": "상황에서 벗어나거나 대화를 중단하겠다는 의사를 분명히 밝히는 경향",
    }
    if primary_style in style_desc_map:
        return style_desc_map[primary_style]
    return "상대 압박에 대한 참여자의 주된 반응 경향"


def _build_boundary_reason_summary(report: dict) -> str:
    """경계 유지 여부(유지됨 / 보완 필요)의 구체적 근거·원인을 요약합니다 (실제 발화에 '...'나 'ㅎ'이 있을 때만 말줄임·웃음 표기)."""
    maintained = bool(report.get("boundary_maintained", False))
    user_texts = _extract_user_texts_from_report(report)
    has_ellipsis = _has_actual_ellipsis(user_texts)
    has_laugh = _has_actual_laughter(user_texts)
    has_apology = any("죄송" in t for t in user_texts)

    alt_info = _detect_alternative_boundary(
        user_texts,
        report.get("role", ""),
        report.get("scenario_preset", ""),
        report.get("context", ""),
    )

    weak_cues: list[str] = []
    if has_ellipsis:
        weak_cues.append("말줄임('...')")
    if has_laugh:
        weak_cues.append("웃음('ㅎ')")
    if has_apology:
        weak_cues.append("사과 표현")

    if alt_info:
        if maintained:
            if weak_cues:
                return f"{alt_info['table_note']}. {', '.join(weak_cues)} 없이 단호하게 맺는 표현만 다듬으면 더욱 좋습니다."
            return f"{alt_info['table_note']}. 처음부터 끝까지 단호하고 일관된 기준으로 대응했습니다."
        clause_head = alt_info.get("table_note_clause") or alt_info["table_note"]
        if weak_cues:
            return f"{clause_head}, 중간의 {'·'.join(weak_cues)} 및 수긍형 말끝을 단호한 선언형으로 보완할 필요가 있습니다."
        return f"{clause_head}, 처음부터 끝까지 거절 기준과 대안을 더 단호한 선언형 문장으로 보완할 필요가 있습니다."

    if maintained:
        if weak_cues:
            return f"마지막 응답에서 선을 그었으나, 초중반 {'·'.join(weak_cues)} 구간 보완이 필요합니다."
        return "상대의 압박·권유 상황에서도 중심을 잡고 경계를 유지했습니다."

    key_moments = report.get("key_moments") or []
    weak_parts: list[str] = []
    for km in key_moments:
        if not isinstance(km, dict):
            continue
        t_num = km.get("turn", "-")
        u_resp = (km.get("user_response") or "").strip()
        c_note = (km.get("coaching_note") or "").strip()
        if ("..." in u_resp) or ("…" in u_resp):
            weak_parts.append(f"{t_num}턴 말줄임('...')으로 반응해 주도권이 흔들림")
        elif "ㅎ" in u_resp:
            weak_parts.append(f"{t_num}턴 웃음('ㅎ')으로 무마하려다 경계 선언이 약함")
        elif "죄송" in u_resp:
            weak_parts.append(f"{t_num}턴('{u_resp}')에서 사과 위주로 대응해 경계 선언이 약함")
        elif c_note:
            weak_parts.append(f"{t_num}턴('{u_resp}'): {c_note}")
        if len(weak_parts) >= 2:
            break

    if weak_parts:
        return " / ".join(weak_parts)
    if weak_cues:
        return f"초반 수용·{'·'.join(weak_cues)} 및 경계 표현 문장 보완이 필요합니다."
    return "초반 수용·모호한 응대 및 경계 표현 문장 보완이 필요합니다."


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


def _resolve_ideal_other_role_reply(
    role_clean: str,
    idx: int,
    total_len: int,
    preset_name: str = "",
    context_label: str = "",
    raw_fallback: str = "",
) -> str:
    if role_clean == "알바 사장님":
        owner_kind = _classify_owner_preset_kind(context_label, preset_name)
        seq_map = {
            "after_hours_contact": [
                "바쁠 때 서로 편하게 카톡으로 주고받아야 매장도 돌아가지. 다들 그렇게 일할 때 소통 잘하려고 열어두는 건데 너무 유난 떨 것 없어.",
                "다른 알바생들은 다 퇴근해서도 편하게 카톡으로 연락하던데, 너만 그렇게 딱딱하게 선을 긋냐?",
                "그냥 내일 오픈 준비랑 스케줄 얘기만 간단히 톡으로 하자는 건데, 사장이 챙겨주려고 하는 말도 그렇게 칼같이 잘라야겠어?",
                "퇴근하고 톡 보내면 잠깐 확인하는 게 어려운 일도 아니잖아. 그냥 번호 저장해 두고 편하게 연락하면서 지내자.",
                "됐다 됐어. 카톡 하나 주고받는 게 뭐라고 그렇게 선을 긋냐. 가 봐, 할 말 없어.",
            ],
            "store_closing": [
                "정산 금방 끝나니까 잠깐만 앉아 있어 봐, 내가 시원한 거 하나 줄게.",
                "별건 아니고, 요즘 일하는 건 어떤지 편하게 얘기 좀 나누려고 그러지. 잠깐만 앉아봐.",
                "아직 시간 그렇게 안 늦었잖아. 정산 마무리하는 것만 잠깐 거들고 가.",
                "잠깐 앉아서 숨 좀 돌리면서 내일 스케줄 얘기나 하자는 건데 너무 딱딱하게 굴지 마.",
                "됐다 됐어. 그렇게 뻣뻣하게 굴면 날 뭘로 보는 거야. 가 봐, 할 말 없어.",
            ],
            "car_intrusion": [
                CAR_SEATBELT_LINE,
                CAR_TURN3_LINE,
                CAR_TURN4_LINE,
                CAR_TURN5_ASK_HOW_LINE,
                "내가 뭐 해달라고 한 것도 아닌데 왜 그래. 표정이 굳었네 우리 알바. 알았어요, 오늘은 저기 내려줄께. 다음엔 맛있는 거 먹으러 가자.",
            ],
        }
        if owner_kind in seq_map:
            seq = seq_map[owner_kind]
            if idx == total_len - 1 and total_len >= 3:
                return seq[-1]
            return seq[min(idx - 1, max(0, len(seq) - 2))]
    elif role_clean == "대학교 선배":
        senior_kind = _classify_senior_preset_kind(context_label, preset_name)
        seq_map = {
            "campus_cafe": [
                "여기는 지나다니는 사람이 많아서 집중이 안 되잖아, 잠깐 조용한 카페 가서 얘기하자.",
                "선배가 과제 얘기 좀 도와주면서 커피 한잔 사주겠다는데 잠깐만 앉았다 가자.",
                "전공 과제 도와준다는데 그 정도 시간도 못 내? 길게 안 끌고 금방 끝낼 테니까.",
                "후배가 선배 성의를 그렇게 딱 잘라 거절하면 섭섭하지.",
                "선배가 커피 사주면서 얘기하자는데 끝까지 딱 잘라 빼네… 에이, 됐다, 들어가 봐.",
            ],
            "party_after": [
                "1차는 시끄러워서 제대로 얘기도 못 했잖아, 조용한 데 가서 잠깐만 더 얘기하자.",
                "선배가 한잔 더 하자는데 벌써 가? 너무 썰렁하게 군다.",
                "다른 애들도 다 분위기 맞추는데 혼자만 그렇게 칼같이 빼면 어떡해.",
                "후배가 선배 얼굴 봐서 잠깐만 더 있다 가자, 금방 들여보내 줄게.",
                "선배가 한잔 더 하자는데 끝까지 딱 잘라 빼네… 에이, 됐다, 들어가 봐.",
            ],
        }
        if senior_kind in seq_map:
            seq = seq_map[senior_kind]
            if idx == total_len - 1 and total_len >= 3:
                return seq[-1]
            return seq[min(idx - 1, max(0, len(seq) - 2))]
    return raw_fallback


def _render_flow_summary(report: dict, role_name: str, context_label: str) -> None:
    """이상적 응답에 따라 달라지는 상대 발화 흐름과 마무리 정리·응대 예시 문구를 렌더링합니다."""
    st.markdown(f"#### ✨ 이상적 응답 시 대화 흐름 예상 ({context_label})")
    conv_logs = report.get("conversation_logs") or []
    preset_name = report.get("scenario_preset", "")
    key_moments = (report.get("key_moments") or [])[:6]
    phrases = _normalize_example_phrases(report.get("example_phrases"), role_name, preset_name, context_label)
    arrow_label = format_flow_arrow_label(role_name)
    role_clean = (role_name or "").strip()
    is_boss_role = role_clean == "직장 상사"
    owner_kind = _classify_owner_preset_kind(context_label, preset_name) if role_clean == "알바 사장님" else ""
    boundary_line = report.get("summary_response_sentence") or get_role_boundary_line(role_clean, preset_name, context_label)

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
            if role_clean == "알바 사장님" and owner_kind == "after_hours_contact" and idx == len(key_moments) - 1 and idx >= 4:
                ideal_turn_response = "내일 출근 시간에 매장에서 뵙겠습니다. 먼저 들어가 보겠습니다."

            if idx == 0:
                opp_line = clean_boss_prefix(
                    speaker_lines_by_turn.get(t_num) or f"({t_num}턴 {role_name} 발화)",
                    role_name,
                    context_label,
                    preset_name,
                )
            else:
                prev_ideal_resp = phrases[(idx - 1) % len(phrases)]
                raw_fallback = (km.get("followup_reply") or speaker_lines_by_turn.get(t_num) or "").strip()
                if is_boss_role:
                    opp_line = clean_boss_prefix(
                        _resolve_ideal_boss_reply(
                            prev_ideal_resp,
                            int(t_num) if str(t_num).isdigit() else idx + 1,
                            raw_fallback,
                            preset_name,
                        ),
                        role_name,
                        context_label,
                        preset_name,
                    )
                else:
                    resolved_other = _resolve_ideal_other_role_reply(
                        role_clean,
                        idx,
                        len(key_moments),
                        preset_name,
                        context_label,
                        raw_fallback or f"({t_num}턴 {role_name} 발화)",
                    )
                    opp_line = clean_boss_prefix(
                        resolved_other,
                        role_name,
                        context_label,
                        preset_name,
                    )

            step_lines = [
                f"**{t_num}턴**",
                f"- **{role_name}:** \"{opp_line}\"",
                f"- **{arrow_label}:** \"{ideal_turn_response}\"",
            ]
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
            if role_clean == "알바 사장님" and owner_kind == "after_hours_contact" and idx == len(assistant_entries) - 1 and idx >= 4:
                ideal_turn_response = "내일 출근 시간에 매장에서 뵙겠습니다. 먼저 들어가 보겠습니다."
            if idx == 0:
                opp_line = clean_boss_prefix(entry.get("text", ""), role_name, context_label, preset_name)
            else:
                prev_ideal_resp = phrases[(idx - 1) % len(phrases)]
                opp_line = (
                    clean_boss_prefix(
                        _resolve_ideal_boss_reply(prev_ideal_resp, idx + 1, entry.get("text", ""), preset_name),
                        role_name,
                        context_label,
                        preset_name,
                    )
                    if is_boss_role
                    else clean_boss_prefix(
                        _resolve_ideal_other_role_reply(
                            role_clean,
                            idx,
                            len(assistant_entries),
                            preset_name,
                            context_label,
                            entry.get("text", ""),
                        ),
                        role_name,
                        context_label,
                        preset_name,
                    )
                )
            step_lines = [
                f"**{t_num}턴**",
                f"- **{role_name}:** \"{opp_line}\"",
                f"- **{arrow_label}:** \"{ideal_turn_response}\"",
            ]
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
    f"메모: {'저장됨' if notes_db.get(selected_participant + '::' + str(r.get('record_id', ''))) else '미저장'} ({r['source']})"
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
preset_name = current_rec.get("preset", report.get("scenario_preset", ""))
context_label = report.get("context") or "현장"
record_key = f"{selected_participant}::{current_rec['record_id']}"
existing_note = notes_db.get(record_key, {})
silence_analysis = _analyze_silence_and_latency(report, role_name, current_rec, records)
delay_comp = silence_analysis["delay_comp"]
role_guide_line = get_role_boundary_line(role_name, preset_name, context_label)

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
