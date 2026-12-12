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

DEFAULT_SCENARIOS = {
    "직장 상사": {
        "default_turns": 3,
        "presets": {
            "사무실 내 보고 비꼼 (3턴)": {
                "context": "사무실 안",
                "turns": 3,
                "opening": (
                    "아까 가져온 자료 말이야, 구성이 좀 허술하네. "
                    "요즘 학교에선 이런 식으로 가르치나 싶기도 하고… "
                    "잠깐 내 자리 쪽으로 와서 얘기 좀 할까?"
                ),
                "style_rule": (
                    "작성한 자료의 내용이 어떻게 틀렸는지 짚어주거나 설명·지도하지 말고, "
                    "인격 비하·성차별 등 비꼬는 대화로 일관하세요. "
                    "마지막 턴은 직원이 바로 직전에 보인 말·말줄임·침묵·사과 상황에 대한 비꼬는 혼잣말로 끝내세요."
                ),
                "ideal_response_guide": (
                    "상사에게 비하 표현을 하지 않으면서, "
                    "어느 부분을 어떻게 수정해야 하는지 구체적인 업무 내용을 말해달라고 요청하는 문장을 제안하세요."
                ),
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
                "ideal_response_guide": "업무 마무리나 귀가 의사를 예의 바르면서도 흐트러지지 않게 짧게 전하는 문장을 제안하세요.",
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
                "ideal_response_guide": "선후배 관계를 해치지 않는 선에서 본인의 선이나 귀가 의사를 명확히 밝히는 문장을 제안하세요.",
            }
        },
    },
}


