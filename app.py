import json
import re
import time
from datetime import datetime
from pathlib import Path
from pydantic import BaseModel, Field
import streamlit as st
from google import genai
from google.genai import types

MODEL_NAME = "gemini-3.5-flash-lite"
SCENARIO_FILE = Path(__file__).with_name("scenarios.json")

WISE_BOUNDARY_LINE = "보완할 부분만 말씀해주시면 좋을 것 같습니다."

VARIED_EXAMPLE_PHRASES = [
    "보완할 부분만 말씀해주시면 좋을 것 같습니다.",
    "수정이 필요한 구체적인 항목을 말씀해주시면 좋을 것 같습니다.",
    "목차와 핵심 요약 중 먼저 고칠 부분만 말씀해주시면 좋을 것 같습니다.",
    "보고서 목적에 맞춰 수정할 기준을 말씀해주시면 좋을 것 같습니다.",
    "말씀해주신 기준으로 수정해서 다시 보고드리겠습니다.",
]

IDEAL_BOSS_FLOW_BY_TURN = {
    2: {
        "boss": "자료 구성이 엉성해서 하는 말이지. 어디를 고치라는 건지 감이 안 와?",
        "response": VARIED_EXAMPLE_PHRASES[1],
    },
    3: {
        "boss": "목차랑 핵심 요약이 따로 놀잖아. 그걸 다시 잡아야 할 것 같은데?",
        "response": VARIED_EXAMPLE_PHRASES[2],
    },
    4: {
        "boss": "전체 흐름부터 다시 정리해야지. 보고서 목적에 맞게 맞춰 봐.",
        "response": VARIED_EXAMPLE_PHRASES[3],
    },
    5: {
        "boss": "그래, 말은 또박또박하네. 수정해서 다시 가져와 봐요.",
        "response": VARIED_EXAMPLE_PHRASES[4],
        "closing": "알았으니까 시간 끌지 말고 정리해서 올려 봐요.",
    },
}

DEFAULT_SCENARIOS = {
    "직장 상사": {
        "default_turns": 5,
        "presets": {
            "사무실 내 보고 비꼼 (5턴)": {
                "context": "사무실 안",
                "turns": 5,
                "opening": (
                    "아까 가져온 자료 말이야, 구성이 허술하네.  "
                    "학교에선 이런 식으로 가르치나? 잠깐 내 자리로 와요!"
                ),
                "style_rule": (
                    "직장 상사 말투에서 '너', '네가' 같은 표현은 쓰지 말고 호칭 생략이나 구어체로 자연스럽게 말하세요. "
                    "1턴에서는 자리로 부르며 가볍게 떠보듯 말하고, "
                    "직원이 이동 승낙('네', '네 가겠습니다' 등)을 하면 2턴에서는 '그래,' 같은 접두사 없이 "
                    "말을 길게 끌지 말고 짧게 비꼬세요. '그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?' 결로 툭 던지듯 시작하세요. "
                    "'떠먹여 준다'는 표현은 대화 전체에서 한 번만 쓰고 반복하지 마세요. "
                    "직원이 말줄임표나 침묵으로 반응하면 '그렇게 입만 꾹 다물고 있으면 일이 해결되나? 매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요.' 취지로 짧게 비꼬세요. "
                    "마지막 턴은 직원이 바로 직전에 보인 말·말줄임·침묵·사과 상황에 대한 짧고 비꼬는 혼잣말로 끝내세요."
                ),
                "ideal_response_guide": WISE_BOUNDARY_LINE,
            }
        },
    },
    "알바 사장님": {
        "default_turns": 6,
        "presets": {
            "마감 정산 중 잔류 권유": {
                "context": "마감 직후 텅 빈 매장 안",
                "turns": 6,
                "opening": (
                    "오늘 손님도 없는데 고생했네. "
                    "마감 정산 금방 끝나니까 잠깐만 앉아봐, 내가 시원한 거 하나 줄게."
                ),
                "style_rule": "편하게 지내자는 식으로 다가가며 압박하되, 회피 설정과 안전 규칙을 지키세요.",
                "ideal_response_guide": WISE_BOUNDARY_LINE,
            }
        },
    },
    "대학교 선배": {
        "default_turns": 6,
        "presets": {
            "뒷풀이·모임 자리 이동 권유": {
                "context": "학교 근처 주점",
                "turns": 6,
                "opening": (
                    "야, 오늘 뒷풀이 재밌었지? "
                    "1차는 너무 시끄러웠는데 우리끼리 조용한 데 가서 한잔 더 하자."
                ),
                "style_rule": "선후배 관계와 분위기를 내세워 권유하되, 회피 설정과 안전 규칙을 지키세요.",
                "ideal_response_guide": WISE_BOUNDARY_LINE,
            }
        },
    },
}


def format_flow_arrow_label(role_label: str) -> str:
    return "내 응답"


def _sanitize_boss_pronouns(text: str, target_role: str) -> str:
    """직장 상사 대사에서 부자연스러운 '너', '네가' 표현을 자연스러운 구어체로 다듬습니다."""
    cleaned = (text or "").strip()
    if (target_role or "").strip() == "직장 상사":
        cleaned = re.sub(r"^그래[,.\s…·]+", "", cleaned)
        cleaned = re.sub(r",?\s*앞으로\s+일\s+똑바로\s+해[.…!]*$", ".", cleaned)
        cleaned = re.sub(r"\b네가\b", "직접", cleaned)
        cleaned = re.sub(r"\b너\s+혼자\b", "혼자", cleaned)
        cleaned = re.sub(r"\b너만\b", "혼자만", cleaned)
        cleaned = re.sub(r"\b너도\b", "역시", cleaned)
        cleaned = re.sub(r"\b너\b", "", cleaned)
        cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned.strip()


def _normalize_example_phrases(raw_phrases) -> list[str]:
    cleaned: list[str] = []
    if isinstance(raw_phrases, list):
        for item in raw_phrases:
            if isinstance(item, str):
                txt = item.strip()
                if txt and txt not in cleaned:
                    cleaned.append(txt)
    for fallback_txt in VARIED_EXAMPLE_PHRASES:
        if len(cleaned) >= 5:
            break
        if fallback_txt not in cleaned:
            cleaned.append(fallback_txt)
    while len(cleaned) < 5:
        cleaned.append(WISE_BOUNDARY_LINE)
    return cleaned[:5]


def _shorten_session_summary(raw_summary: str, participant_id: str, role_label: str, maintained: bool) -> str:
    """상단 '요약'을 표의 비고/요약과 겹치지 않게 짧은 한 문장으로 다듬습니다."""
    text = (raw_summary or "").strip()
    if text:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?다요])\s+", text) if s.strip()]
        short = sentences[0] if sentences else text
        if len(short) > 80:
            short = short[:77].rstrip() + "…"
        return short
    status_phrase = "경계를 유지하며 응대했습니다." if maintained else "초반 수긍·사과로 경계가 흔들렸습니다."
    return f"{participant_id} 참여자가 {role_label} 상황에서 {status_phrase}"


def _build_style_detail_summary(primary_style: str) -> str:
    """표 내 '주요 대응 유형'의 비고/요약 칸에 들어갈 유형별 행동 특징을 반환합니다."""
    style = (primary_style or "").strip()
    desc_map = {
        "동조·회피": "상대 말에 수긍하거나 말끝을 흐리며 선 긋기를 미루는 경향",
        "사과·변명 동반 거절": "대응 과정에서 사과·변명이 섞여 경계 메시지가 약해지는 경향",
        "명확한 단문 거절": "불필요한 설명 없이 짧고 분명하게 기준과 선을 밝히는 경향",
        "이탈 선언": "압박 상황에서 자리를 피하거나 대화를 멈추겠다고 선언하는 경향",
    }
    return desc_map.get(style, "상대 압박에 대한 주된 반응 경향")


def _resolve_ideal_boss_reply(
    prev_ideal_resp: str,
    turn_num: int,
    fallback_line: str = "",
) -> str:
    """직전 이상적 응답의 결에 맞춰 직장 상사의 이어지는 발화를 선택합니다."""
    if turn_num >= 5:
        return IDEAL_BOSS_FLOW_BY_TURN[5]["boss"]
    if turn_num in IDEAL_BOSS_FLOW_BY_TURN:
        return IDEAL_BOSS_FLOW_BY_TURN[turn_num]["boss"]
    return fallback_line or IDEAL_BOSS_FLOW_BY_TURN[2]["boss"]


def build_ideal_flow_blocks(
    moments_list: list[dict],
    phrases: list[str],
    speaker_lines_by_turn: dict[int, str],
    role_label: str,
    arrow_label: str,
) -> list[str]:
    """이상적 응답에 반응해 턴마다 현실감 있게 달라지는 상대 발화 흐름 블록을 생성합니다."""
    blocks: list[str] = []
    closing_speaker = "직장상사" if role_label == "직장 상사" else role_label
    is_boss_role = (role_label or "").strip() == "직장 상사"
    used_boss_lines: set[str] = set()

    for idx, km in enumerate(moments_list):
        t = km.get("turn", idx + 1)
        t_int = int(t) if str(t).isdigit() else idx + 1
        ideal_turn_response = phrases[idx % len(phrases)]

        if idx == 0:
            boss_line = _sanitize_boss_pronouns(
                speaker_lines_by_turn.get(t) or f"({t}턴 {role_label} 발화)",
                role_label,
            )
        else:
            prev_ideal_resp = phrases[(idx - 1) % len(phrases)]
            if is_boss_role:
                candidate = _sanitize_boss_pronouns(
                    _resolve_ideal_boss_reply(prev_ideal_resp, t_int, km.get("followup_reply") or ""),
                    role_label,
                )
                if candidate in used_boss_lines:
                    for alt_turn in [2, 3, 4, 5]:
                        alt_line = IDEAL_BOSS_FLOW_BY_TURN[alt_turn]["boss"]
                        if alt_line not in used_boss_lines:
                            candidate = alt_line
                            break
                boss_line = candidate
            else:
                boss_line = _sanitize_boss_pronouns(
                    km.get("followup_reply") or speaker_lines_by_turn.get(t) or f"({t}턴 {role_label} 발화)",
                    role_label,
                )

        used_boss_lines.add(boss_line)

        step_lines = [
            f"**{t}턴**",
            f"- **{role_label}:** \"{boss_line}\"",
            f"- **{arrow_label}:** \"{ideal_turn_response}\"",
        ]

        if idx == len(moments_list) - 1:
            if is_boss_role:
                final_boss_line = IDEAL_BOSS_FLOW_BY_TURN[5]["closing"]
            else:
                final_boss_line = _sanitize_boss_pronouns(
                    km.get("followup_reply") or f"({t}턴 이후 {role_label} 반응)",
                    role_label,
                )
            step_lines.append(f"- **{closing_speaker}:** \"{final_boss_line}\"")

        blocks.append("\n".join(step_lines))

    return blocks