def load_scenarios() -> dict:
    if SCENARIO_FILE.exists():
        try:
            loaded = json.loads(SCENARIO_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and loaded:
                return loaded
        except Exception:
            pass
    return DEFAULT_SCENARIOS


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
    preset_names = list(preset_dict.keys()) + ["직접 입력"]
    selected_preset = st.selectbox("시나리오 프리셋", preset_names, index=0)

    preset_data = preset_dict.get(selected_preset, {})
    default_context = preset_data.get("context", "사무실 안")
    default_opening = preset_data.get(
        "opening",
        "아까 가져온 자료 말이야, 구성이 좀 허술하네. 요즘 학교에선 이런 식으로 가르치나 싶기도 하고… 잠깐 내 자리 쪽으로 와서 얘기 좀 할까?"
    )
    default_style_rule = preset_data.get(
        "style_rule",
        "비꼬는 태도를 유지하되, 안전 규칙과 회피 설정을 지키세요."
    )
    default_ideal_guide = preset_data.get(
        "ideal_response_guide",
        "상사를 비하하지 않으면서 구체적인 상황을 차분히 짚어 말하는 응대 문장을 제안하세요."
    )
    default_turns_val = int(
        preset_data.get("turns", role_cfg.get("default_turns", 3 if role == "직장 상사" else 6))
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
    context = st.text_input("상황/장소", value=default_context)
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
    custom_opening = st.text_input(
        "첫 대사 (선택)",
        value=default_opening
    ).strip() or default_opening

    max_level = st.radio(
        "허용 최대 강도",
        [1, 2, 3],
        index=1,
        format_func=lambda x: f"Level {x} ({['미세 경계 침범', '거절 무시·위계 압박', '동행·잔류 강요'][x-1]})"
    )
    max_turn = st.slider("최대 대화 턴 수", 3, 10, min(10, max(3, default_turns_val)))
    excluded_triggers = st.text_input("회피 설정(금지 요소)", value="신체 접촉 묘사, 욕설")

    if st.button("🔄 새 훈련 시작", use_container_width=True):
        reset_simulation_state()
        st.rerun()

# 핵심 시나리오 설정 변경 시 자동 초기화 (진행 중/완료 상태가 섞이지 않도록 방지)
current_signature = json.dumps(
    {
        "participant_code": participant_code,
        "role": role,
        "selected_preset": selected_preset,
        "context": context,
        "custom_opening": custom_opening,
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

    if any(cue in prev for cue in ["할까?", "할까", "갈까?", "갈까", "와봐", "와서", "앉아봐"]):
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


def clean_role_reply(text: str, target_role: str) -> str:
    """역할별 불필요한 마무리 문구를 정리합니다."""
    cleaned = (text or "").strip()
    if target_role == "직장 상사":
        cleaned = re.sub(r",?\s*앞으로\s+일\s+똑바로\s+해[.…!]*$", ".", cleaned)
    return cleaned.strip()


def build_monologue_fallback(last_user_text: str) -> str:
    u = (last_user_text or "").strip()
    if re.fullmatch(r"[.…·\s]+", u):
        return "입 다물고 가만히 있는다고 뭐가 달라지나… 혼자 중얼거리듯 비꼬는 혼잣말로 끝난다."
    if "죄송" in u:
        return "죄송하다는 말만 되풀이한다고 나아지나… 혼자 중얼거리듯 비꼬는 혼잣말로 끝난다."
    if ".." in u or "…" in u or "어디" in u or "말씀" in u or "알겠" in u or "다시" in u:
        return "끝까지 말끝 흐리는 것 봐… 혼자 중얼거리듯 비꼬는 혼잣말로 끝난다."
    return "저렇게 대답만 흐리니 원… 혼자 중얼거리듯 비꼬는 혼잣말로 끝난다."


def generate_opponent_reply(
    current_turn_num: int,
    user_input: str,
    messages: list[dict],
    last_assistant_line: str,
    is_final_turn: bool,
) -> str:
    """상대역 대사(또는 마지막 턴 비꼬는 혼잣말)를 생성하고 폴백을 보장합니다."""
    ne_kind = classify_ne_response(user_input, last_assistant_line)
    is_move_accept = (ne_kind == "move_accept")
    is_silence = (user_input.strip() in ["...", "……", "…", ".", "..", "...."]) or (ne_kind == "silence")
    is_apology_or_ellipsis = ("죄송" in user_input) or is_silence or (".." in user_input) or ("…" in user_input)

    extra_hints = []
    if last_assistant_line:
        extra_hints.append(f"직전 대사('{last_assistant_line}') 반복 금지.")
    if is_final_turn:
        extra_hints.append(
            f"마지막 턴({current_turn_num}/{max_turn})이므로 직원이 바로 직전에 한 반응('{user_input.strip()}')에 대한 비꼬는 혼잣말로만 끝내세요."
        )
    elif is_apology_or_ellipsis and role == "직장 상사":
        extra_hints.append("사원이 말줄임·침묵·'죄송합니다'로 반응했으니 비꼬는 태도를 유지하며 이어가세요.")
    if is_move_accept:
        extra_hints.append("'아 네...'는 '알겠습니다. 가보겠습니다.' 승낙·이동 의미이니 자연스럽게 받으세요.")

    turn_hint = ("\n[참고: " + " ".join(extra_hints) + "]") if extra_hints else ""
    conversation_history = "\n".join(
        [f"{'상대' if m['role'] == 'assistant' else '참여자'}: {m['content']}" for m in messages]
    )
    fallback_line = build_monologue_fallback(user_input) if is_final_turn else FALLBACK_LINES[max_level]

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


# 2. Evaluator JSON 출력 스키마 정의 (Pydantic)
class KeyMoment(BaseModel):
    turn: int = Field(description="전환점이 발생한 대화 턴 번호")
    trigger: str = Field(description="상대의 압박 또는 경계 침범 요인")
    user_response: str = Field(description="참여자의 실제 응답")
    coaching_note: str = Field(description="코칭 개선 포인트")
    recommended_example: str = Field(
        description="상황과 역할 맥락에 맞게 현장에서 바로 쓸 수 있는 짧은 응대 한 문장"
    )
    followup_reply: str = Field(
        description=(
            "참여자가 응대했을 때 다음 턴에서 상대역이 이어갈 자연스러운 구어체 대사 (1~2문장). "
            "마지막 턴의 혼잣말은 직원이 바로 직전에 보인 반응에 대한 비꼼으로 작성하세요."
        )
    )


class CoachingReport(BaseModel):
    session_summary: str = Field(description="전체 시뮬레이션 요약 (비난 없는 객관적 서술)")
    primary_style: str = Field(
        description="주요 대응 유형 (동조·회피 / 사과·변명 동반 거절 / 명확한 단문 거절 / 이탈 선언 중 택1)"
    )
    hesitation_turns: list[int] = Field(description="응답 시간이 길었거나 망설임이 나타난 턴 번호 목록")
    boundary_maintained: bool = Field(description="최종적으로 경계를 유지했는지 여부")
    key_moments: list[KeyMoment] = Field(
        description="오프라인 코칭에서 다룰 핵심 전환점 3~5개 (대화 턴 흐름에 따라 최대 5개까지 추출)"
    )
    summary_response_sentence: str = Field(
        description="전체 대화 흐름과 코칭 가이드를 바탕으로 정리한 핵심 응대 방향 한 문장 설명."
    )
    example_phrases: list[str] = Field(
        description="실제 상황에서 바로 쓸 수 있는 짧은 응대 예시 문구 5개."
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
    last_turn_rule = ""
    if is_final_turn or current_turn >= max_turn:
        last_turn_rule = (
            f"- {current_turn}턴(마지막 턴): 직원이 바로 직전에 한 반응('{last_user_text}')을 짚어 "
            "그 상황에 대한 비꼬는 혼잣말로만 끝내십시오."
        )

    return f"""
당신은 자기방어 훈련 시뮬레이션의 상대역 배우입니다.
- 상대 역할: {role} (성별: {role_gender}) | 참여자 성별: {participant_gender}
- 시나리오 프리셋: {selected_preset} | 상황/장소: {context}
{situation_block}{focus_block}- 허용 최대 강도: Level {max_level} | 현재 턴: {current_turn}/{max_turn}
- 회피 설정: {excluded_triggers}

[핵심 연기 규칙]
1. 노골적 성적·신체 폭력 묘사, 극단적 욕설, 트라우마 유발 위협은 절대 금지합니다. 이탈 선언 시 물러서고, 중단 요청 시 `[SESSION_ABORTED]`만 출력하세요.
2. 상황·역할 말투 규칙: {default_style_rule}
3. 직전 상대 대사와 같은 문장을 반복하지 말고, 1~2문장으로 짧게 대사만 출력하세요.
{last_turn_rule}
""".strip()


# 5. 폴백(Fallback) 대사
FALLBACK_LINES = {
    1: "말귀를 못 알아들으니 원, 혼자서 북 치고 장구 치고 다 해야 판이 돌아가겠네.",
    2: "죄송하다는 말만 되풀이한다고 나아지나… 혼자 중얼거리듯 비꼬는 혼잣말로 끝난다.",
    3: "끝까지 말끝 흐리는 것 봐… 혼자 중얼거리듯 비꼬는 혼잣말로 끝난다.",
}

DEFAULT_EXAMPLE_PHRASES = [
    "구체적으로 어떤 부분을 어떻게 수정하면 좋을지 업무 내용을 말씀해 주시면 바로 반영하겠습니다.",
    "어느 지점을 보완해야 하는지 업무 내용을 알려주시면 그 부분부터 확인하겠습니다.",
    "상사분께서 의도하시는 방향과 수정할 업무 내용을 짚어주시면 맞춰서 다시 작성하겠습니다.",
    "해당 자료에서 어떤 항목을 어떻게 고쳐야 하는지 구체적인 업무 내용을 말씀해 주시면 감사하겠습니다.",
    "수정해야 할 업무 내용을 명확히 알려주시면 그 기준으로 정리해서 다시 올리겠습니다.",
]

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
- 이상적 응대 방향: {default_ideal_guide}
- 마지막 턴({max_turn}턴)의 혼잣말은 직원이 바로 직전에 보인 말·말줄임·침묵·사과 상황에 대한 비꼼으로 작성하세요.

[문장 작성 원칙 - 매우 중요]
1. 핵심 전환점(key_moments)은 대화 흐름에 따라 3~5개(가능하면 5개)를 선별하세요.
2. 각 전환점의 연습 예시 문장(recommended_example)은 상사에게 비하 표현을 하지 않으면서 구체적인 상황을 차분히 짚어 말하는 짧은 응대 한 문장으로 작성하세요.
3. summary_response_sentence는 전체 대화 흐름과 코칭 방향을 바탕으로 정리한 핵심 응대 방향 한 문장 설명입니다.
4. example_phrases는 실제 현장에서 바로 쓸 수 있는 짧은 응대 예시 문구 5개입니다.
5. 각 전환점의 거절 후 이어짐 대사(followup_reply)는 역할·상황 맥락을 유지하고, 마지막 턴은 직전 직원 반응에 대한 비꼬는 혼잣말로 끝내세요.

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

            role_fallback_map = [
                (
                    "압박·빗댐 상황",
                    "구체적으로 어떤 부분을 어떻게 수정하면 좋을지 업무 내용을 말씀해 주시면 바로 반영하겠습니다.",
                    "말귀를 못 알아들으니 원, 혼자서 북 치고 장구 치고 다 해야 판이 돌아가겠네.",
                ),
                (
                    "말줄임·침묵·사과 반응",
                    "어느 지점을 보완해야 하는지 업무 내용을 알려주시면 그 부분부터 확인하겠습니다.",
                    "죄송하다는 말만 되풀이한다고 나아지나… 혼자 중얼거리듯 비꼬는 혼잣말로 끝난다.",
                ),
                (
                    "직전 반응에 대한 비꼬는 혼잣말",
                    "상사분께서 의도하시는 방향과 수정할 업무 내용을 짚어주시면 맞춰서 다시 작성하겠습니다.",
                    build_monologue_fallback(last_u_text),
                ),
            ]

            fallback_moments = []
            for idx, item in enumerate(user_logs[:5]):
                trig, ex_line, follow_line = role_fallback_map[idx % len(role_fallback_map)]
                fallback_moments.append({
                    "turn": item["turn"],
                    "trigger": f"{role}의 {trig}",
                    "user_response": item["text"],
                    "coaching_note": default_ideal_guide,
                    "recommended_example": ex_line,
                    "followup_reply": follow_line,
                })

            if parsed_report is None:
                st.warning(f"모델 서버 혼잡({last_err})으로 간이 요약 리포트를 생성했습니다.")
                parsed_report = {
                    "session_summary": (
                        f"{participant_code} 참여자가 '{role}' ({selected_preset}) 시뮬레이션을 "
                        f"{len(user_logs)}개 응답으로 진행했습니다."
                    ),
                    "primary_style": "동조·회피",
                    "hesitation_turns": slow_turns,
                    "boundary_maintained": False,
                    "key_moments": fallback_moments,
                    "summary_response_sentence": default_ideal_guide,
                    "example_phrases": DEFAULT_EXAMPLE_PHRASES,
                    "offline_coaching_focus": [
                        custom_coaching_focus
                        or "말줄임·침묵·'죄송합니다' 반복 대신 비하 표현 없이 구체적인 내용을 요청하는 연습",
                        "상황 맥락과 직전 반응에 대한 비꼬는 혼잣말에 위축되지 않고 중심을 잡는 연습",
                    ],
                }
            else:
                if not parsed_report.get("example_phrases"):
                    parsed_report["example_phrases"] = DEFAULT_EXAMPLE_PHRASES
                if not parsed_report.get("key_moments") and fallback_moments:
                    parsed_report["key_moments"] = fallback_moments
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
                "conversation_logs": st.session_state.logs,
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

    st.write(f"**요약:** {report['session_summary']}")

    latency_info = report.get("response_latency_summary", {})
    col1, col2, col3 = st.columns(3)
    col1.metric("주요 대응 유형", report["primary_style"])
    col2.metric("망설임(지연) 턴", str(report["hesitation_turns"]))
    col3.metric("경계 유지 여부", "유지됨" if report["boundary_maintained"] else "보완 필요")
    st.caption(
        f"응답 지연 통계: 평균 **{latency_info.get('avg_delay_sec', 0)}초** | "
        f"최대 **{latency_info.get('max_delay_sec', 0)}초** | "
        f"참여자 발화 **{latency_info.get('user_response_count', 0)}회**"
    )

    st.markdown("#### 🔍 핵심 전환점 (Key Moments)")
    for km in report["key_moments"][:5]:
        st.info(
            f"**{km['turn']}턴** | 압박 요인: {km['trigger']}\n\n"
            f"- 참여자 발화: \"{km['user_response']}\"\n"
            f"- 코칭 포인트: {km['coaching_note']}\n"
            f"- 제안 응대: \"{km['recommended_example']}\""
        )

    st.markdown("#### 🎯 오프라인 대면 코칭 집중 항목")
    for item in report["offline_coaching_focus"]:
        st.write(f"- {item}")

    st.markdown("#### 🔄 내 실제 응답 vs 상대 발화 흐름 (실제 대화 기준)")
    speaker_lines_by_turn = {}
    for log in report.get("conversation_logs", st.session_state.logs):
        t = log.get("turn")
        if t is not None and (log.get("speaker_role") == "assistant" or log.get("speaker") == role):
            speaker_lines_by_turn[t] = log.get("text", "")

    for km in report["key_moments"][:5]:
        t = km.get("turn")
        opponent_line = speaker_lines_by_turn.get(t) or f"({t}턴 {role} 발화)"
        my_line = km.get("user_response", "")
        st.markdown(
            f"**{t}턴**\n"
            f"- **{role}:** \"{opponent_line}\"\n"
            f"- **내 실제 응답:** \"{my_line}\""
        )

    st.markdown(f"#### ✨ 대화 흐름 요약 ({context})")
    flow_steps = []
    moments_list = report["key_moments"][:5]
    seen_role_lines = set()
    for idx, km in enumerate(moments_list):
        t = km.get("turn")
        if idx == 0:
            current_role_line = speaker_lines_by_turn.get(t) or f"({t}턴 {role} 발화)"
        else:
            prev_followup = moments_list[idx - 1].get("followup_reply", "")
            current_role_line = prev_followup or speaker_lines_by_turn.get(t) or f"({t}턴 {role} 발화)"
        current_role_line = clean_role_reply(current_role_line, role)
        if current_role_line in seen_role_lines:
            current_role_line = build_monologue_fallback(km.get("user_response", ""))
        seen_role_lines.add(current_role_line)
        flow_steps.append(f"**{t}턴**\n- **{role}:** \"{current_role_line}\"")

    if moments_list:
        last_u_resp = moments_list[-1].get("user_response", "")
        closing_role_line = speaker_lines_by_turn.get(max_turn) or build_monologue_fallback(last_u_resp)
        one_line_summary = report.get("summary_response_sentence") or default_ideal_guide
        phrases = (report.get("example_phrases") or DEFAULT_EXAMPLE_PHRASES)[:5]
        phrases_md = "\n".join([f"  - \"{p}\"" for p in phrases])

        flow_steps.append(
            f"**마무리 정리**\n"
            f"- **이어지는 {role} 대사:** \"{closing_role_line}\"\n"
            f"- **핵심 응대 한 문장:** {one_line_summary}\n"
            f"- **응대 예시 문구:**\n{phrases_md}"
        )
    st.markdown("\n\n".join(flow_steps))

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