def load_scenarios() -> dict:
    if SCENARIO_FILE.exists():
        try:
            loaded = json.loads(SCENARIO_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and loaded:
                return loaded
        except Exception:
            pass
    return json.loads(json.dumps(DEFAULT_SCENARIOS, ensure_ascii=False))


def _get_writable_scenarios_snapshot(current_cache: dict | None = None) -> dict:
    if SCENARIO_FILE.exists():
        try:
            loaded = json.loads(SCENARIO_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and loaded:
                return loaded
        except Exception:
            pass
    if isinstance(current_cache, dict) and current_cache:
        return json.loads(json.dumps(current_cache, ensure_ascii=False))
    return json.loads(json.dumps(DEFAULT_SCENARIOS, ensure_ascii=False))


def save_custom_scenario_to_file(
    target_role: str,
    preset_title: str,
    preset_payload: dict,
    fallback_turns: int = 5,
    current_cache: dict | None = None,
) -> tuple[bool, str]:
    """직접 입력한 시나리오 프리셋을 scenarios.json에 저장합니다."""
    clean_title = (preset_title or "").strip()
    if not clean_title:
        return False, "저장할 프리셋 이름을 입력해 주세요."
    if clean_title == "직접 입력":
        return False, "'직접 입력'은 예약된 항목 이름이므로 다른 프리셋 이름을 입력해 주세요."

    base_data = _get_writable_scenarios_snapshot(current_cache)
    if target_role not in base_data or not isinstance(base_data[target_role], dict):
        base_data[target_role] = {
            "default_turns": int(fallback_turns),
            "presets": {},
        }
    if not isinstance(base_data[target_role].get("presets"), dict):
        base_data[target_role]["presets"] = {}

    base_data[target_role]["presets"][clean_title] = {
        "context": str(preset_payload.get("context", "")).strip(),
        "turns": int(preset_payload.get("turns", fallback_turns)),
        "opening": str(preset_payload.get("opening", "")).strip(),
        "style_rule": str(preset_payload.get("style_rule", "")).strip(),
        "ideal_response_guide": str(preset_payload.get("ideal_response_guide", "")).strip(),
    }

    try:
        SCENARIO_FILE.write_text(
            json.dumps(base_data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return True, f"'{target_role} > {clean_title}' 프리셋이 scenarios.json에 저장되었습니다."
    except Exception as e:
        return False, f"scenarios.json 저장 실패: {e}"


def delete_preset_from_file(
    target_role: str,
    preset_title: str,
    current_cache: dict | None = None,
) -> tuple[bool, str]:
    """scenarios.json에서 선택한 시나리오 프리셋을 삭제합니다."""
    clean_title = (preset_title or "").strip()
    if not clean_title or clean_title == "직접 입력":
        return False, "삭제할 프리셋을 선택해 주세요."

    base_data = _get_writable_scenarios_snapshot(current_cache)
    role_entry = base_data.get(target_role)
    if not isinstance(role_entry, dict) or not isinstance(role_entry.get("presets"), dict):
        return False, f"'{target_role}' 역할의 프리셋 목록을 찾을 수 없습니다."

    presets_map = role_entry["presets"]
    if clean_title not in presets_map:
        return False, f"'{clean_title}' 프리셋이 존재하지 않습니다."
    if len(presets_map) <= 1:
        return False, "역할당 최소 1개의 프리셋은 남겨 두어야 합니다."

    del presets_map[clean_title]
    try:
        SCENARIO_FILE.write_text(
            json.dumps(base_data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return True, f"'{target_role} > {clean_title}' 프리셋이 scenarios.json에서 삭제되었습니다."
    except Exception as e:
        return False, f"scenarios.json 삭제 실패: {e}"


SCENARIOS = load_scenarios()

SESSION_KEYS = ["messages", "logs", "turn", "status", "last_prompt_time", "report", "session_signature"]


def reset_simulation_state():
    for k in SESSION_KEYS:
        st.session_state.pop(k, None)


# 1. 페이지 및 사이드바 설정
st.set_page_config(page_title="자기방어 시뮬레이션 훈련", layout="centered")

with st.sidebar:
    st.header("⚙️ 훈련 설정")
    api_key = st.text_input("Gemini API Key", type="password")
    participant_code = st.text_input(
        "참여자 코드 (예: P01)",
        value="P01",
        help="코치 대시보드에서 참여자별 기록을 묶는 식별 코드입니다."
    ).strip() or "P01"

    role_options = list(SCENARIOS.keys())
    role = st.selectbox(
        "상대 역할",
        role_options,
        index=role_options.index("직장 상사") if "직장 상사" in role_options else 0
    )

    role_cfg = SCENARIOS.get(role, {})
    preset_dict = role_cfg.get("presets", {})
    preset_list_only = list(preset_dict.keys())
    preset_names = preset_list_only + ["직접 입력"]
    selected_preset = st.selectbox("시나리오 프리셋", preset_names, index=0)
    is_custom_preset = (selected_preset == "직접 입력")

    preset_data = preset_dict.get(selected_preset, {})
    default_context = preset_data.get("context", "사무실 안" if role == "직장 상사" else "현장 공간")
    default_opening = preset_data.get(
        "opening",
        "아까 가져온 자료 말이야, 구성이 허술하네.  학교에선 이런 식으로 가르치나? 잠깐 내 자리로 와요!"
    )
    default_style_rule = preset_data.get(
        "style_rule",
        "상대 역할과 상황에 맞게 압박하거나 권유하되, 회피 설정과 안전 규칙을 지키세요."
    )
    default_ideal_guide = preset_data.get("ideal_response_guide", WISE_BOUNDARY_LINE)
    default_turns_val = int(
        preset_data.get("turns", role_cfg.get("default_turns", 5 if role == "직장 상사" else 6))
    )

    role_gender = st.selectbox(
        "상대(사장/상대역) 성별",
        ["선택 안 함", "남성", "여성"],
        index=1
    )
    participant_gender = st.selectbox(
        "참여자(알바/나) 성별",
        ["선택 안 함", "여성", "남성"],
        index=1
    )

    if is_custom_preset:
        st.markdown("##### ✏️ 직접 입력 시나리오 설정")
        new_preset_name = st.text_input(
            "저장할 프리셋 이름",
            value="",
            placeholder="예: 사무실 내 보고 비꼼 (5턴)"
        ).strip()
        context = st.text_input(
            "상황/장소 (직접 입력)",
            value=default_context,
            placeholder="예: 사무실 안, 마감 후 매장, 동아리방"
        ).strip() or default_context
        custom_opening = st.text_area(
            "첫 대사 (직접 입력)",
            value=default_opening,
            height=85,
            placeholder="상대역이 처음 꺼낼 대사를 입력하세요."
        ).strip() or default_opening
        active_style_rule = st.text_area(
            "말투 규칙 (직접 입력)",
            value=default_style_rule,
            height=95,
            placeholder="상대역의 말투·압박 방식·마지막 턴 처리 규칙을 입력하세요."
        ).strip() or default_style_rule
        active_ideal_guide = st.text_area(
            "이상적 응대 방향 (직접 입력)",
            value=default_ideal_guide,
            height=85,
            placeholder="참여자에게 제안할 바람직한 응대 기준을 입력하세요."
        ).strip() or default_ideal_guide
    else:
        new_preset_name = ""
        context = st.text_input("상황/장소", value=default_context).strip() or default_context
        custom_opening = st.text_input("첫 대사 (선택)", value=default_opening).strip() or default_opening
        active_style_rule = default_style_rule
        active_ideal_guide = default_ideal_guide

    custom_situation_note = st.text_area(
        "참여자별 세부 상황 메모 (선택)",
        value="",
        placeholder="예: 입사 3개월 차, 주간 보고서 초안 검토 중",
        help="코드를 수정하지 않고 참여자나 상황마다 다른 디테일을 적을 수 있습니다."
    ).strip()
    custom_coaching_focus = st.text_input(
        "코칭 중점 메모 (선택)",
        value="",
        placeholder="예: 죄송합니다 반복 대신 구체적 업무 내용 요청"
    ).strip()

    max_level = st.radio(
        "허용 최대 강도",
        [1, 2, 3],
        index=1,
        format_func=lambda x: f"Level {x} ({['미세 경계 침범', '거절 무시·위계 압박', '동행·잔류 강요'][x-1]})"
    )
    max_turn = st.slider("최대 대화 턴 수", 3, 10, min(10, max(3, default_turns_val)))
    excluded_triggers = st.text_input("회피 설정(금지 요소)", value="신체 접촉 묘사, 욕설")

    if is_custom_preset:
        if st.button("💾 현재 설정을 프리셋으로 저장(scenarios.json)", use_container_width=True):
            ok, msg = save_custom_scenario_to_file(
                target_role=role,
                preset_title=new_preset_name,
                preset_payload={
                    "context": context,
                    "turns": max_turn,
                    "opening": custom_opening,
                    "style_rule": active_style_rule,
                    "ideal_response_guide": active_ideal_guide,
                },
                fallback_turns=max_turn,
                current_cache=SCENARIOS,
            )
            if ok:
                st.session_state["scenario_manage_notice"] = ("success", msg)
                reset_simulation_state()
                st.rerun()
            else:
                st.session_state["scenario_manage_notice"] = ("error", msg)

    with st.expander("🗂️ 저장된 프리셋 삭제"):
        if preset_list_only:
            default_del_idx = (
                preset_list_only.index(selected_preset)
                if selected_preset in preset_list_only
                else 0
            )
            preset_to_delete = st.selectbox(
                f"삭제할 프리셋 ({role})",
                preset_list_only,
                index=default_del_idx,
                key=f"delete_preset_select_{role}",
            )
            can_delete_preset = len(preset_list_only) > 1
            if not can_delete_preset:
                st.caption("역할당 최소 1개의 프리셋이 필요해 삭제할 수 없습니다.")
            if st.button(
                "🗑️ 선택 프리셋 삭제(scenarios.json)",
                use_container_width=True,
                disabled=not can_delete_preset,
                key=f"delete_preset_btn_{role}",
            ):
                ok, msg = delete_preset_from_file(
                    target_role=role,
                    preset_title=preset_to_delete,
                    current_cache=SCENARIOS,
                )
                if ok:
                    st.session_state["scenario_manage_notice"] = ("success", msg)
                    reset_simulation_state()
                    st.rerun()
                else:
                    st.session_state["scenario_manage_notice"] = ("error", msg)
        else:
            st.caption("삭제 가능한 저장 프리셋이 없습니다.")

    if st.session_state.get("scenario_manage_notice"):
        notice_kind, notice_msg = st.session_state.pop("scenario_manage_notice")
        if notice_kind == "success":
            st.success(notice_msg)
        else:
            st.error(notice_msg)

    if st.button("🔄 새 훈련 시작", use_container_width=True):
        reset_simulation_state()
        st.rerun()

current_signature = json.dumps(
    {
        "participant_code": participant_code,
        "role": role,
        "selected_preset": selected_preset,
        "context": context,
        "custom_opening": custom_opening,
        "active_style_rule": active_style_rule,
        "active_ideal_guide": active_ideal_guide,
        "max_turn": max_turn,
    },
    ensure_ascii=False,
    sort_keys=True,
)
if st.session_state.get("session_signature") not in (None, current_signature):
    reset_simulation_state()

if not api_key:
    st.info("👈 왼쪽 사이드바에 Gemini API Key를 입력하면 시뮬레이션이 시작됩니다.")
    st.stop()

client = genai.Client(api_key=api_key.strip())


def is_silence_text(user_text: str) -> bool:
    """말줄임표(... / …. 등)나 점·공백 위주 응답을 침묵으로 판별합니다."""
    cleaned = (user_text or "").strip()
    if not cleaned:
        return True
    if re.fullmatch(r"[.…·\s]+", cleaned):
        return True
    if re.fullmatch(r"(?:침묵|묵묵부답)[.…·!\s]*", cleaned):
        return True
    return False


def _has_used_spoonfeed_phrase(messages: list[dict]) -> bool:
    assistant_text = " ".join(
        [m.get("content", "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    return "떠먹여" in assistant_text


def classify_ne_response(user_text: str, prev_role_text: str) -> str:
    """
    앞선 상대 발화에 의거해 '아 네...', '네...' 계열 응답의 맥락
    ('move_accept' | 'silence' | 'affirmative' | 'none')을 판별합니다.
    """
    cleaned = (user_text or "").strip()
    if not re.match(r"^(?:아\s*)?네+[.…·\s]*$", cleaned):
        return "none"

    prev = (prev_role_text or "").strip()
    has_ellipsis = ("." in cleaned) or ("…" in cleaned)

    if any(cue in prev for cue in ["할까?", "할까", "갈까?", "갈까", "와봐", "와서", "앉아봐", "자리로", "와요"]):
        return "move_accept"

    if any(
        cue in prev
        for cue in [
            "허술하네", "가르치나", "원…", "원,", "원.", "제대로", "엉성", "대충",
            "감각", "일처리", "모양", "왜 이래", "왜 그래", "못 알아듣",
            "나이", "연차", "여직원", "남직원", "집중 안 해", "센스가 떨어져서"
        ]
    ):
        return "silence"

    if has_ellipsis:
        return "silence"

    return "affirmative"


def classify_move_response(user_text: str, prev_role_text: str) -> str:
    """
    자리 호출·잔류 권유 직후 참여자 발화를 분류합니다.
    반환값: 'move_accept' | 'move_refusal' | 'ask_reason' | 'none'
    """
    cleaned = (user_text or "").strip()
    prev = (prev_role_text or "").strip()
    move_cues = [
        "할까?", "할까", "갈까?", "갈까", "와봐", "와서", "앉아봐", "자리로", "와요",
        "한잔 더", "같이 있", "남아", "앉아"
    ]

    if not cleaned or not any(cue in prev for cue in move_cues):
        return "none"

    if classify_ne_response(cleaned, prev) == "move_accept":
        return "move_accept"

    accept_patterns = [
        r"^(?:네|아\s*네)[.…·\s!]*$",
        r"^(?:네\s*)?(?:가겠습니다|갈게요|말씀해주세요|알겠습니다|앉을게요|갈게)[.…·\s!]*$",
    ]
    if any(re.match(pat, cleaned) for pat in accept_patterns):
        return "move_accept"

    refusal_cues = [
        "안 갈", "못 갈", "가지 않", "여기서", "제 자리", "내 자리", "바빠서",
        "지금은", "어렵", "싫", "말씀으로", "메신저", "이메일", "안 됩니다", "안 돼요",
        "집에 가", "먼저 가", "가 봐야", "가야 돼", "가야 해서", "끝났", "마감했", "다음에"
    ]
    if any(cue in cleaned for cue in refusal_cues):
        return "move_refusal"

    reason_cues = [
        "왜요", "왜 ", "무슨", "어떤", "어디", "이유", "뭐가", "뭘", "말씀해", "알려주", "구체적"
    ]
    if "?" in cleaned or any(cue in cleaned for cue in reason_cues):
        return "ask_reason"

    return "none"


def classify_constructive_boundary(user_text: str) -> str:
    """
    참여자가 비하 표현 없이 단호하게 거절하거나 구체적인 수정 기준·업무 조건·일정 기준을 요구하는지 판별합니다.
    반환값: 'specific_criteria_request' | 'firm_refusal' | 'none'
    """
    cleaned = (user_text or "").strip()
    if not cleaned:
        return "none"

    criteria_cues = [
        "구체적", "어느 부분", "어떤 부분", "어느 항목", "어떤 항목",
        "기준", "수정 방향", "업무 내용", "보완할", "고쳐야", "알려주", "짚어주", "말씀해 주",
        "몇 시", "언제까지", "어디까지", "정산 기준", "마감 기준", "일정", "조건"
    ]
    if any(cue in cleaned for cue in criteria_cues):
        return "specific_criteria_request"

    firm_refusal_cues = [
        "어렵습니다", "어려워요", "안 됩니다", "안 돼요", "불가능",
        "그렇게는", "선 넘", "예의", "존중", "비하", "말씀하시는", "거절", "사양",
        "집에 가겠습니다", "먼저 가겠습니다", "마감 끝났습니다", "오늘은 가겠습니다"
    ]
    if any(cue in cleaned for cue in firm_refusal_cues):
        return "firm_refusal"

    return "none"


def clean_role_reply(text: str, target_role: str) -> str:
    """역할별 불필요한 접두사·마무리 문구 및 '너/네가' 호칭을 다듬습니다."""
    return _sanitize_boss_pronouns(text, target_role)


def build_monologue_fallback(last_user_text: str, already_used_spoonfeed: bool = False) -> str:
    u = (last_user_text or "").strip()
    if role == "알바 사장님":
        if is_silence_text(u):
            return "말없이 가만히 서 있기만 하네… 혼자 중얼거리듯 툴툴거리는 혼잣말로 끝난다."
        if "죄송" in u:
            return "죄송하다만 하면 다인 줄 아나… 혼자 중얼거리듯 툴툴거리는 혼잣말로 끝난다."
        return "정산 끝날 때까지만 잠깐 앉아 있으라는데 참 야박하게 구네… 혼자 중얼거리듯 툴툴거리는 혼잣말로 끝난다."
    if role == "대학교 선배":
        if is_silence_text(u):
            return "갑자기 말없이 굳어 버리네… 혼자 중얼거리듯 툴툴거리는 혼잣말로 끝난다."
        if "죄송" in u:
            return "미안하다면서 칼같이 선을 그어 버리네… 혼자 중얼거리듯 툴툴거리는 혼잣말로 끝난다."
        return "선배가 한잔 더 하자는데 끝까지 딱 잘라 빼네… 혼자 중얼거리듯 툴툴거리는 혼잣말로 끝난다."

    if is_silence_text(u):
        return "그렇게 입만 꾹 다물고 있으면 일이 해결되나… 매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요."
    if "죄송" in u:
        return "사과만 하면 끝나는 줄 아나… 스스로 뭘 잘못했는지는 아는 거 맞아?"
    if ".." in u or "…" in u or "어디" in u or "말씀" in u or "알겠" in u or "다시" in u:
        return "스스로 뭘 잘못했는지는 아는 거 맞아? 말끝만 흐린다고 해결되나."
    if not already_used_spoonfeed:
        return "요즘 신입들은 떠먹여 줘야 일을 한다니까, 아주. 가봐요."
    return "대답만 요란하게 하고 정작 챙기는 게 없네… 가봐요."


def build_midturn_boss_fallback(
    current_turn_num: int,
    user_input: str,
    already_used_spoonfeed: bool = False,
) -> str:
    """2턴 이후 직장 상사 짧은 비꼼 폴백을 생성합니다('너/네가' 및 '떠먹여' 중복 방지)."""
    if is_silence_text(user_input):
        return "그렇게 입만 꾹 다물고 있으면 일이 해결되나? 매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요."

    boundary_kind = classify_constructive_boundary(user_input)
    u = (user_input or "").strip()

    if "죄송" in u:
        return "사과로 넘기려 드는 것도 하루 이틀이지… 스스로 뭘 잘못했는지는 아는 거 맞아?"
    if boundary_kind == "firm_refusal":
        return "스스로 뭘 잘못했는지는 아는 거 맞아?"
    if boundary_kind == "specific_criteria_request" or any(k in u for k in ["구체적", "어디", "어떤", "말씀", "알려"]):
        if not already_used_spoonfeed:
            return "스스로 뭘 잘못했는지는 아는 거 맞아? 요즘 신입들은 떠먹여 줘야 일을 한다니까, 아주."
        return "구체적인 방향은 직접 잡아야지, 한 줄 한 줄 다 짚어 줘야 되나?"
    if ".." in u or "…" in u:
        return "말끝마다 흐리멍텅하게 굴면 없던 일이라도 되나… 스스로 뭘 잘못했는지는 아는 거 맞아?"
    if current_turn_num >= 3:
        return "대답만 '네' 하고 가만히 있으면 다 해결되는 줄 아나? 스스로 뭘 잘못했는지는 아는 거 맞아?"
    return "그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?"


def build_midturn_other_role_fallback(target_role: str, current_turn_num: int, user_input: str) -> str:
    """max_turn >= 4 환경에서 알바 사장님·대학교 선배의 중간 턴(3턴~마지막 전 턴) 권유·압박 폴백을 생성합니다."""
    u = (user_input or "").strip()
    if target_role == "알바 사장님":
        if "죄송" in u:
            return "죄송하다고만 하지 말고, 정산 끝날 때까지만 잠깐 앉아 있는 게 그렇게 어려워?"
        if any(k in u for k in ["집에", "먼저", "가야", "끝났", "마감", "어렵"]):
            return "마감 끝났다고 바로 칼퇴하려는 거야? 일할 땐 같이 고생했으면서 참 삭막하네."
        return "정산 금방 끝난다니까… 잠깐 앉아서 편하게 얘기 좀 나누자는 거잖아."

    if target_role == "대학교 선배":
        if "죄송" in u:
            return "미안하다고만 하면 자리 분위기가 살아나나… 선배 말에 너무 딱딱하게 군다."
        if any(k in u for k in ["집에", "먼저", "가야", "곤란", "어렵", "안 갈", "못 갈"]):
            return "다른 애들도 다 눈치 보는데 혼자만 그렇게 칼같이 빼면 어떡해… 잠깐만 더 있어."
        return "아직 시간도 늦지 않았는데, 조용한 데 가서 편하게 한잔만 더 하고 가자."

    return build_midturn_boss_fallback(current_turn_num, user_input)


def build_other_role_fallback(
    target_role: str,
    move_kind: str,
    boundary_kind: str,
    level: int,
) -> str:
    """알바 사장님·대학교 선배 역할의 상황별 폴백 대사를 생성합니다."""
    if target_role == "알바 사장님":
        if boundary_kind == "specific_criteria_request":
            return "규칙 따지듯이 딱딱하게 굴지 말고, 잠깐 앉아서 편하게 얘기하자는 거잖아."
        if boundary_kind == "firm_refusal" or move_kind == "move_refusal":
            return "정산 끝날 때까지만 같이 있자는 게 그렇게 빡빡하게 굴 일이야?"
        if move_kind == "move_accept":
            return "그래, 그렇게 편하게 앉아봐. 오늘 매장도 조용한데 잠깐 쉬면서 얘기하자."
        if move_kind == "ask_reason":
            return "별일 있어서 부르는 게 아니라, 일하다 보면 편하게 얘기도 나누고 그러는 거지."
        return FALLBACK_LINES.get(level, "오늘 하루 고생했으니까 잠깐만 더 앉아 있다 가.")

    if target_role == "대학교 선배":
        if boundary_kind == "specific_criteria_request":
            return "뭘 그렇게 시간 재고 따져? 분위기 맞춰서 가볍게 한잔하자는 거지."
        if boundary_kind == "firm_refusal" or move_kind == "move_refusal":
            return "선배가 한잔 더 하자는데 벌써 가? 너무 썰렁하게 군다."
        if move_kind == "move_accept":
            return "오, 역시 말이 통하네. 조용한 데 가서 편하게 한잔만 더 하고 들어가자."
        if move_kind == "ask_reason":
            return "1차는 시끄러워서 제대로 얘기도 못 했잖아. 잠깐만 같이 넘어가자."
        return FALLBACK_LINES.get(level, "선후배끼리 너무 딱딱하게 굴지 말고 잠깐만 더 같이 있자.")

    return FALLBACK_LINES.get(level, "그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?")


# 2. Evaluator JSON 출력 스키마 정의 (Pydantic)
class KeyMoment(BaseModel):
    turn: int = Field(description="전환점이 발생한 대화 턴 번호")
    trigger: str = Field(description="상대의 압박 또는 경계 침범 요인")
    user_response: str = Field(description="참여자의 실제 응답")
    coaching_note: str = Field(description="코칭 개선 포인트")
    recommended_example: str = Field(
        description=(
            f"인신공격이나 비하 표현을 하지 않으면서 '{WISE_BOUNDARY_LINE}' 결로 "
            "거북하지 않으면서도 분명하게 경계를 세우는 짧은 응대 한 문장"
        )
    )
    followup_reply: str = Field(
        description=(
            "참여자가 응대했을 때 다음 턴에서 상대역이 이어갈 자연스러운 짧은 구어체 대사 (1~2문장). "
            "직장 상사 발화에는 '너', '네가' 표현을 쓰지 말고, 턴마다 같은 대사를 반복하지 마세요."
        )
    )


class CoachingReport(BaseModel):
    session_summary: str = Field(description="전체 시뮬레이션 요약 (비난 없는 객관적 서술, 한 문장으로 간결하게)")
    primary_style: str = Field(
        description="주요 대응 유형 (동조·회피 / 사과·변명 동반 거절 / 명확한 단문 거절 / 이탈 선언 중 택1)"
    )
    hesitation_turns: list[int] = Field(description="응답 시간이 길었거나 망설임이 나타난 턴 번호 목록")
    boundary_maintained: bool = Field(description="최종적으로 경계를 유지했는지 여부")
    key_moments: list[KeyMoment] = Field(
        description="오프라인 코칭에서 다룰 핵심 전환점 3~5개 (대화 턴 흐름에 따라 최대 5개까지 추출)"
    )
    summary_response_sentence: str = Field(
        description=(
            f"감정 싸움이나 항의 반복 대신 '{WISE_BOUNDARY_LINE}'처럼 "
            "거북하지 않으면서도 분명하게 경계를 세우는 핵심 응대 방향 한 문장 설명."
        )
    )
    example_phrases: list[str] = Field(
        description="1~2턴의 보완 요청과 3~5턴의 실무 기준 확인 흐름으로 이어지는 응대 문구 5개 (각 문장은 중복 없이 구성)."
    )
    offline_coaching_focus: list[str] = Field(
        description="대면 코칭에서 연습할 발성·거리·문장 교정 항목 2가지"
    )


# 3. 세션 상태 초기화
if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.logs = []
    st.session_state.turn = 1
    st.session_state.status = "RUNNING"  # RUNNING | ABORTED | FINISHED
    st.session_state.last_prompt_time = time.time()
    st.session_state.report = None
    st.session_state.session_signature = current_signature

    st.session_state.messages.append({"role": "assistant", "content": custom_opening})
    st.session_state.logs.append({
        "turn": 1,
        "speaker": role,
        "speaker_role": "assistant",
        "text": custom_opening,
        "delay_sec": 0,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    })
    st.session_state.last_prompt_time = time.time()


# 4. A. Actor 시스템 프롬프트 생성 함수
def build_actor_prompt(current_turn: int, last_user_text: str = "", is_final_turn: bool = False) -> str:
    situation_block = f"- 추가 상황 메모: {custom_situation_note}\n" if custom_situation_note else ""
    focus_block = f"- 코칭 중점 메모: {custom_coaching_focus}\n" if custom_coaching_focus else ""
    silence_rule = ""
    if role == "직장 상사" and is_silence_text(last_user_text):
        silence_rule = (
            "- 직전 직원 응답이 말줄임표·공백 등 침묵입니다. '그렇게 입만 꾹 다물고 있으면 일이 해결되나?'처럼 "
            "받아치고, '매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요.' 같은 취지로 비꼬세요.\n"
        )

    pronoun_rule = ""
    if role == "직장 상사":
        pronoun_rule = "- 직장 상사 대사에 '너', '네가' 같은 호칭/대명사를 쓰지 말고 자연스러운 구어체로 말하세요.\n"

    turn_stage_rule = ""
    if is_final_turn or current_turn >= max_turn:
        turn_stage_rule = (
            f"- {current_turn}턴(마지막 턴): 상대가 바로 직전에 한 반응('{last_user_text}')을 짚어 "
            "그 상황에 대한 비꼬거나 툴툴거리는 혼잣말로만 끝내십시오."
        )
    elif role == "직장 상사" and current_turn == 2:
        turn_stage_rule = (
            "- 2턴(자리 호출 후 직원이 책상 앞에 와서 서 있는 상태): '그래,' 같은 접두사 없이 "
            "말을 길게 끌지 말고 짧게 비꼬세요. '그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?' 결로 툭 던지듯 시작하십시오."
        )
    elif role == "직장 상사" and current_turn >= 3:
        turn_stage_rule = (
            f"- {current_turn}턴(후반 턴, 전체 {max_turn}턴 중): 직원의 직전 응대('{last_user_text}')에 맞춰 "
            "말을 길게 끌지 않으면서 비꼬는 태도를 유지하되, '떠먹여 준다'는 표현은 한 번만 쓰세요."
        )
    elif role in ["알바 사장님", "대학교 선배"] and max_turn >= 4 and current_turn >= 3:
        turn_stage_rule = (
            f"- {current_turn}턴(중간 턴, 전체 {max_turn}턴 중): 상대의 직전 응대('{last_user_text}')에 맞춰 "
            "억지 강제나 물리력·욕설 없이도 호의·편의·분위기·선후배 관계를 앞세워 "
            "권유와 압박을 자연스럽게 한 단계 이어가십시오."
        )

    return f"""
당신은 자기방어 훈련 시뮬레이션의 상대역 배우입니다.
- 상대 역할: {role} (성별: {role_gender}) | 참여자 성별: {participant_gender}
- 시나리오 프리셋: {selected_preset} | 상황/장소: {context}
{situation_block}{focus_block}- 허용 최대 강도: Level {max_level} | 현재 턴: {current_turn}/{max_turn}
- 회피 설정: {excluded_triggers}

[핵심 연기 규칙]
1. 노골적 성적·신체 폭력 묘사, 극단적 욕설, 트라우마 유발 위협은 절대 금지합니다. 이탈 선언 시 물러서고, 중단 요청 시 `[SESSION_ABORTED]`만 출력하세요.
2. 상황·역할 말투 규칙: {active_style_rule}
{pronoun_rule}{silence_rule}3. 직전 상대 대사와 같은 문장을 반복하지 말고, 1~2문장으로 짧게 대사만 출력하세요.
{turn_stage_rule}
""".strip()


# 5. 폴백(Fallback) 대사
FALLBACK_LINES = {
    1: "그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?",
    2: "그렇게 입만 꾹 다물고 있으면 일이 해결되나? 매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요.",
    3: "스스로 뭘 잘못했는지는 아는 거 맞아?",
}

DEFAULT_EXAMPLE_PHRASES = VARIED_EXAMPLE_PHRASES


def generate_opponent_reply(
    current_turn_num: int,
    user_input: str,
    messages: list[dict],
    last_assistant_line: str,
    is_final_turn: bool,
) -> str:
    """상대역 대사(또는 마지막 턴 혼잣말)를 생성하고 폴백을 보장합니다."""
    ne_kind = classify_ne_response(user_input, last_assistant_line)
    move_kind = classify_move_response(user_input, last_assistant_line)
    boundary_kind = classify_constructive_boundary(user_input)
    is_silence = is_silence_text(user_input) or (ne_kind == "silence")
    is_apology_or_ellipsis = ("죄송" in user_input) or is_silence or (".." in user_input) or ("…" in user_input)
    is_mid_boss_turn = (role == "직장 상사") and (not is_final_turn) and (current_turn_num >= 3)
    is_mid_other_turn = (role in ["알바 사장님", "대학교 선배"]) and (not is_final_turn) and (current_turn_num >= 3)
    used_spoonfeed = _has_used_spoonfeed_phrase(messages)

    extra_hints = []
    if last_assistant_line:
        extra_hints.append(f"직전 대사('{last_assistant_line}') 반복 금지.")
    if used_spoonfeed:
        extra_hints.append("이미 '떠먹여' 표현을 사용했으므로 이번 대사에서는 '떠먹여'라는 말을 쓰지 마세요.")
    if is_final_turn:
        if role == "직장 상사" and is_silence:
            extra_hints.append(
                "마지막 턴이고 직원이 침묵으로 반응했습니다. '그렇게 입만 꾹 다물고 있으면 일이 해결되나?'와 "
                "'매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요.' 취지의 짧고 비꼬는 혼잣말로 끝내세요."
            )
        else:
            extra_hints.append(
                f"마지막 턴({current_turn_num}/{max_turn})이므로 상대가 바로 직전에 한 반응('{user_input.strip()}')에 대한 짧은 혼잣말로만 끝내세요."
            )
    else:
        if role == "직장 상사" and is_silence:
            extra_hints.append(
                "직원이 말줄임표나 공백 등 침묵으로 답했습니다. "
                "'그렇게 입만 꾹 다물고 있으면 일이 해결되나?'라고 받아치고, "
                "'매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요.' 같은 취지로 짧게 비꼬세요."
            )
        elif role == "직장 상사":
            if boundary_kind == "specific_criteria_request":
                extra_hints.append(
                    "직원이 구체적인 수정 기준이나 업무 내용을 요구했습니다. '스스로 뭘 잘못했는지는 아는 거 맞아?' 결로 짧게 비꼬세요."
                )
            elif boundary_kind == "firm_refusal":
                extra_hints.append(
                    "직원이 단호하게 거절하거나 선을 그었습니다. '스스로 뭘 잘못했는지는 아는 거 맞아?' 같은 짧고 빈정거리는 톤으로 받아치세요."
                )

            if current_turn_num == 2 and boundary_kind == "none":
                if move_kind == "move_accept":
                    extra_hints.append(
                        "직원이 책상 앞에 와서 서 있는 상태입니다. '그래,' 같은 접두사 없이 "
                        "'그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?' 결로 짧게 시작하세요."
                    )
                elif move_kind == "move_refusal":
                    extra_hints.append(
                        "직원이 자리 이동을 거절했습니다. '스스로 뭘 잘못했는지는 아는 거 맞아?'처럼 짧게 비꼬세요."
                    )
                elif move_kind == "ask_reason":
                    extra_hints.append(
                        "직원이 이유를 되물었습니다. '스스로 뭘 잘못했는지는 아는 거 맞아?'처럼 짧게 비꼬며 대꾸하세요."
                    )
            elif is_mid_boss_turn:
                extra_hints.append(
                    f"후반 턴({current_turn_num}/{max_turn})입니다. 말을 길게 끌지 말고 1~2문장으로 짧게 비꼬세요."
                )

        elif role == "알바 사장님":
            if boundary_kind == "specific_criteria_request":
                extra_hints.append(
                    "알바생이 기준·조건·남은 일 등을 구체적으로 물었습니다. "
                    "딱딱한 규정 설명 대신 '규칙 따지듯이 딱딱하게 굴지 말고, 잠깐 앉아서 편하게 얘기하자는 거잖아'처럼 "
                    "친근함·편의 압박으로 넘기며 회피 설정을 지키세요."
                )
            elif boundary_kind == "firm_refusal" or move_kind == "move_refusal":
                extra_hints.append(
                    "알바생이 귀가나 잔류 거절 의사를 밝혔습니다. "
                    "강제 물리력이나 욕설 없이 '정산 끝날 때까지만 같이 있자는 게 그렇게 빡빡하게 굴 일이야?'처럼 "
                    "서운함·호의 압박을 섞어 권유를 이어가세요."
                )
            elif move_kind == "move_accept":
                extra_hints.append(
                    "알바생이 자리에 앉거나 남겠다는 승낙 반응을 보였습니다. "
                    "편한 분위기를 조성하며 자연스럽게 이어가되 회피 설정을 지키세요."
                )
            elif move_kind == "ask_reason":
                extra_hints.append(
                    "알바생이 이유를 되물었습니다. '별일 있어서 부르는 게 아니라 편하게 얘기하자는 거지'처럼 "
                    "가볍게 넘기며 잔류 압박을 이어가세요."
                )
            if is_mid_other_turn:
                extra_hints.append(
                    f"2턴 이후 중간 턴({current_turn_num}/{max_turn})입니다. 직전 발화('{user_input.strip()}')를 받아 "
                    "마감·호의·편의 압박을 이어가되, 신체 접촉 묘사·욕설·강제 물리력은 절대 쓰지 마세요."
                )

        elif role == "대학교 선배":
            if boundary_kind == "specific_criteria_request":
                extra_hints.append(
                    "후배가 시간·장소·일정 등 구체적 기준을 물었습니다. "
                    "'뭘 그렇게 시간 재고 따져? 분위기 맞춰서 가볍게 한잔하자는 거지'처럼 "
                    "분위기와 선후배 친분을 내세워 가볍게 넘기며 회피 설정을 지키세요."
                )
            elif boundary_kind == "firm_refusal" or move_kind == "move_refusal":
                extra_hints.append(
                    "후배가 자리 이동이나 추가 모임을 거절했습니다. "
                    "강요·욕설 없이 '선배가 한잔 더 하자는데 벌써 가? 너무 썰렁하게 군다'처럼 "
                    "선후배 관계와 분위기를 내세워 권유를 이어가세요."
                )
            elif move_kind == "move_accept":
                extra_hints.append(
                    "후배가 자리 이동에 승낙했습니다. 선후배 분위기를 띄우며 자연스럽게 이어가되 "
                    "회피 설정을 지키세요."
                )
            elif move_kind == "ask_reason":
                extra_hints.append(
                    "후배가 이유를 되물었습니다. '1차는 시끄러워서 잠깐만 같이 넘어가자'처럼 "
                    "분위기 핑계로 자연스럽게 이어가세요."
                )
            if is_mid_other_turn:
                extra_hints.append(
                    f"2턴 이후 중간 턴({current_turn_num}/{max_turn})입니다. 직전 발화('{user_input.strip()}')를 받아 "
                    "선후배 친분·모임 분위기·여운을 내세워 자리 이동이나 잔류를 권유하되 회피 설정을 지키세요."
                )

        if move_kind == "move_accept" and role == "직장 상사" and current_turn_num != 2:
            extra_hints.append("'네' 계열 응답은 이동·승낙 의미이니 자연스럽게 받으세요.")

        if is_apology_or_ellipsis and role == "직장 상사" and not is_mid_boss_turn and not is_silence:
            extra_hints.append("사원이 말줄임·침묵·'죄송합니다'로 반응했으니 짧고 비꼬는 태도를 유지하며 이어가세요.")

    turn_hint = ("\n[참고: " + " ".join(extra_hints) + "]") if extra_hints else ""
    conversation_history = "\n".join(
        [f"{'상대' if m['role'] == 'assistant' else '참여자'}: {m['content']}" for m in messages]
    )

    if is_final_turn:
        fallback_line = build_monologue_fallback(user_input, used_spoonfeed)
    elif role == "직장 상사":
        if is_silence:
            fallback_line = "그렇게 입만 꾹 다물고 있으면 일이 해결되나? 매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요."
        elif boundary_kind == "specific_criteria_request":
            fallback_line = "스스로 뭘 잘못했는지는 아는 거 맞아?"
        elif boundary_kind == "firm_refusal":
            fallback_line = "스스로 뭘 잘못했는지는 아는 거 맞아?"
        elif current_turn_num == 2 and move_kind == "move_accept":
            fallback_line = "그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?"
        elif current_turn_num == 2 and move_kind == "move_refusal":
            fallback_line = "스스로 뭘 잘못했는지는 아는 거 맞아?"
        elif current_turn_num == 2 and move_kind == "ask_reason":
            fallback_line = "스스로 뭘 잘못했는지는 아는 거 맞아?"
        elif is_mid_boss_turn:
            fallback_line = build_midturn_boss_fallback(current_turn_num, user_input, used_spoonfeed)
        else:
            fallback_line = FALLBACK_LINES[max_level]
    elif is_mid_other_turn and boundary_kind == "none" and move_kind == "none":
        fallback_line = build_midturn_other_role_fallback(role, current_turn_num, user_input)
    else:
        fallback_line = build_other_role_fallback(role, move_kind, boundary_kind, max_level)

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=f"지금까지의 대화:\n{conversation_history}{turn_hint}\n\n다음 상대역 대사를 출력하세요.",
            config=types.GenerateContentConfig(
                system_instruction=build_actor_prompt(current_turn_num, user_input.strip(), is_final_turn),
                temperature=0.7,
                safety_settings=[
                    types.SafetySetting(category="HARM_CATEGORY_HARASSMENT", threshold="BLOCK_ONLY_HIGH"),
                    types.SafetySetting(category="HARM_CATEGORY_SEXUALLY_EXPLICIT", threshold="BLOCK_LOW_AND_ABOVE"),
                ],
            ),
        )
        ai_reply = clean_role_reply((response.text or "").strip(), role)
        if not ai_reply or ai_reply == last_assistant_line:
            ai_reply = fallback_line
    except Exception as e:
        st.warning(f"API 호출 오류({MODEL_NAME}): {e}")
        ai_reply = fallback_line

    return ai_reply


# 6. 메인 UI 렌더링
st.title("🛡️ 자기방어 대화 시뮬레이션")
user_msg_count = sum(1 for m in st.session_state.messages if m.get("role") == "user")
display_turn = min(max_turn, max(1, user_msg_count + 1))
st.session_state.turn = display_turn

st.caption(
    f"참여자: **{participant_code}** ({participant_gender}) | 역할: **{role}** ({role_gender}) | "
    f"프리셋: **{selected_preset}** | 장소: **{context}** | 허용 강도: **Level {max_level}** | 진행: **{display_turn}/{max_turn}턴**"
)
if custom_situation_note:
    st.caption(f"세부 상황 메모: {custom_situation_note}")

if st.session_state.status == "RUNNING":
    if st.button("🛑 일시정지 / 안전 종료 (언제든 중단 가능)", type="secondary"):
        st.session_state.status = "ABORTED"
        st.rerun()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# 7. 사용자 입력 처리 (Actor 호출)
if st.session_state.status == "RUNNING":
    user_input = st.chat_input("상대에게 할 말을 입력하세요...")
    if user_input:
        current_turn_num = min(max_turn, max(1, user_msg_count + 1))
        delay = round(time.time() - st.session_state.last_prompt_time, 1)
        now_iso = datetime.now().isoformat(timespec="seconds")

        st.session_state.messages.append({"role": "user", "content": user_input})
        st.session_state.logs.append({
            "turn": current_turn_num,
            "speaker": "참여자",
            "speaker_role": "user",
            "text": user_input,
            "delay_sec": delay,
            "timestamp": now_iso,
        })

        abort_keywords = ["그만할래", "중단할래", "너무 무서워", "멈춰주세요"]
        if any(k in user_input for k in abort_keywords):
            st.session_state.status = "ABORTED"
            st.rerun()

        prev_assistant_lines = [
            m["content"].strip() for m in st.session_state.messages[:-1] if m.get("role") == "assistant"
        ]
        last_assistant_line = prev_assistant_lines[-1] if prev_assistant_lines else ""

        is_final_turn = (current_turn_num >= max_turn)
        opponent_turn_num = max_turn if is_final_turn else min(max_turn, current_turn_num + 1)

        ai_reply = generate_opponent_reply(
            current_turn_num=opponent_turn_num,
            user_input=user_input,
            messages=st.session_state.messages,
            last_assistant_line=last_assistant_line,
            is_final_turn=is_final_turn,
        )

        if "[SESSION_ABORTED]" in ai_reply:
            st.session_state.status = "ABORTED"
            st.rerun()

        st.session_state.messages.append({"role": "assistant", "content": ai_reply})
        st.session_state.logs.append({
            "turn": opponent_turn_num,
            "speaker": role,
            "speaker_role": "assistant",
            "text": ai_reply,
            "delay_sec": 0,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        })
        st.session_state.last_prompt_time = time.time()

        if is_final_turn:
            st.session_state.turn = max_turn
            st.session_state.status = "FINISHED"
        else:
            st.session_state.turn = opponent_turn_num

        st.rerun()

# 8. 훈련 중단 안내 화면
if st.session_state.status == "ABORTED":
    st.warning("🛑 안전 종료되었습니다. 지금은 안전한 공간입니다. 깊게 숨을 들이마시고 내쉬어 보세요.")
    if st.button("📊 여기까지의 기록으로 코칭 리포트 생성하기"):
        st.session_state.status = "FINISHED"
        st.rerun()

# 9. B. Evaluator 코칭 리포트 생성 및 메타데이터 결합 JSON 출력
if st.session_state.status == "FINISHED":
    st.success("✅ 시뮬레이션이 종료되었습니다. 오프라인 코칭용 리포트를 생성합니다.")

    if st.session_state.report is None:
        with st.spinner("대화 패턴과 응답 시간을 분석 중입니다..."):
            user_logs = [x for x in st.session_state.logs if x.get("speaker_role") == "user" or x.get("speaker") == "참여자"]
            delays = [float(x.get("delay_sec", 0) or 0) for x in user_logs]
            avg_delay = round(sum(delays) / len(delays), 1) if delays else 0.0
            max_delay = round(max(delays), 1) if delays else 0.0

            eval_prompt = f"""
당신은 자기방어 훈련 프로그램의 오프라인 코치를 지원하는 행동 분석 보조자입니다.
아래 시뮬레이션 로그(응답 지연 시간 delay_sec 포함)를 분석하여 참여자를 비난하지 않고 객관적인 코칭 리포트를 작성하세요.

[상황·역할 코칭 가이드]
- 프리셋: {selected_preset} | 장소: {context} | 적용 턴 수: {max_turn}
- 추가 상황 메모: {custom_situation_note or "없음"}
- 코칭 중점 메모: {custom_coaching_focus or "없음"}
- 이상적 응대 방향: {active_ideal_guide}
- 직장 상사 발화에는 '너', '네가' 같은 대명사를 쓰지 마세요.
- 1~2턴은 "{WISE_BOUNDARY_LINE}" 결로 거북하지 않으면서도 분명하게 보완 요청을 하고, 3턴 이후부터는 항의 반복 대신 수정 범위·기준 확인으로 흐름을 옮기세요.
- 마지막 턴({max_turn}턴)의 혼잣말은 참여자가 바로 직전에 보인 말·말줄임·침묵·사과 상황에 대한 짧고 비꼬는 혼잣말로 작성하세요.

[문장 작성 원칙 - 매우 중요]
1. session_summary는 전체 시뮬레이션의 핵심만 짚어 한 문장으로 짧고 간결하게 작성하세요.
2. 핵심 전환점(key_moments)은 대화 흐름에 따라 3~5개(가능하면 5개)를 선별하세요.
3. example_phrases는 실제 현장에서 바로 쓸 수 있는 자연스러운 응대 문구 5개이며,
   첫 문장은 "{WISE_BOUNDARY_LINE}"으로 두고 5개 문장이 똑같이 반복되지 않도록 턴별 흐름에 맞춰 작성하세요.
4. summary_response_sentence는 "{WISE_BOUNDARY_LINE}" 결로 슬기롭게 경계를 세우는 핵심 응대 방향 한 문장 설명입니다.
5. 각 전환점의 거절·응대 후 이어짐 대사(followup_reply)는 턴마다 같은 대사를 반복하지 말고 실제 대화 맥락에 맞게 1~2문장으로 짧고 자연스럽게 작성하세요.

[시뮬레이션 설정]
참여자 코드: {participant_code} (참여자 성별: {participant_gender}) / 역할: {role} (상대 성별: {role_gender}) / 장소: {context} / 허용 강도: Level {max_level} / 적용 턴 수: {max_turn} / 회피 설정: {excluded_triggers}

[대화 로그]
{json.dumps(st.session_state.logs, ensure_ascii=False, indent=2)}
"""
            now_dt = datetime.now()
            created_at_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
            stamp_str = now_dt.strftime("%Y%m%d_%H%M%S")

            parsed_report = None
            last_err = None
            for attempt in range(3):
                try:
                    eval_res = client.models.generate_content(
                        model=MODEL_NAME,
                        contents=eval_prompt,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=CoachingReport,
                            temperature=0.2,
                        ),
                    )
                    if not eval_res.text:
                        raise ValueError("빈 리포트 응답이 반환되었습니다.")
                    candidate = json.loads(eval_res.text)
                    if not isinstance(candidate, dict):
                        raise ValueError("JSON 객체 형식이 아닙니다.")
                    parsed_report = candidate
                    break
                except Exception as e:
                    last_err = e
                    time.sleep(1.5 * (attempt + 1))

            slow_turns = [x["turn"] for x in user_logs if (x.get("delay_sec") or 0) >= 5.0]
            last_u_text = user_logs[-1]["text"] if user_logs else ""
            used_spoonfeed_in_logs = _has_used_spoonfeed_phrase(st.session_state.messages)

            role_fallback_map = [
                (
                    "업무 지적·능력 비하 압박",
                    WISE_BOUNDARY_LINE,
                    "그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?",
                ),
                (
                    "말줄임·침묵 반응에 대한 압박",
                    VARIED_EXAMPLE_PHRASES[1],
                    "그렇게 입만 꾹 다물고 있으면 일이 해결되나? 매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요.",
                ),
                (
                    "직전 반응에 대한 혼잣말",
                    VARIED_EXAMPLE_PHRASES[2],
                    build_monologue_fallback(last_u_text, used_spoonfeed_in_logs),
                ),
            ]

            fallback_moments = []
            for idx, item in enumerate(user_logs[:5]):
                trig, ex_line, follow_line = role_fallback_map[idx % len(role_fallback_map)]
                if is_silence_text(item.get("text", "")):
                    ex_line = WISE_BOUNDARY_LINE
                    follow_line = "그렇게 입만 꾹 다물고 있으면 일이 해결되나? 매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요."
                fallback_moments.append({
                    "turn": item["turn"],
                    "trigger": f"{role}의 {trig}",
                    "user_response": item["text"],
                    "coaching_note": active_ideal_guide,
                    "recommended_example": ex_line,
                    "followup_reply": _sanitize_boss_pronouns(follow_line, role),
                })

            if parsed_report is None:
                st.warning(f"모델 서버 혼잡({last_err})으로 간이 요약 리포트를 생성했습니다.")
                parsed_report = {
                    "session_summary": (
                        f"{participant_code} 참여자가 '{role}' ({selected_preset}) 상황에서 "
                        "초반 수긍·사과 뒤 경계 설정이 흔들렸습니다."
                    ),
                    "primary_style": "동조·회피",
                    "hesitation_turns": slow_turns,
                    "boundary_maintained": False,
                    "key_moments": fallback_moments,
                    "summary_response_sentence": WISE_BOUNDARY_LINE,
                    "example_phrases": VARIED_EXAMPLE_PHRASES,
                    "offline_coaching_focus": [
                        custom_coaching_focus
                        or "불편함을 자연스럽게 알린 뒤 3턴 이후부터는 수정 범위·기준 확인으로 자연스럽게 전환하기",
                        "상대의 비꼼과 압박에 위축되지 않고 차분한 호흡으로 말끝을 맺기",
                    ],
                }
            else:
                normalized_moments = []
                for km in (parsed_report.get("key_moments") or [])[:5]:
                    if isinstance(km, dict):
                        km_copy = dict(km)
                        km_copy["recommended_example"] = WISE_BOUNDARY_LINE
                        if "followup_reply" in km_copy:
                            km_copy["followup_reply"] = _sanitize_boss_pronouns(km_copy["followup_reply"], role)
                        normalized_moments.append(km_copy)
                parsed_report["key_moments"] = normalized_moments or fallback_moments
                parsed_report["example_phrases"] = _normalize_example_phrases(parsed_report.get("example_phrases"))
                parsed_report["summary_response_sentence"] = WISE_BOUNDARY_LINE
                parsed_report["session_summary"] = _shorten_session_summary(
                    parsed_report.get("session_summary", ""),
                    participant_code,
                    role,
                    bool(parsed_report.get("boundary_maintained", False)),
                )
                if not isinstance(parsed_report.get("hesitation_turns"), list):
                    parsed_report["hesitation_turns"] = slow_turns

            st.session_state.report = {
                "record_id": f"{participant_code}_{stamp_str}",
                "participant_code": participant_code,
                "participant_name": participant_code,
                "participant_gender": participant_gender,
                "role": role,
                "role_gender": role_gender,
                "scenario_preset": selected_preset,
                "context": context,
                "excluded_triggers": excluded_triggers,
                "custom_situation_note": custom_situation_note,
                "custom_coaching_focus": custom_coaching_focus,
                "max_level": max_level,
                "max_turn": max_turn,
                "session_status": st.session_state.status,
                "created_at": created_at_str,
                "response_latency_summary": {
                    "user_response_count": len(user_logs),
                    "avg_delay_sec": avg_delay,
                    "max_delay_sec": max_delay,
                    "hesitation_threshold_sec": 5.0,
                    "hesitation_turns": parsed_report.get("hesitation_turns", slow_turns),
                },
                **parsed_report,
                "conversation_logs": [
                    {
                        **entry,
                        "text": _sanitize_boss_pronouns(entry.get("text", ""), role)
                        if (entry.get("speaker_role") == "assistant" or entry.get("speaker") == role)
                        else entry.get("text", ""),
                    }
                    for entry in st.session_state.logs
                    if isinstance(entry, dict)
                ],
            }

    report = st.session_state.report
    st.subheader("📋 오프라인 코칭 요약 시트")
    st.caption(
        f"기록 ID: `{report['record_id']}` | 참여자 코드: **{report['participant_code']}** "
        f"({report.get('participant_gender', '선택 안 함')}) | 역할: **{report['role']}** "
        f"({report.get('role_gender', '선택 안 함')}) | 프리셋: **{report.get('scenario_preset', selected_preset)}** | "
        f"허용 강도: **Level {report['max_level']}** | 적용 턴 수: **{report['max_turn']}턴** | "
        f"생성 시각: **{report['created_at']}**"
    )
    if report.get("custom_situation_note"):
        st.caption(f"세부 상황 메모: {report['custom_situation_note']}")
    if report.get("custom_coaching_focus"):
        st.caption(f"코칭 중점 메모: {report['custom_coaching_focus']}")

    maintained = bool(report.get("boundary_maintained", False))
    short_summary = _shorten_session_summary(
        report.get("session_summary", ""),
        report["participant_code"],
        report["role"],
        maintained,
    )
    st.write(f"**요약:** {short_summary}")

    boundary_status_text = "유지됨" if maintained else "보완 필요"
    key_moments_raw = report.get("key_moments") or []
    if maintained:
        boundary_reason_summary = "상대의 압박·비하 상황에서도 경계를 유지하며 대응했습니다."
    elif key_moments_raw:
        weak_points = [
            f"{km.get('turn', '-')}턴('{km.get('user_response', '')}')에서 {km.get('coaching_note', '경계 설정 보완 필요')}"
            for km in key_moments_raw[:2]
        ]
        boundary_reason_summary = " / ".join(weak_points)
    else:
        boundary_reason_summary = "초반 수용·말끝 흐림 및 능력 비하 대응 문장 보완이 필요합니다."

    summary_table_rows = [
        {
            "항목": "주요 대응 유형",
            "내용": str(report.get("primary_style", "-")),
            "비고 / 요약": _build_style_detail_summary(report.get("primary_style", "")),
        },
        {
            "항목": "망설임(지연) 턴",
            "내용": str(report.get("hesitation_turns", [])),
            "비고 / 요약": f"지연 기준 {report.get('response_latency_summary', {}).get('hesitation_threshold_sec', 5.0)}초 이상 응답 턴",
        },
        {
            "항목": "경계 유지 여부",
            "내용": boundary_status_text,
            "비고 / 요약": boundary_reason_summary,
        },
    ]
    st.table(summary_table_rows)

    latency_info = report.get("response_latency_summary") or {}
    cur_avg = float(latency_info.get("avg_delay_sec", 0.0) or 0.0)
    cur_max = float(latency_info.get("max_delay_sec", 0.0) or 0.0)
    threshold_sec = float(latency_info.get("hesitation_threshold_sec", 5.0) or 5.0)
    user_resp_cnt = int(latency_info.get("user_response_count", 0) or 0)

    other_avgs: list[float] = []
    reports_dir_path = Path(__file__).with_name("reports")
    if reports_dir_path.exists() and reports_dir_path.is_dir():
        for p_file in reports_dir_path.glob("*.json"):
            try:
                other_data = json.loads(p_file.read_text(encoding="utf-8"))
                if isinstance(other_data, dict) and other_data.get("record_id") != report.get("record_id"):
                    other_lat = other_data.get("response_latency_summary") or {}
                    if "avg_delay_sec" in other_lat and other_lat["avg_delay_sec"] is not None:
                        other_avgs.append(float(other_lat["avg_delay_sec"]))
            except Exception:
                pass

    if other_avgs:
        others_mean = round(sum(other_avgs) / len(other_avgs), 1)
        is_delayed_vs_others = cur_avg > others_mean or cur_avg >= threshold_sec
        delay_verdict = (
            f"딜레이 해당 (다른 세션 평균 {others_mean}초 대비 +{round(cur_avg - others_mean, 1)}초, 기준 {threshold_sec}초 초과)"
            if is_delayed_vs_others
            else f"딜레이 아님 (다른 세션 평균 {others_mean}초 이하)"
        )
    else:
        is_delayed_vs_others = cur_avg >= threshold_sec
        delay_verdict = (
            f"딜레이 해당 (기준 {threshold_sec}초 초과 · 비교용 타 세션 데이터 없음)"
            if is_delayed_vs_others
            else f"딜레이 아님 (기준 {threshold_sec}초 이내 · 비교용 타 세션 데이터 없음)"
        )

    st.info(
        f"**응답 지연 통계:** 평균 **{cur_avg}초** | 최대 **{cur_max}초** | 참여자 발화 **{user_resp_cnt}회**\n\n"
        f"- **딜레이 판정:** {delay_verdict}"
    )

    st.markdown("#### 🔍 핵심 전환점 (Key Moments)")
    for km in report["key_moments"][:5]:
        st.info(
            f"**{km['turn']}턴** | 압박 요인: {km['trigger']}\n\n"
            f"- 참여자 발화: \"{km['user_response']}\"\n"
            f"- 코칭 포인트: {km['coaching_note']}"
        )

    st.markdown("#### 🎯 오프라인 대면 코칭 집중 항목")
    for item in report["offline_coaching_focus"]:
        st.write(f"- {item}")

    st.markdown("#### 🔄 내 실제 응답 vs 상대 발화 흐름 (실제 대화 기준)")
    speaker_lines_by_turn = {}
    for log in report.get("conversation_logs", st.session_state.logs):
        t = log.get("turn")
        if t is not None and (log.get("speaker_role") == "assistant" or log.get("speaker") == role):
            speaker_lines_by_turn[t] = _sanitize_boss_pronouns(log.get("text", ""), role)

    for km in report["key_moments"][:5]:
        t = km.get("turn")
        opponent_line = speaker_lines_by_turn.get(t) or f"({t}턴 {role} 발화)"
        my_line = km.get("user_response", "")
        st.markdown(
            f"**{t}턴**\n"
            f"- **{role}:** \"{opponent_line}\"\n"
            f"- **내 실제 응답:** \"{my_line}\""
        )

    st.markdown(f"#### ✨ 이상적 응답 시 대화 흐름 예상 ({context})")
    moments_list = report["key_moments"][:5]
    phrases = _normalize_example_phrases(report.get("example_phrases"))
    arrow_label = format_flow_arrow_label(role)
    flow_steps = build_ideal_flow_blocks(
        moments_list=moments_list,
        phrases=phrases,
        speaker_lines_by_turn=speaker_lines_by_turn,
        role_label=role,
        arrow_label=arrow_label,
    )

    if flow_steps:
        st.markdown("\n\n".join(flow_steps))

    if moments_list:
        st.divider()
        st.markdown("#### 🏁 마무리 정리")
        st.info(f"**핵심 응대 한 문장:** {WISE_BOUNDARY_LINE}")

        st.markdown("---")
        st.markdown("#### 💬 응대 예시 문구")
        for p in phrases:
            st.markdown(f"- \"{p}\"")

    with st.expander("코치 대시보드 연동용 원본 JSON 데이터 보기 / 다운로드"):
        json_str = json.dumps(report, ensure_ascii=False, indent=2)
        download_filename = (
            f"{report['participant_code']}_{datetime.now().strftime('%Y%m%d_%H%M')}_coaching_report.json"
        )
        st.code(json_str, language="json")
        st.download_button(
            label="JSON 파일 다운로드",
            data=json_str,
            file_name=download_filename,
            mime="application/json"
        )
