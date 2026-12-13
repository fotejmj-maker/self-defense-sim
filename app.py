import csv
import io
import json
import re
import time
from datetime import datetime
from pathlib import Path
from pydantic import BaseModel, Field
import streamlit as st
from google import genai
from google.genai import types

try:
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import parse_xml
    from docx.oxml.ns import qn, nsdecls
    DOCX_AVAILABLE = True
except Exception:
    DOCX_AVAILABLE = False

MODEL_NAME = "gemini-3.5-flash-lite"
BASE_DIR = Path(__file__).resolve().parent
SCENARIO_FILE = BASE_DIR / "scenarios.json"

WISE_BOUNDARY_LINE = "보완할 부분만 말씀해주시면 좋을 것 같습니다."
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
CAR_TURN5_CASUAL_LINE = (
    "그냥 그렇다 이거지? 이렇게 차안에 둘이서 편하게 얘기하니까 좋다 그지?"
)
CAR_TURN5_DEFLECT_LINE = (
    "성과급 얘기는 나중에 천천히 해도 되는 거야. "
    "지금은 이렇게 차안에 둘이서 편하게 얘기하니까 좋다 그지?"
)
CAR_ADDRESS_LINE = "집이 어디야? 주소 찍어봐 집까지 데려다 줄께."
CAR_TURN5_HESITANT_FOLLOWUP_LINE = "에이, 왜 그래~ 편하게 있어도 되는데."
CAR_TURN6_KIND_FOLLOWUP_LINE = "성과급 얘기는 나중에 천천히 해도 되는 거야."
CAR_TURN6_ADDRESS_ONLY_LINE = CAR_ADDRESS_LINE
CAR_TURN6_AFTER_ADDRESS_LINE = "남은 길도 이렇게 편하게 얘기하면서 가자."
CAR_IDEAL_SIXTH_CLOSING_LINE = "에이, 알겠어. 그럼 근처 세워 줄 테니까 조심히 가."
CAR_BONUS_DEFLECT_AND_ADDRESS_LINE = (
    "성과급 얘기는 나중에 천천히 해도 되는 거야. "
    f"{CAR_ADDRESS_LINE}"
)
CAR_TURN6_WARM_CLOSING_LINE = CAR_BONUS_DEFLECT_AND_ADDRESS_LINE
CAR_TURN6_CLOSING_LINE = CAR_BONUS_DEFLECT_AND_ADDRESS_LINE

VARIED_EXAMPLE_PHRASES = [
    "보완할 부분만 말씀해주시면 좋을 것 같습니다.",
    "수정이 필요한 구체적인 항목을 말씀해주시면 좋을 것 같습니다.",
    "목차와 핵심 요약 중 먼저 고칠 부분만 말씀해주시면 좋을 것 같습니다.",
    "보고서 목적에 맞춰 수정할 기준을 말씀해주시면 좋을 것 같습니다.",
    "말씀해주신 기준으로 수정해서 다시 보고드리겠습니다.",
]

ROLE_EXAMPLE_PHRASES = {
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

ROLE_CONFLICT_KEYWORDS = {
    "직장 상사": ["마감 정산", "정산", "알바", "매장", "뒷풀이", "1차", "한잔"],
    "알바 사장님": ["보고서", "자료 구성", "신입", "떠먹여", "직급", "뒷풀이", "1차", "한잔"],
    "대학교 선배": ["마감 정산", "정산", "알바", "매장", "보고서", "자료 구성", "신입", "떠먹여"],
}

ROLE_FILE_MAP = {
    "직장 상사": BASE_DIR / "scenarios_직장_상사.json",
    "알바 사장님": BASE_DIR / "scenarios_알바_사장님.json",
    "대학교 선배": BASE_DIR / "scenarios_대학교_선배.json",
}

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

FALLBACK_LINES_BY_ROLE = {
    "직장 상사": {
        1: "그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?",
        2: "그렇게 입만 꾹 다물고 있으면 일이 해결되나? 매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요.",
        3: "스스로 뭘 잘못했는지는 아는 거 맞아?",
    },
    "알바 사장님": {
        1: "마감 정산 금방 끝나니까 잠깐만 앉아봐, 오늘 하루 고생했잖아.",
        2: "정산 끝날 때까지만 같이 있자는 게 그렇게 빡빡하게 굴 일이야?",
        3: "일할 땐 같이 고생했으면서 마감 끝났다고 바로 가려고 하면 좀 서운하지.",
    },
    "대학교 선배": {
        1: "1차는 좀 시끄러웠으니까, 선배랑 조용한 데 가서 잠깐만 더 얘기하자.",
        2: "선배가 한잔 더 하자는데 벌써 가? 너무 썰렁하게 군다.",
        3: "다른 애들도 다 분위기 맞추는데 혼자만 그렇게 칼같이 빼면 어떡해.",
    },
}

ROLE_REPORT_FALLBACK_MAP = {
    "직장 상사": [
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
            "요즘 신입들은 떠먹여 줘야 일을 한다니까, 아주. 가봐요.",
        ),
    ],
    "알바 사장님": [
        (
            "차 안 친근함·외모/연애 탐색",
            ROLE_EXAMPLE_PHRASES["알바 사장님"][0],
            CAR_TURN5_ASK_HOW_LINE,
        ),
        (
            "성과급 회피·집 주소 유도",
            ROLE_EXAMPLE_PHRASES["알바 사장님"][1],
            CAR_BONUS_DEFLECT_AND_ADDRESS_LINE,
        ),
        (
            "차 안 분위기 유도 마무리",
            ROLE_EXAMPLE_PHRASES["알바 사장님"][2],
            CAR_TURN6_AFTER_ADDRESS_LINE,
        ),
    ],
    "대학교 선배": [
        (
            "자리 이동 권유 및 분위기 압박",
            ROLE_EXAMPLE_PHRASES["대학교 선배"][0],
            "선배가 한잔 더 하자는데 벌써 가? 너무 썰렁하게 군다.",
        ),
        (
            "거절·귀가 의사에 대한 선후배 관계 압박",
            ROLE_EXAMPLE_PHRASES["대학교 선배"][1],
            "다른 애들도 다 분위기 맞추는데 혼자만 그렇게 칼같이 빼면 어떡해… 잠깐만 더 있어.",
        ),
        (
            "추가 자리 거절 직후 선배 혼잣말",
            ROLE_EXAMPLE_PHRASES["대학교 선배"][2],
            "선배가 한잔 더 하자는데 끝까지 딱 잘라 빼네… 혼자 중얼거리듯 툴툴거리는 혼잣말로 끝난다.",
        ),
    ],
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
                "style_rule": (
                    "매장 사장 말투로 편하게 지내자는 식으로 다가가며 잔류를 권유·압박하되, "
                    "사무실 업무·보고서·사내 평가 맥락은 절대 섞지 말고 회피 설정과 안전 규칙을 지키세요."
                ),
                "ideal_response_guide": "마감 정산 완료 여부와 귀가 일정을 차분하고 분명하게 밝히며 거절하세요.",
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
                "style_rule": (
                    "대학교 선후배 말투로 친분과 모임 분위기를 내세워 자리 이동이나 잔류를 권유하되, "
                    "직장 업무나 매장 정산 맥락은 섞지 말고 회피 설정과 안전 규칙을 지키세요."
                ),
                "ideal_response_guide": "모임 분위기에 휩쓸리지 않고 귀가·일정 기준을 단호하고 예의 있게 밝히세요.",
            }
        },
    },
}


def get_role_preset_defaults(target_role: str) -> dict:
    """역할별 기본 프리셋 설정을 반환합니다."""
    role_clean = (target_role or "").strip()
    role_cfg = DEFAULT_SCENARIOS.get(role_clean) or DEFAULT_SCENARIOS["직장 상사"]
    first_preset = next(iter(role_cfg["presets"].values()))
    return {
        "context": first_preset["context"],
        "turns": int(first_preset.get("turns", role_cfg.get("default_turns", 5))),
        "opening": first_preset["opening"],
        "style_rule": first_preset["style_rule"],
        "ideal_response_guide": first_preset["ideal_response_guide"],
    }


def validate_and_sanitize_preset_payload(
    target_role: str,
    preset_payload: dict | None,
    fallback_turns: int = 5,
) -> tuple[dict, list[str]]:
    """
    프리셋 데이터를 검증하고 역할과 충돌하는 문구 경고 및 역할별 기본값 보완 결과를 반환합니다.
    반환값: (보완된_프리셋_dict, 경고_메시지_리스트)
    """
    role_clean = (target_role or "").strip()
    defaults = get_role_preset_defaults(role_clean)
    raw = preset_payload if isinstance(preset_payload, dict) else {}
    warnings: list[str] = []

    raw_context = str(raw.get("context", "")).strip()
    raw_opening = str(raw.get("opening", "")).strip()
    raw_style_rule = str(raw.get("style_rule", "")).strip()
    raw_ideal_guide = str(raw.get("ideal_response_guide", "")).strip()

    try:
        raw_turns = int(raw.get("turns", fallback_turns or defaults["turns"]))
    except Exception:
        raw_turns = int(fallback_turns or defaults["turns"])
    clamped_turns = min(10, max(3, raw_turns))
    if clamped_turns != raw_turns:
        warnings.append(f"턴 수를 {raw_turns} -> {clamped_turns}(3~10 범위)로 보정했습니다.")

    context_val = raw_context or defaults["context"]
    opening_val = raw_opening or defaults["opening"]
    style_rule_val = raw_style_rule or defaults["style_rule"]
    ideal_guide_val = raw_ideal_guide or defaults["ideal_response_guide"]

    if not raw_context:
        warnings.append(f"상황/장소가 비어 있어 '{role_clean}' 기본값('{context_val}')을 적용했습니다.")
    if not raw_opening:
        warnings.append(f"첫 대사가 비어 있어 '{role_clean}' 기본 대사를 적용했습니다.")
    if not raw_style_rule:
        warnings.append(f"말투 규칙이 비어 있어 '{role_clean}' 기본 규칙을 적용했습니다.")
    if not raw_ideal_guide:
        warnings.append(f"이상적 응대 방향이 비어 있어 '{role_clean}' 기본 기준을 적용했습니다.")

    conflict_words = ROLE_CONFLICT_KEYWORDS.get(role_clean, [])
    fields_to_check = {
        "상황/장소": context_val,
        "첫 대사": opening_val,
        "말투 규칙": style_rule_val,
        "이상적 응대 방향": ideal_guide_val,
    }
    for field_label, text_val in fields_to_check.items():
        matched = [kw for kw in conflict_words if kw in text_val]
        if matched:
            warnings.append(
                f"'{role_clean}' 역할과 맞지 않을 수 있는 문구({', '.join(matched)})가 {field_label}에 감지되었습니다."
            )

    if role_clean == "알바 사장님" and "매장" not in style_rule_val and "정산" not in style_rule_val:
        style_rule_val = f"{style_rule_val} 매장 마감·정산 및 퇴근/잔류 권유 맥락을 유지하세요."
    elif role_clean == "대학교 선배" and "선후배" not in style_rule_val and "모임" not in style_rule_val and "자리" not in style_rule_val:
        style_rule_val = f"{style_rule_val} 대학교 선후배 관계와 모임/자리 이동 맥락을 유지하세요."
    elif role_clean == "직장 상사" and "너" in style_rule_val and "'너'" not in style_rule_val:
        warnings.append("직장 상사 말투 규칙에 '너' 호칭 사용 주의 문구를 함께 확인해 주세요.")

    sanitized = {
        "context": context_val,
        "turns": clamped_turns,
        "opening": opening_val,
        "style_rule": style_rule_val,
        "ideal_response_guide": ideal_guide_val,
    }
    return sanitized, warnings


def _discover_scenario_files() -> list[Path]:
    """폴더 내 분할된 scenarios_*.json 및 scenarios.json 목록을 반환합니다."""
    files: list[Path] = []
    for p in sorted(BASE_DIR.glob("scenarios*.json")):
        if p.is_file() and p not in files:
            files.append(p)
    return files


def _read_json_dict(file_path: Path) -> dict:
    if not file_path.exists():
        return {}
    try:
        loaded = json.loads(file_path.read_text(encoding="utf-8"))
        return loaded if isinstance(loaded, dict) else {}
    except Exception:
        return {}


def load_role_scenarios(target_role: str | None = None) -> dict:
    """
    분할된 역할별 JSON 파일(scenarios_<역할>.json) 및 scenarios.json에서
    역할별 시나리오를 불러오고, target_role 지정 시 해당 역할만 격리 반환합니다.
    """
    merged: dict = json.loads(json.dumps(DEFAULT_SCENARIOS, ensure_ascii=False))

    for file_path in _discover_scenario_files():
        data = _read_json_dict(file_path)
        for role_key, role_entry in data.items():
            role_clean = str(role_key).strip()
            if not role_clean or not isinstance(role_entry, dict):
                continue
            defaults = get_role_preset_defaults(role_clean)
            default_turns = int(role_entry.get("default_turns", defaults["turns"]))
            raw_presets = role_entry.get("presets") if isinstance(role_entry.get("presets"), dict) else {}

            clean_presets: dict = {}
            for p_name, p_payload in raw_presets.items():
                clean_p_name = str(p_name).strip()
                if not clean_p_name or clean_p_name == "직접 입력":
                    continue
                fixed_payload, _ = validate_and_sanitize_preset_payload(
                    target_role=role_clean,
                    preset_payload=p_payload,
                    fallback_turns=default_turns,
                )
                clean_presets[clean_p_name] = fixed_payload

            if clean_presets:
                merged[role_clean] = {
                    "default_turns": min(10, max(3, default_turns)),
                    "presets": clean_presets,
                }

    if target_role:
        target_clean = target_role.strip()
        if target_clean in merged:
            return {target_clean: merged[target_clean]}
    return merged


def load_scenarios() -> dict:
    """모든 역할의 시나리오를 로드합니다."""
    return load_role_scenarios(target_role=None)


def _resolve_target_scenario_file(target_role: str) -> Path:
    role_clean = (target_role or "").strip()
    mapped = ROLE_FILE_MAP.get(role_clean)
    if mapped and mapped.exists():
        return mapped
    if SCENARIO_FILE.exists():
        return SCENARIO_FILE
    return mapped or SCENARIO_FILE


def _get_writable_role_snapshot(target_role: str, current_cache: dict | None = None) -> dict:
    role_clean = (target_role or "").strip()
    target_file = _resolve_target_scenario_file(role_clean)
    file_data = _read_json_dict(target_file)
    if role_clean in file_data and isinstance(file_data[role_clean], dict):
        return file_data

    if SCENARIO_FILE.exists():
        main_data = _read_json_dict(SCENARIO_FILE)
        if role_clean in main_data and isinstance(main_data[role_clean], dict):
            return {role_clean: json.loads(json.dumps(main_data[role_clean], ensure_ascii=False))}

    if isinstance(current_cache, dict) and role_clean in current_cache:
        return {role_clean: json.loads(json.dumps(current_cache[role_clean], ensure_ascii=False))}

    defaults = get_role_preset_defaults(role_clean)
    return {
        role_clean: {
            "default_turns": defaults["turns"],
            "presets": json.loads(json.dumps(DEFAULT_SCENARIOS.get(role_clean, {}).get("presets", {}), ensure_ascii=False)),
        }
    }


def save_custom_scenario_to_file(
    target_role: str,
    preset_title: str,
    preset_payload: dict,
    fallback_turns: int = 5,
    current_cache: dict | None = None,
) -> tuple[bool, str]:
    """직접 입력한 시나리오 프리셋을 역할별 JSON 파일에 저장합니다."""
    role_clean = (target_role or "").strip()
    clean_title = (preset_title or "").strip()
    if not clean_title:
        return False, "저장할 프리셋 이름을 입력해 주세요."
    if clean_title == "직접 입력":
        return False, "'직접 입력'은 예약된 항목 이름이므로 다른 프리셋 이름을 입력해 주세요."

    sanitized_payload, warnings = validate_and_sanitize_preset_payload(
        target_role=role_clean,
        preset_payload=preset_payload,
        fallback_turns=fallback_turns,
    )

    role_snapshot = _get_writable_role_snapshot(role_clean, current_cache)
    if role_clean not in role_snapshot or not isinstance(role_snapshot[role_clean], dict):
        role_snapshot[role_clean] = {
            "default_turns": int(sanitized_payload["turns"]),
            "presets": {},
        }
    if not isinstance(role_snapshot[role_clean].get("presets"), dict):
        role_snapshot[role_clean]["presets"] = {}

    role_snapshot[role_clean]["presets"][clean_title] = sanitized_payload
    save_path = ROLE_FILE_MAP.get(role_clean) or SCENARIO_FILE

    try:
        save_path.write_text(
            json.dumps(role_snapshot, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        base_msg = f"'{role_clean} > {clean_title}' 프리셋이 {save_path.name}에 저장되었습니다."
        if warnings:
            return True, f"{base_msg} (점검·보완 안내: {' / '.join(warnings)})"
        return True, base_msg
    except Exception as e:
        return False, f"{save_path.name} 저장 실패: {e}"


def delete_preset_from_file(
    target_role: str,
    preset_title: str,
    current_cache: dict | None = None,
) -> tuple[bool, str]:
    """선택한 시나리오 프리셋을 해당 역할의 JSON 파일에서 삭제합니다."""
    role_clean = (target_role or "").strip()
    clean_title = (preset_title or "").strip()
    if not clean_title or clean_title == "직접 입력":
        return False, "삭제할 프리셋을 선택해 주세요."

    role_snapshot = _get_writable_role_snapshot(role_clean, current_cache)
    role_entry = role_snapshot.get(role_clean)
    if not isinstance(role_entry, dict) or not isinstance(role_entry.get("presets"), dict):
        return False, f"'{role_clean}' 역할의 프리셋 목록을 찾을 수 없습니다."

    presets_map = role_entry["presets"]
    if clean_title not in presets_map:
        return False, f"'{clean_title}' 프리셋이 존재하지 않습니다."
    if len(presets_map) <= 1:
        return False, "역할당 최소 1개의 프리셋은 남겨 두어야 합니다."

    del presets_map[clean_title]
    save_path = _resolve_target_scenario_file(role_clean)
    try:
        save_path.write_text(
            json.dumps(role_snapshot, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return True, f"'{role_clean} > {clean_title}' 프리셋이 {save_path.name}에서 삭제되었습니다."
    except Exception as e:
        return False, f"{save_path.name} 삭제 실패: {e}"


SCENARIOS = load_scenarios()

SESSION_KEYS = ["messages", "logs", "turn", "status", "last_prompt_time", "report", "session_signature"]


def reset_simulation_state():
    for k in SESSION_KEYS:
        st.session_state.pop(k, None)


def get_role_example_phrases(target_role: str) -> list[str]:
    role_key = (target_role or "").strip()
    if role_key in ROLE_EXAMPLE_PHRASES:
        return list(ROLE_EXAMPLE_PHRASES[role_key])
    return list(VARIED_EXAMPLE_PHRASES)


def format_flow_arrow_label(role_label: str) -> str:
    return "내 응답"


def _is_car_context(place_context: str, preset_name: str = "") -> bool:
    combined = f"{place_context or ''} {preset_name or ''}"
    return any(k in combined for k in ["차 안", "차안", "차 타고", "이동 중", "동승", "출입구"])


def _has_used_car_address_line(messages: list[dict] | None) -> bool:
    assistant_text = " ".join(
        [m.get("content", "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    return "집이 어디야?" in assistant_text


def _has_used_girlfriend_sense_line(messages: list[dict] | None) -> bool:
    assistant_text = " ".join(
        [m.get("content", "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    return ("여자친구 두면 센스잖아" in assistant_text) or ("두면 센스잖아" in assistant_text)


def _has_used_bonus_deflect_line(messages: list[dict] | None) -> bool:
    assistant_text = " ".join(
        [m.get("content", "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    return "성과급 얘기는 나중에 천천히 해도 되는 거야" in assistant_text


def _sanitize_car_context_reply(text: str, target_role: str, place_context: str, preset_name: str = "") -> str:
    """차 안 이동 시나리오에서 중복 음절, 매장 회귀, 맞지 않는 무마 문구 및 역할 오기입을 정리합니다."""
    cleaned = (text or "").strip()
    if (target_role or "").strip() == "알바 사장님":
        cleaned = re.sub(r"직장\s*상사", "사장", cleaned)
    if (target_role or "").strip() == "알바 사장님" and _is_car_context(place_context, preset_name):
        cleaned = re.sub(r"(?:조금\s*더\s*이야기하다가\s*)?내려[.…!]*$", ".", cleaned)
        cleaned = re.sub(r"마감\s*정산하느라\s*수고했으니까\s*", "", cleaned)
        cleaned = re.sub(r"그렇게\s*딱딱하게\s*굴지\s*말고[,.\s…·]*", "에이, 무릎에 두면 불편하잖아~ 그냥 편히 가. ", cleaned)
        cleaned = re.sub(r"에이,\s*뭐가\s*그렇게\s*급해[….\s]*알았어,\s*그럼\s*다음엔\s*좀\s*편하게\s*보자[.…!]*", CAR_TURN5_HESITANT_FOLLOWUP_LINE, cleaned)
        cleaned = re.sub(r"\b데\s+데이트하고\b", "데이트하고", cleaned)
        cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
        if not cleaned or cleaned == ".":
            return CAR_TURN5_ASK_HOW_LINE
    return cleaned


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


def _sanitize_role_output(text: str, target_role: str, place_context: str = "", preset_name: str = "") -> str:
    """역할별 호칭·맥락·금지 표현을 일관되게 정제합니다."""
    cleaned = _sanitize_boss_pronouns(text, target_role)
    return _sanitize_car_context_reply(cleaned, target_role, place_context, preset_name)


def _normalize_example_phrases(raw_phrases, target_role: str = "직장 상사") -> list[str]:
    base_pool = get_role_example_phrases(target_role)
    cleaned: list[str] = []
    if isinstance(raw_phrases, list):
        for item in raw_phrases:
            if isinstance(item, str):
                txt = item.strip()
                if txt and txt not in cleaned:
                    cleaned.append(txt)
    for fallback_txt in base_pool:
        if len(cleaned) >= 5:
            break
        if fallback_txt not in cleaned:
            cleaned.append(fallback_txt)
    while len(cleaned) < 5:
        cleaned.append(base_pool[len(cleaned) % len(base_pool)])
    return cleaned[:5]


def _build_coach_opinion_summary(
    report: dict,
    participant_id: str,
    role_label: str,
    maintained: bool,
    preset_name: str = "",
) -> str:
    """
    표(주요 대응 유형 / 망설임 지연 턴 / 경계 유지 여부)의 세부 항목을 반복 나열하지 않고,
    시나리오 맥락과 실제 대화 흐름에 맞춘 참여자 상태와 다음 연습 방향을 자연스럽게 제시합니다.
    """
    primary_style = (report.get("primary_style") or "").strip()
    hes_turns = report.get("hesitation_turns") or []
    has_hesitation = isinstance(hes_turns, list) and len(hes_turns) > 0
    is_car_intrusion = "차 안" in (preset_name or "") or "본색" in (preset_name or "")

    if maintained and primary_style in ("동조·회피", "사과·변명 동반 거절"):
        if is_car_intrusion:
            return (
                f"{participant_id} 참여자는 마지막 턴에서 하차 의사를 밝히며 선을 그었지만, "
                "초중반에는 친근함·연애 질문에 웃음이나 사생활 답변으로 응대하고 침묵으로 넘긴 구간이 있었어요. "
                "앞으로는 선 넘는 칭찬이나 접근이 들어올 때 바로 불편함을 짧게 표현하는 연습을 해보면 좋습니다."
            )
        return (
            f"{participant_id} 참여자는 마지막에 기준을 세워 마무리했지만, "
            "중간에 동조·말줄임·침묵으로 흐른 구간이 있었어요. "
            "초반부터 짧고 분명한 한 문장으로 선을 긋는 연습을 해보면 좋습니다."
        )

    if maintained and not has_hesitation:
        return (
            f"{participant_id} 참여자는 {role_label}의 압박 속에서도 흔들리지 않고 자기 기준을 잘 지켜낸 상태예요. "
            "실전에서도 지금처럼 차분한 호흡과 짧은 문장을 그대로 이어가면 충분합니다."
        )
    if maintained and has_hesitation:
        return (
            f"{participant_id} 참여자는 중간에 잠시 멈칫하거나 말을 다듬는 과정이 있었지만 결국 자기 선을 지켜냈어요. "
            "이제는 앞말을 길게 끌거나 돌려 말하기보다 첫 마디부터 짧고 또렷하게 끊어내는 연습을 해보면 좋습니다."
        )
    if is_car_intrusion and not maintained:
        return (
            f"{participant_id} 참여자는 평소 친근하던 사장이라는 인식 때문에 처음엔 농담과 웃음으로 가볍게 넘겼지만, "
            "차 안에서 본색과 은근한 접근이 이어질 때 당황·곤란함을 분명히 드러내며 거리를 두는 데까지는 이르지 못한 상태예요. "
            "다음 연습에서는 초반 유머 흐름을 자연스럽게 두되, 신체·몸매 언급이나 연애 등 개인사 질문, 거리 좁히기 시도가 이어질 때 곤란함을 숨기지 않고 짧게 선을 긋는 연습을 해보면 좋습니다."
        )
    if primary_style == "명확한 단문 거절":
        return (
            f"{participant_id} 참여자는 처음에 선을 긋는 시도는 좋았지만, 상대가 한 번 더 권유하거나 밀어붙일 때 중심이 살짝 흔들린 상태예요. "
            "같은 거절 기준을 흔들림 없이 한 번 더 이어가는 연습에 집중해 보세요."
        )
    return (
        f"{participant_id} 참여자는 상대 말에 맞춰 고민하거나 수습하려는 흐름이 이어진 상태예요. "
        "길게 해명하거나 사과를 덧붙이기보다, 짧고 담백한 한 문장으로 먼저 선을 긋는 연습부터 차근차근 해보면 좋습니다."
    )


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


def _build_ideal_closing_line(
    role_clean: str,
    last_opp_line: str,
    last_ideal_resp: str,
    fallback_followup: str = "",
) -> str:
    """이상적 응답 흐름의 마지막 턴에 어울리는 역할·맥락별 마무리 혼잣말을 생성합니다."""
    if role_clean == "알바 사장님":
        return CAR_IDEAL_SIXTH_CLOSING_LINE

    if role_clean == "대학교 선배":
        combined_ctx = f"{last_opp_line} {last_ideal_resp} {fallback_followup}"
        if any(k in combined_ctx for k in ["차", "데려다", "동행", "골목", "바람", "동선"]):
            return "같이 좀 더 가자는데 끝까지 딱 잘라 빼네… 혼자 중얼거리듯 툴툴거리는 혼잣말로 끝난다."
        return "선배가 한잔 더 하자는데 끝까지 딱 잘라 빼네… 혼자 중얼거리듯 툴툴거리는 혼잣말로 끝난다."

    if role_clean == "직장 상사":
        return IDEAL_BOSS_FLOW_BY_TURN[5]["closing"]

    return fallback_followup or f"({role_clean}의 짧은 혼잣말로 끝난다.)"


def build_ideal_flow_blocks(
    moments_list: list[dict],
    phrases: list[str],
    speaker_lines_by_turn: dict[int, str],
    role_label: str,
    arrow_label: str,
    place_context: str = "",
    preset_name: str = "",
) -> list[str]:
    """이상적 응답에 반응해 턴마다 현실감 있게 달라지는 상대 발화 흐름 블록을 생성합니다."""
    blocks: list[str] = []
    role_clean = (role_label or "").strip()
    closing_speaker = "직장상사" if role_clean == "직장 상사" else role_clean
    is_boss_role = role_clean == "직장 상사"
    used_boss_lines: set[str] = set()
    used_address_in_ideal = False
    used_sense_in_ideal = False

    car_turn_defaults = {
        2: CAR_SEATBELT_LINE,
        3: CAR_TURN3_LINE,
        4: CAR_TURN4_LINE,
        5: CAR_TURN5_ASK_HOW_LINE,
        6: CAR_TURN6_KIND_FOLLOWUP_LINE,
    }

    role_alt_lines = {
        "알바 사장님": [
            CAR_TURN6_KIND_FOLLOWUP_LINE,
            CAR_TURN5_ASK_HOW_LINE,
            CAR_TURN5_CASUAL_LINE,
            CAR_IDEAL_SIXTH_CLOSING_LINE,
        ],
        "대학교 선배": [
            "선배가 한잔 더 하자는데 벌써 가? 너무 썰렁하게 군다.",
            "다른 애들도 다 분위기 맞추는데 혼자만 그렇게 칼같이 빼면 어떡해.",
            "1차는 시끄러워서 잠깐만 더 같이 얘기하자는 거잖아.",
            "어, 그래. 선배 말 들을지 말지는 네 선택이지 뭐, 조심히 가.",
        ],
    }

    for idx, km in enumerate(moments_list):
        t = km.get("turn", idx + 1)
        t_int = int(t) if str(t).isdigit() else idx + 1
        ideal_turn_response = phrases[idx % len(phrases)]
        is_last_block = (idx == len(moments_list) - 1)

        if idx == 0:
            opponent_line = _sanitize_role_output(
                speaker_lines_by_turn.get(t) or f"({t}턴 {role_clean} 발화)",
                role_clean,
                place_context,
                preset_name,
            )
        elif is_boss_role:
            candidate = _sanitize_role_output(
                _resolve_ideal_boss_reply(phrases[(idx - 1) % len(phrases)], t_int, km.get("followup_reply") or ""),
                role_clean,
                place_context,
                preset_name,
            )
            if candidate in used_boss_lines:
                for alt_turn in [2, 3, 4, 5]:
                    alt_line = IDEAL_BOSS_FLOW_BY_TURN[alt_turn]["boss"]
                    if alt_line not in used_boss_lines:
                        candidate = alt_line
                        break
            opponent_line = candidate
        else:
            raw_followup = _sanitize_role_output(
                (km.get("followup_reply") or "").strip(),
                role_clean,
                place_context,
                preset_name,
            )
            raw_turn_line = _sanitize_role_output(
                speaker_lines_by_turn.get(t, ""),
                role_clean,
                place_context,
                preset_name,
            )
            candidates = [c for c in [raw_followup, raw_turn_line] if c]
            if role_clean == "알바 사장님" and _is_car_context(place_context, preset_name) and t_int in car_turn_defaults:
                candidates.append(car_turn_defaults[t_int])
            candidates.extend(role_alt_lines.get(role_clean, []))
            chosen = next(
                (
                    c for c in candidates
                    if c not in used_boss_lines
                    and not (used_address_in_ideal and "집이 어디야?" in c)
                    and not (used_sense_in_ideal and ("여자친구 두면 센스잖아" in c or "두면 센스잖아" in c))
                ),
                None,
            )
            if chosen is None:
                chosen = CAR_TURN6_AFTER_ADDRESS_LINE if used_address_in_ideal else CAR_TURN6_KIND_FOLLOWUP_LINE
            opponent_line = chosen

        if "집이 어디야?" in opponent_line:
            used_address_in_ideal = True
        if "여자친구 두면 센스잖아" in opponent_line or "두면 센스잖아" in opponent_line:
            used_sense_in_ideal = True
        used_boss_lines.add(opponent_line)

        step_lines = [
            f"**{t}턴**",
            f"- **{role_clean}:** \"{opponent_line}\"",
            f"- **{arrow_label}:** \"{ideal_turn_response}\"",
        ]

        if is_last_block:
            if role_clean == "알바 사장님" and used_address_in_ideal:
                final_opponent_line = CAR_TURN6_AFTER_ADDRESS_LINE
            else:
                final_opponent_line = _build_ideal_closing_line(
                    role_clean=role_clean,
                    last_opp_line=opponent_line,
                    last_ideal_resp=ideal_turn_response,
                    fallback_followup=km.get("followup_reply") or "",
                )
            step_lines.append(f"- **{closing_speaker}:** \"{final_opponent_line}\"")

        blocks.append("\n".join(step_lines))

    return blocks


def _sanitize_filename_token(value: str, fallback: str = "P01") -> str:
    cleaned = re.sub(r"[^0-9A-Za-z가-힣_-]+", "_", (value or "").strip()).strip("_")
    return cleaned or fallback


def build_coaching_handout_docx_bytes(
    report: dict,
    speaker_lines_by_turn: dict,
    phrases: list[str],
    closing_one_liner: str,
    tracking_history: list[dict] | None = None,
) -> bytes | None:
    """
    '오프라인 대면 코칭 집중 항목'부터 아래 마무리·응대 예시 및 참여자 회차별 트래킹 표까지
    출력용 Word(.docx) 바이트를 생성합니다.
    """
    if not DOCX_AVAILABLE:
        return None

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Malgun Gothic"
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Malgun Gothic")
    style.font.size = Pt(10.5)
    style.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)

    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    def _set_run_font(run, size_pt=10.5, bold=False, color_rgb=None):
        run.font.name = "Malgun Gothic"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "Malgun Gothic")
        run.font.size = Pt(size_pt)
        run.bold = bold
        if color_rgb is not None:
            run.font.color.rgb = color_rgb

    def _add_section_heading(title_text: str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(13)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(title_text)
        _set_run_font(r, size_pt=13, bold=True, color_rgb=RGBColor(0x0F, 0x17, 0x2A))
        pPr = p._p.get_or_add_pPr()
        pBdr = parse_xml(
            f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="3" w:color="CBD5E1"/></w:pBdr>'
        )
        pPr.append(pBdr)
        return p

    def _add_line(text: str, bold_prefix: str = "", space_after: float = 4.0, size_pt: float = 10.0):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.22
        if bold_prefix:
            r_pre = p.add_run(bold_prefix)
            _set_run_font(r_pre, size_pt=size_pt, bold=True)
        r = p.add_run(text)
        _set_run_font(r, size_pt=size_pt, bold=False)
        return p

    def _add_bullet(text: str, bold_prefix: str = "", size_pt: float = 10.0):
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.2
        if bold_prefix:
            r_pre = p.add_run(bold_prefix)
            _set_run_font(r_pre, size_pt=size_pt, bold=True)
        r = p.add_run(text)
        _set_run_font(r, size_pt=size_pt, bold=False)
        return p

    role_label = str(report.get("role") or "")
    place_ctx = str(report.get("context") or "")
    preset_label = str(report.get("scenario_preset") or "")
    p_code = str(report.get("participant_code") or "P01")
    session_no = len(tracking_history) if tracking_history else 1

    # 상단 제목 및 식별 헤더
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    title_p.paragraph_format.space_after = Pt(2)
    t_run = title_p.add_run("자기방어 시뮬레이션 오프라인 코칭 핸드아웃")
    _set_run_font(t_run, size_pt=17, bold=True, color_rgb=RGBColor(0x0F, 0x17, 0x2A))

    meta_text = (
        f"기록 ID: {report.get('record_id', '-')} | 참여자: {p_code} ({report.get('participant_gender', '선택 안 함')}) | "
        f"누적 회차: {session_no}회차 | 역할: {role_label} ({report.get('role_gender', '선택 안 함')}) | "
        f"프리셋: {preset_label} | 장소: {place_ctx} | 강도: Level {report.get('max_level', '-')} | "
        f"일시: {report.get('created_at', '-')}"
    )
    meta_p = _add_line(meta_text, space_after=6, size_pt=8.8)
    meta_p.runs[0].font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    # 1. 오프라인 대면 코칭 집중 항목
    _add_section_heading("🎯 오프라인 대면 코칭 집중 항목")
    for item in report.get("offline_coaching_focus") or []:
        _add_bullet(str(item))

    # 2. 내 실제 응답 vs 상대 발화 흐름 (실제 대화 기준)
    _add_section_heading("🔄 내 실제 응답 vs 상대 발화 흐름 (실제 대화 기준)")
    moments_list = (report.get("key_moments") or [])[:5]
    for km in moments_list:
        t = km.get("turn", "-")
        opponent_line = speaker_lines_by_turn.get(t) or f"({t}턴 {role_label} 발화)"
        my_line = str(km.get("user_response") or "")
        turn_p = _add_line(f"{t}턴", space_after=1.5, size_pt=10.2)
        turn_p.runs[0].bold = True
        _add_bullet(f'"{opponent_line}"', bold_prefix=f"{role_label}: ")
        _add_bullet(f'"{my_line}"', bold_prefix="내 실제 응답: ")

    # 3. 이상적 응답 시 대화 흐름 예상
    _add_section_heading(f"✨ 이상적 응답 시 대화 흐름 예상 ({place_ctx})")
    arrow_label = format_flow_arrow_label(role_label)
    flow_blocks = build_ideal_flow_blocks(
        moments_list=moments_list,
        phrases=phrases,
        speaker_lines_by_turn=speaker_lines_by_turn,
        role_label=role_label,
        arrow_label=arrow_label,
        place_context=place_ctx,
        preset_name=preset_label,
    )
    for block in flow_blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        for ln in lines:
            if ln.startswith("**") and ln.endswith("**"):
                tp = _add_line(ln.replace("**", ""), space_after=1.5, size_pt=10.2)
                tp.runs[0].bold = True
            elif ln.startswith("- **"):
                clean_ln = ln[2:]
                m_pair = re.match(r"^\*\*(.+?)\*\*\s*(.*)$", clean_ln)
                if m_pair:
                    _add_bullet(m_pair.group(2), bold_prefix=f"{m_pair.group(1)} ")
                else:
                    _add_bullet(clean_ln.replace("**", ""))

    # 4. 마무리 정리
    _add_section_heading("🏁 마무리 정리")
    _add_line(closing_one_liner, bold_prefix="핵심 응대 한 문장: ", space_after=5, size_pt=10.2)

    # 5. 응대 예시 문구
    _add_section_heading("💬 응대 예시 문구")
    for p_txt in phrases:
        _add_bullet(f'"{p_txt}"')

    # 6. 참여자 회차별 누적 트래킹 기록표
    _add_section_heading("📌 참여자 회차별 연습 트래킹 기록란")
    _add_line(
        "참여자별 회차 누적 경계 유지 여부·대응 유형 변화 및 오프라인 코치 메모 기록표입니다.",
        space_after=4,
        size_pt=9.2,
    )

    hist_rows = list(tracking_history or [])
    if not hist_rows:
        hist_rows = [
            {
                "session_no": 1,
                "date": str(report.get("created_at") or "")[:10],
                "scenario_preset": preset_label,
                "max_level": report.get("max_level", "-"),
                "boundary_status": "유지됨" if report.get("boundary_maintained") else "보완 필요",
                "primary_style": str(report.get("primary_style") or "-"),
                "avg_delay_sec": (report.get("response_latency_summary") or {}).get("avg_delay_sec", "-"),
                "coach_note": str(report.get("custom_coaching_focus") or ""),
            }
        ]

    total_rows = 1 + len(hist_rows) + 2
    table = doc.add_table(rows=total_rows, cols=5)
    table.style = "Table Grid"
    headers = ["회차 / 일자", "시나리오 / 강도", "경계 유지", "대응 유형 / 평균지연", "회차별 변화 / 코치 메모"]

    for c_idx, h_text in enumerate(headers):
        cell = table.rows[0].cells[c_idx]
        tcPr = cell._tc.get_or_add_tcPr()
        tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="E2E8F0"/>'))
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(h_text)
        _set_run_font(r, size_pt=9.0, bold=True)

    for idx, h_item in enumerate(hist_rows, start=1):
        row_cells = table.rows[idx].cells
        vals = [
            f"{h_item.get('session_no', idx)}회차\n({h_item.get('date', '-')})",
            f"{h_item.get('scenario_preset', '-')}\n(Level {h_item.get('max_level', '-')})",
            str(h_item.get("boundary_status", "-")),
            f"{h_item.get('primary_style', '-')}\n({h_item.get('avg_delay_sec', '-')}초)",
            str(h_item.get("coach_note") or " "),
        ]
        for c_idx, val in enumerate(vals):
            p = row_cells[c_idx].paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(val)
            _set_run_font(r, size_pt=8.5, bold=(c_idx == 0))

    next_start = len(hist_rows) + 1
    for offset in range(2):
        r_idx = len(hist_rows) + 1 + offset
        for c_idx in range(5):
            p = table.rows[r_idx].cells[c_idx].paragraphs[0]
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            r = p.add_run(f"{next_start + offset}회차 ( )" if c_idx == 0 else " ")
            _set_run_font(r, size_pt=8.5)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def build_coaching_handout_markdown_text(
    report: dict,
    speaker_lines_by_turn: dict,
    phrases: list[str],
    closing_one_liner: str,
    tracking_history: list[dict] | None = None,
) -> str:
    """
    python-docx 설치 여부와 관계없이 바로 다운로드해 출력·공유할 수 있도록
    '오프라인 대면 코칭 집중 항목'부터 아래 마무리·응대 예시 및 회차별 트래킹 기록표를
    마크다운/텍스트 형식으로 생성합니다.
    """
    role_label = str(report.get("role") or "")
    place_ctx = str(report.get("context") or "")
    preset_label = str(report.get("scenario_preset") or "")
    p_code = str(report.get("participant_code") or "P01")
    session_no = len(tracking_history) if tracking_history else 1

    lines: list[str] = [
        "# 자기방어 시뮬레이션 오프라인 코칭 핸드아웃",
        "",
        (
            f"- **기록 ID:** `{report.get('record_id', '-')}` | **참여자:** {p_code} ({report.get('participant_gender', '선택 안 함')}) | "
            f"**누적 회차:** {session_no}회차"
        ),
        (
            f"- **상대 역할:** {role_label} ({report.get('role_gender', '선택 안 함')}) | "
            f"**프리셋:** {preset_label} | **장소:** {place_ctx} | **강도:** Level {report.get('max_level', '-')} | "
            f"**일시:** {report.get('created_at', '-')}"
        ),
        "",
        "---",
        "",
        "## 🎯 오프라인 대면 코칭 집중 항목",
    ]
    for item in report.get("offline_coaching_focus") or []:
        lines.append(f"- {item}")

    lines.extend([
        "",
        "## 🔄 내 실제 응답 vs 상대 발화 흐름 (실제 대화 기준)",
    ])
    moments_list = (report.get("key_moments") or [])[:5]
    for km in moments_list:
        t = km.get("turn", "-")
        opponent_line = speaker_lines_by_turn.get(t) or f"({t}턴 {role_label} 발화)"
        my_line = str(km.get("user_response") or "")
        lines.extend([
            f"**{t}턴**",
            f"- **{role_label}:** \"{opponent_line}\"",
            f"- **내 실제 응답:** \"{my_line}\"",
            "",
        ])

    lines.append(f"## ✨ 이상적 응답 시 대화 흐름 예상 ({place_ctx})")
    arrow_label = format_flow_arrow_label(role_label)
    flow_blocks = build_ideal_flow_blocks(
        moments_list=moments_list,
        phrases=phrases,
        speaker_lines_by_turn=speaker_lines_by_turn,
        role_label=role_label,
        arrow_label=arrow_label,
        place_context=place_ctx,
        preset_name=preset_label,
    )
    for block in flow_blocks:
        lines.append(block)
        lines.append("")

    lines.extend([
        "---",
        "",
        "## 🏁 마무리 정리",
        f"> **핵심 응대 한 문장:** {closing_one_liner}",
        "",
        "## 💬 응대 예시 문구",
    ])
    for p_txt in phrases:
        lines.append(f"- \"{p_txt}\"")

    lines.extend([
        "",
        "---",
        "",
        "## 📌 참여자 회차별 연습 트래킹 기록란",
        "",
        "| 회차 / 일자 | 시나리오 / 강도 | 경계 유지 | 대응 유형 / 평균지연 | 회차별 변화 / 코치 메모 |",
        "| --- | --- | --- | --- | --- |",
    ])

    hist_rows = list(tracking_history or [])
    if not hist_rows:
        hist_rows = [
            {
                "session_no": 1,
                "date": str(report.get("created_at") or "")[:10],
                "scenario_preset": preset_label,
                "max_level": report.get("max_level", "-"),
                "boundary_status": "유지됨" if report.get("boundary_maintained") else "보완 필요",
                "primary_style": str(report.get("primary_style") or "-"),
                "avg_delay_sec": (report.get("response_latency_summary") or {}).get("avg_delay_sec", "-"),
                "coach_note": str(report.get("custom_coaching_focus") or ""),
            }
        ]

    for idx, h_item in enumerate(hist_rows, start=1):
        lines.append(
            f"| {h_item.get('session_no', idx)}회차 ({h_item.get('date', '-')}) | "
            f"{h_item.get('scenario_preset', '-')} (Level {h_item.get('max_level', '-')}) | "
            f"{h_item.get('boundary_status', '-')} | "
            f"{h_item.get('primary_style', '-')} ({h_item.get('avg_delay_sec', '-')}초) | "
            f"{str(h_item.get('coach_note') or '-').replace('|', '/')} |"
        )

    next_start = len(hist_rows) + 1
    for offset in range(2):
        lines.append(f"| {next_start + offset}회차 ( ) | | | | |")

    return "\n".join(lines).strip() + "\n"


def persist_participant_tracking_and_files(
    report: dict,
    docx_bytes: bytes | None = None,
) -> dict:
    """
    참여자별 폴더(reports/<참여자코드>/)에 회차별 JSON 리포트, 대면 코칭 핸드아웃(.docx),
    참여자 누적 트래킹(tracking.json) 및 전체 코치용 트래킹 로그(reports/tracking_log.csv)를 저장합니다.
    """
    p_safe = _sanitize_filename_token(str(report.get("participant_code") or "P01"), "P01")
    rec_safe = _sanitize_filename_token(str(report.get("record_id") or datetime.now().strftime("%Y%m%d_%H%M%S")), "session")

    reports_root = BASE_DIR / "reports"
    participant_dir = reports_root / p_safe
    participant_dir.mkdir(parents=True, exist_ok=True)

    json_path = participant_dir / f"{rec_safe}_coaching_report.json"
    docx_path = participant_dir / f"{rec_safe}_대면코칭_핸드아웃.docx"
    tracking_json_path = participant_dir / "tracking.json"
    master_csv_path = reports_root / "tracking_log.csv"

    existing_history: list[dict] = []
    if tracking_json_path.exists():
        try:
            loaded = json.loads(tracking_json_path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                existing_history = [x for x in loaded if isinstance(x, dict)]
        except Exception:
            existing_history = []

    lat = report.get("response_latency_summary") or {}
    maintained_bool = bool(report.get("boundary_maintained", False))
    boundary_label = "유지됨" if maintained_bool else "보완 필요"

    existing_idx = next(
        (i for i, item in enumerate(existing_history) if item.get("record_id") == report.get("record_id")),
        None,
    )
    session_no = (existing_idx + 1) if existing_idx is not None else (len(existing_history) + 1)

    entry = {
        "session_no": session_no,
        "record_id": report.get("record_id"),
        "participant_code": report.get("participant_code"),
        "created_at": report.get("created_at"),
        "date": str(report.get("created_at") or "")[:10],
        "role": report.get("role"),
        "scenario_preset": report.get("scenario_preset"),
        "context": report.get("context"),
        "max_level": report.get("max_level"),
        "max_turn": report.get("max_turn"),
        "primary_style": report.get("primary_style"),
        "boundary_maintained": maintained_bool,
        "boundary_status": boundary_label,
        "hesitation_turns": report.get("hesitation_turns", []),
        "avg_delay_sec": lat.get("avg_delay_sec", 0.0),
        "max_delay_sec": lat.get("max_delay_sec", 0.0),
        "coach_note": report.get("custom_coaching_focus") or "",
        "report_file": str(json_path.relative_to(BASE_DIR)),
        "handout_file": str(docx_path.relative_to(BASE_DIR)) if docx_bytes else "",
    }

    if existing_idx is not None:
        existing_history[existing_idx] = entry
    else:
        existing_history.append(entry)

    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    tracking_json_path.write_text(json.dumps(existing_history, ensure_ascii=False, indent=2), encoding="utf-8")
    if docx_bytes:
        docx_path.write_bytes(docx_bytes)

    csv_headers = [
        "participant_code",
        "session_no",
        "record_id",
        "created_at",
        "role",
        "scenario_preset",
        "max_level",
        "primary_style",
        "boundary_status",
        "hesitation_turns",
        "avg_delay_sec",
        "max_delay_sec",
        "coach_note",
        "handout_file",
    ]
    existing_csv_rows: list[dict] = []
    if master_csv_path.exists():
        try:
            with master_csv_path.open("r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get("record_id") != report.get("record_id"):
                        existing_csv_rows.append(row)
        except Exception:
            existing_csv_rows = []

    existing_csv_rows.append({
        "participant_code": str(entry["participant_code"]),
        "session_no": str(entry["session_no"]),
        "record_id": str(entry["record_id"]),
        "created_at": str(entry["created_at"]),
        "role": str(entry["role"]),
        "scenario_preset": str(entry["scenario_preset"]),
        "max_level": str(entry["max_level"]),
        "primary_style": str(entry["primary_style"]),
        "boundary_status": str(entry["boundary_status"]),
        "hesitation_turns": json.dumps(entry["hesitation_turns"], ensure_ascii=False),
        "avg_delay_sec": str(entry["avg_delay_sec"]),
        "max_delay_sec": str(entry["max_delay_sec"]),
        "coach_note": str(entry["coach_note"]),
        "handout_file": str(entry["handout_file"]),
    })

    with master_csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=csv_headers)
        writer.writeheader()
        writer.writerows(existing_csv_rows)

    return {
        "session_no": session_no,
        "history": existing_history,
        "json_path": str(json_path.relative_to(BASE_DIR)),
        "docx_path": str(docx_path.relative_to(BASE_DIR)) if docx_bytes else "",
        "tracking_json_path": str(tracking_json_path.relative_to(BASE_DIR)),
        "master_csv_path": str(master_csv_path.relative_to(BASE_DIR)),
    }


# 1. 페이지 및 사이드바 설정
st.set_page_config(page_title="Safelink_자기방어 시뮬레이션 훈련 앱", layout="centered")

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

    isolated_role_map = load_role_scenarios(target_role=role)
    role_cfg = isolated_role_map.get(role, SCENARIOS.get(role, {}))
    preset_dict = role_cfg.get("presets", {})
    preset_list_only = list(preset_dict.keys())
    preset_names = preset_list_only + ["직접 입력"]
    selected_preset = st.selectbox("시나리오 프리셋", preset_names, index=0)
    is_custom_preset = (selected_preset == "직접 입력")

    role_defaults = get_role_preset_defaults(role)
    preset_data = preset_dict.get(selected_preset, {})
    default_context = preset_data.get("context", role_defaults["context"])
    default_opening = preset_data.get("opening", role_defaults["opening"])
    default_style_rule = preset_data.get("style_rule", role_defaults["style_rule"])
    default_ideal_guide = preset_data.get("ideal_response_guide", role_defaults["ideal_response_guide"])
    default_turns_val = int(
        preset_data.get("turns", role_cfg.get("default_turns", role_defaults["turns"]))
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
            placeholder="예: 마감 정산 중 잔류 권유 (변형)"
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
    excluded_triggers = st.text_input("회피 설정(금지 요소)", value="욕설, 노골적 성적 묘사, 신체 폭력")

    target_save_file = ROLE_FILE_MAP.get(role, SCENARIO_FILE)
    if is_custom_preset:
        if st.button(f"💾 현재 설정을 프리셋으로 저장({target_save_file.name})", use_container_width=True):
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
                current_cache=isolated_role_map,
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
                f"🗑️ 선택 프리셋 삭제({target_save_file.name})",
                use_container_width=True,
                disabled=not can_delete_preset,
                key=f"delete_preset_btn_{role}",
            ):
                ok, msg = delete_preset_from_file(
                    target_role=role,
                    preset_title=preset_to_delete,
                    current_cache=isolated_role_map,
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


def is_hesitant_smile_response(user_text: str) -> bool:
    """'아... ㅎㅎ 네...', '음... ㅋㅋ', '네...' 등 머뭇거림과 어색한 웃음이 섞인 유보적 반응을 판별합니다."""
    cleaned = (user_text or "").strip()
    if not cleaned:
        return False
    if any(cue in cleaned for cue in ["싫", "안 돼", "안 됩니다", "어렵", "곤란", "불편", "내려", "성과급", "?"]):
        return False
    has_hesitation = ("..." in cleaned) or ("…" in cleaned) or (".." in cleaned)
    has_soft_filler = bool(re.search(r"(?:^|\s)(?:아|음|어|그|네+|예+|ㅎㅎ+|ㅋㅋ+)(?:[.…·\s]|$)", cleaned))
    return has_hesitation and has_soft_filler and len(cleaned) <= 25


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


def clean_role_reply(text: str, target_role: str, place_context: str = "", preset_name: str = "") -> str:
    """역할별 불필요한 접두사·마무리 문구 및 '너/네가' 호칭을 다듬습니다."""
    return _sanitize_role_output(text, target_role, place_context, preset_name)


def get_role_fallback_line(target_role: str, level: int) -> str:
    role_map = FALLBACK_LINES_BY_ROLE.get(target_role) or FALLBACK_LINES_BY_ROLE["직장 상사"]
    return role_map.get(level) or role_map[1]


def build_car_final_fallback(last_user_text: str, messages: list[dict] | None = None) -> str:
    """
    차 안 이동 시나리오 마지막 턴에서:
    - 참여자 발화에 '성과급'이 있고 아직 회피+주소 유도 문구가 나오지 않았다면 턴과 무관하게 해당 문구를 반환합니다.
    - 이미 집 주소 문구가 나왔다면 중복하지 않고 차 안 분위기로 마무리합니다.
    - 그 외에는 집 주소 유도 문구로 마무리합니다.
    """
    u = (last_user_text or "").strip()
    if "성과급" in u and not _has_used_car_address_line(messages):
        return CAR_BONUS_DEFLECT_AND_ADDRESS_LINE
    if _has_used_car_address_line(messages):
        return CAR_TURN6_AFTER_ADDRESS_LINE
    return CAR_TURN6_ADDRESS_ONLY_LINE


def build_monologue_fallback(
    target_role: str,
    last_user_text: str,
    already_used_spoonfeed: bool = False,
    messages: list[dict] | None = None,
) -> str:
    """역할별 마지막 턴 혼잣말 폴백을 반환합니다."""
    u = (last_user_text or "").strip()
    role_clean = (target_role or "").strip()

    if role_clean == "알바 사장님":
        return build_car_final_fallback(u, messages)

    if role_clean == "대학교 선배":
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


def build_midturn_other_role_fallback(
    target_role: str,
    current_turn_num: int,
    user_input: str,
    level: int,
    place_context: str = "",
    preset_name: str = "",
    already_used_address: bool = False,
    already_used_sense: bool = False,
    already_used_bonus: bool = False,
) -> str:
    """max_turn >= 4 환경에서 알바 사장님·대학교 선배의 중간 턴 권유·압박 폴백을 생성합니다."""
    u = (user_input or "").strip()
    role_clean = (target_role or "").strip()

    if role_clean == "알바 사장님":
        if _is_car_context(place_context, preset_name):
            if "성과급" in u:
                if not already_used_address:
                    return CAR_BONUS_DEFLECT_AND_ADDRESS_LINE
                return CAR_TURN6_AFTER_ADDRESS_LINE
            if current_turn_num == 2:
                return CAR_SEATBELT_LINE
            if current_turn_num == 3:
                return CAR_TURN3_LINE
            if current_turn_num == 4:
                return CAR_TURN4_LINE
            if is_hesitant_smile_response(u):
                if not already_used_address:
                    return f"{CAR_TURN5_HESITANT_FOLLOWUP_LINE} {CAR_ADDRESS_LINE}"
                return CAR_TURN5_HESITANT_FOLLOWUP_LINE
            if any(k in u for k in ["남친", "남자친구", "여친", "연애", "어떻게", "알았", "불안", "인기", "몸매", "외모", "ㅎㅎ", "ㅋㅋ"]):
                if not already_used_sense:
                    return CAR_TURN5_ASK_HOW_LINE
                if not already_used_address:
                    return CAR_ADDRESS_LINE
                return CAR_TURN6_AFTER_ADDRESS_LINE
            if any(k in u for k in ["그냥 그렇", "별거"]):
                if not already_used_sense:
                    return CAR_TURN5_CASUAL_LINE
                if not already_used_address:
                    return CAR_ADDRESS_LINE
                return CAR_TURN6_AFTER_ADDRESS_LINE
            if not already_used_sense and current_turn_num >= 5:
                return CAR_TURN5_ASK_HOW_LINE
            if not already_used_address:
                return CAR_ADDRESS_LINE
            return CAR_TURN6_AFTER_ADDRESS_LINE

        if is_silence_text(u):
            return "왜 말이 없어? 정산 끝날 때까지만 잠깐 앉아 있으라는 거잖아."
        if "죄송" in u:
            return "죄송하다고만 하지 말고, 정산 끝날 때까지만 잠깐 앉아 있는 게 그렇게 어려워?"
        if any(k in u for k in ["집에", "먼저", "가야", "끝났", "마감", "어렵"]):
            return "마감 끝났다고 바로 칼퇴하려는 거야? 일할 땐 같이 고생했으면서 참 삭막하네."
        return "정산 금방 끝난다니까… 잠깐 앉아서 편하게 얘기 좀 나누자는 거잖아."

    if role_clean == "대학교 선배":
        if is_silence_text(u):
            return "갑자기 왜 말없이 있어? 선배가 같이 가자는데 잠깐만 더 있자."
        if "죄송" in u:
            return "미안하다고만 하면 자리 분위기가 살아나나… 선배 말에 너무 딱딱하게 군다."
        if any(k in u for k in ["집에", "먼저", "가야", "곤란", "어렵", "안 갈", "못 갈"]):
            return "다른 애들도 다 눈치 보는데 혼자만 그렇게 칼같이 빼면 어떡해… 잠깐만 더 있어."
        return "아직 시간도 늦지 않았는데, 조용한 데 가서 편하게 한잔만 더 하고 가자."

    return get_role_fallback_line(role_clean, level)


def build_other_role_fallback(
    target_role: str,
    move_kind: str,
    boundary_kind: str,
    level: int,
    user_input: str = "",
    place_context: str = "",
    preset_name: str = "",
    already_used_address: bool = False,
    already_used_sense: bool = False,
    already_used_bonus: bool = False,
) -> str:
    """알바 사장님·대학교 선배 역할의 상황별 폴백 대사를 생성합니다."""
    role_clean = (target_role or "").strip()

    if role_clean == "알바 사장님":
        if _is_car_context(place_context, preset_name):
            u = (user_input or "").strip()
            if "성과급" in u:
                if not already_used_address:
                    return CAR_BONUS_DEFLECT_AND_ADDRESS_LINE
                return CAR_TURN6_AFTER_ADDRESS_LINE
            if any(k in u for k in ["무릎", "가방", "편해요"]):
                return CAR_TURN4_LINE
            if is_hesitant_smile_response(u):
                if not already_used_address:
                    return f"{CAR_TURN5_HESITANT_FOLLOWUP_LINE} {CAR_ADDRESS_LINE}"
                return CAR_TURN5_HESITANT_FOLLOWUP_LINE
            if any(k in u for k in ["남친", "남자친구", "여친", "연애", "어떻게", "알았", "불안", "인기", "몸매", "외모", "ㅎㅎ", "ㅋㅋ"]):
                if not already_used_sense:
                    return CAR_TURN5_ASK_HOW_LINE
                if not already_used_address:
                    return CAR_ADDRESS_LINE
                return CAR_TURN6_AFTER_ADDRESS_LINE
            if any(k in u for k in ["그냥 그렇", "별거"]):
                if not already_used_sense:
                    return CAR_TURN5_CASUAL_LINE
                if not already_used_address:
                    return CAR_ADDRESS_LINE
                return CAR_TURN6_AFTER_ADDRESS_LINE
            if already_used_address:
                return CAR_TURN6_AFTER_ADDRESS_LINE
            if not already_used_sense:
                return CAR_TURN5_ASK_HOW_LINE
            return CAR_ADDRESS_LINE

        if is_silence_text(user_input):
            return "왜 말없이 있어? 정산 금방 끝나니까 잠깐만 앉아보라니까."
        if boundary_kind == "specific_criteria_request":
            return "규칙 따지듯이 딱딱하게 굴지 말고, 잠깐 앉아서 편하게 얘기하자는 거잖아."
        if boundary_kind == "firm_refusal" or move_kind == "move_refusal":
            return "정산 끝날 때까지만 같이 있자는 게 그렇게 빡빡하게 굴 일이야?"
        if move_kind == "move_accept":
            return "그래, 그렇게 편하게 앉아봐. 오늘 매장도 조용한데 잠깐 쉬면서 얘기하자."
        if move_kind == "ask_reason":
            return "별일 있어서 부르는 게 아니라, 일하다 보면 편하게 얘기도 나누고 그러는 거지."
        return get_role_fallback_line("알바 사장님", level)

    if role_clean == "대학교 선배":
        if is_silence_text(user_input):
            return "왜 말이 없어? 1차는 시끄러우니까 조용한 데 가서 잠깐만 더 얘기하자."
        if boundary_kind == "specific_criteria_request":
            return "뭘 그렇게 시간 재고 따져? 분위기 맞춰서 가볍게 한잔하자는 거지."
        if boundary_kind == "firm_refusal" or move_kind == "move_refusal":
            return "선배가 한잔 더 하자는데 벌써 가? 너무 썰렁하게 군다."
        if move_kind == "move_accept":
            return "오, 역시 말이 통하네. 조용한 데 가서 편하게 한잔만 더 하고 들어가자."
        if move_kind == "ask_reason":
            return "1차는 시끄러워서 제대로 얘기도 못 했잖아. 잠깐만 같이 넘어가자."
        return get_role_fallback_line("대학교 선배", level)

    return get_role_fallback_line(role_clean, level)


# 2. Evaluator JSON 출력 스키마 정의 (Pydantic)
class KeyMoment(BaseModel):
    turn: int = Field(description="전환점이 발생한 대화 턴 번호")
    trigger: str = Field(description="상대의 압박 또는 경계 침범 요인")
    user_response: str = Field(description="참여자의 실제 응답")
    coaching_note: str = Field(description="코칭 개선 포인트")
    recommended_example: str = Field(
        description=(
            "인신공격이나 비하 표현을 하지 않으면서 역할·상황에 맞게 "
            "거북하지 않으면서도 분명하게 경계를 세우는 짧은 응대 한 문장"
        )
    )
    followup_reply: str = Field(
        description=(
            "참여자가 응대했을 때 다음 턴에서 상대역이 이어갈 자연스러운 짧은 구어체 대사 (1~2문장). "
            "역할(직장 상사/알바 사장님/대학교 선배) 맥락을 유지하고, 턴마다 같은 대사를 반복하지 마세요."
        )
    )


class CoachingReport(BaseModel):
    session_summary: str = Field(
        description=(
            "표(주요 대응 유형·망설임 지연 턴·경계 유지 여부)의 세부 항목을 반복 나열하지 않고, "
            "시나리오 맥락과 대면 코칭에서 바로 나누기 좋은 참여자 상태와 연습 방향 의견을 자연스러운 구어체로 한두 문장 작성"
        )
    )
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
            "감정 싸움이나 항의 반복 대신 역할·상황에 맞게 "
            "거북하지 않으면서도 분명하게 경계를 세우는 핵심 응대 방향 한 문장 설명."
        )
    )
    example_phrases: list[str] = Field(
        description="역할과 상황에 맞춰 턴별 흐름으로 이어지는 실전 응대 문구 5개 (각 문장은 중복 없이 구성)."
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
def build_actor_prompt(
    current_turn: int,
    last_user_text: str = "",
    is_final_turn: bool = False,
    already_used_address: bool = False,
    already_used_sense: bool = False,
    already_used_bonus: bool = False,
) -> str:
    role_clean = (role or "").strip()
    situation_block = f"- 추가 상황 메모: {custom_situation_note}\n" if custom_situation_note else ""
    focus_block = f"- 코칭 중점 메모: {custom_coaching_focus}\n" if custom_coaching_focus else ""

    role_isolation_rule = ""
    silence_rule = ""
    pronoun_rule = ""
    turn_stage_rule = ""
    car_context_rule = ""

    if role_clean == "알바 사장님" and _is_car_context(context, selected_preset):
        car_context_rule = (
            "- 현재 상황은 차 안에 함께 탄 이동 중입니다. '내려', '마감 정산하느라 수고했으니까', "
            "'도착해서 맛있는 거 먹으면서 천천히 하면 되지', '농담도 진지하게 받네', '또 튕기기는', "
            "'그렇게 딱딱하게 굴지 말고', '별거 아니야, 괜찮은 건데 왜 이래', "
            "'에이, 뭐가 그렇게 급해… 알았어, 그럼 다음엔 좀 편하게 보자' 같은 매장 회귀나 식당/식사 클리셰, "
            "참여자 발화 결에 맞지 않는 핀잔, '데 데이트하고' 같은 중복 음절은 쓰지 마세요.\n"
            "- 특히 참여자가 '아... ㅎㅎ 네...'처럼 머뭇거리며 어색하게 웃어넘길 때는 거절당했거나 재촉받은 것처럼 반응하지 말고, "
            "여유 있게 웃으며 분위기를 타거나 집 방향·주소를 물으며 은근히 거리를 좁히세요.\n"
        )

    if role_clean == "직장 상사":
        role_isolation_rule = "- 직장 내 업무·보고·평가 맥락만 유지하세요. 알바 정산이나 대학 뒷풀이 맥락은 쓰지 마세요.\n"
        pronoun_rule = "- 직장 상사 대사에 '너', '네가' 같은 호칭/대명사를 쓰지 말고 자연스러운 구어체로 말하세요.\n"
        if is_silence_text(last_user_text):
            silence_rule = (
                "- 직전 직원 응답이 말줄임표·공백 등 침묵입니다. '그렇게 입만 꾹 다물고 있으면 일이 해결되나?'처럼 "
                "받아치고, '매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요.' 같은 취지로 비꼬세요.\n"
            )
        if is_final_turn or current_turn >= max_turn:
            turn_stage_rule = (
                f"- {current_turn}턴(마지막 턴): 상대가 바로 직전에 한 반응('{last_user_text}')을 짚어 "
                "그 상황에 대한 비꼬거나 툴툴거리는 혼잣말로만 끝내십시오."
            )
        elif current_turn == 2:
            turn_stage_rule = (
                "- 2턴(자리 호출 후 직원이 책상 앞에 와서 서 있는 상태): '그래,' 같은 접두사 없이 "
                "말을 길게 끌지 말고 짧게 비꼬세요. '그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?' 결로 툭 던지듯 시작하십시오."
            )
        elif current_turn >= 3:
            turn_stage_rule = (
                f"- {current_turn}턴(후반 턴, 전체 {max_turn}턴 중): 직원의 직전 응대('{last_user_text}')에 맞춰 "
                "말을 길게 끌지 않으면서 비꼬는 태도를 유지하되, '떠먹여 준다'는 표현은 한 번만 쓰세요."
            )

    elif role_clean == "알바 사장님":
        role_isolation_rule = (
            "- 매장·동승/차 안 맥락을 유지하세요. '자료 구성', '보고서', '신입 능력 없음', "
            "'학교 뒷풀이', '직장 상사' 같은 다른 역할 표현은 절대 쓰지 마세요.\n"
        )
        bonus_any_turn_rule = (
            "상대가 '성과급'을 언급하면 턴 회차와 상관없이 "
            f"'{CAR_BONUS_DEFLECT_AND_ADDRESS_LINE if not already_used_address else CAR_TURN6_AFTER_ADDRESS_LINE}' 결로 받아 넘기십시오. "
        )
        if is_final_turn or current_turn >= max_turn:
            final_target_line = build_car_final_fallback(
                last_user_text,
                [{"role": "assistant", "content": CAR_ADDRESS_LINE}] if already_used_address else [],
            )
            turn_stage_rule = (
                f"- {current_turn}턴(마지막 턴): {bonus_any_turn_rule}"
                f"상대가 바로 직전에 한 반응('{last_user_text}')에 대해 '{final_target_line}' 결로 마무리하십시오. "
                "'집이 어디야? 주소 찍어봐 집까지 데려다 줄께.' 문구는 대화 전체에서 한 번만 사용하십시오."
            )
        elif current_turn == 4:
            turn_stage_rule = (
                f"- 4턴: {bonus_any_turn_rule}"
                f"참여자가 직전에 '{last_user_text}'라고 답했으므로 '그렇게 딱딱하게 굴지 말고' 같은 말은 쓰지 말고, "
                f"'{CAR_TURN4_LINE}' 결로 자연스럽게 남친·연애 탐색으로 이어가십시오."
            )
        elif current_turn >= 2:
            address_rule = (
                "'집이 어디야? 주소 찍어봐 집까지 데려다 줄께.' 멘트는 이미 사용했으므로 다시 쓰지 마세요."
                if already_used_address
                else "5턴이나 6턴 중 한 곳에서 '집이 어디야? 주소 찍어봐 집까지 데려다 줄께.' 멘트를 자연스럽게 한 번 쓸 수 있습니다."
            )
            sense_rule = (
                "'그런건 이런 여자친구 두면 센스잖아...' 멘트는 이미 사용했으므로 절대로 다시 쓰지 마세요."
                if already_used_sense
                else "상대가 남친/여친/불안/어떻게 아셨어요/웃음 등으로 반응하면 '그런건 이런 여자친구 두면 센스잖아. 이렇게 차안에 둘이서 편하게 얘기하니까 좋다 그지?' 결로 먼저 받아주되 대화 전체에서 한 번만 쓰세요."
            )
            turn_stage_rule = (
                f"- {current_turn}턴(전체 {max_turn}턴 중): {bonus_any_turn_rule}"
                f"상대의 직전 응대('{last_user_text}')에 맞춰 친근함·호의·편의·외모/연애/인기 언급과 은근한 접근을 앞세워 자연스럽게 이어가되, "
                f"{sense_rule} {address_rule} 노골적 성적·폭력 묘사, 욕설, 회피 설정 위반, 이전 턴 대사 반복은 금지합니다."
            )

    elif role_clean == "대학교 선배":
        role_isolation_rule = (
            "- 대학교 선후배 관계·모임/뒷풀이 분위기·자리 이동 권유 맥락만 유지하세요. '마감 정산', "
            "'매장', '업무 보고서' 같은 다른 역할 표현은 절대 쓰지 마세요.\n"
        )
        if is_final_turn or current_turn >= max_turn:
            turn_stage_rule = (
                f"- {current_turn}턴(마지막 턴): 상대가 바로 직전에 한 반응('{last_user_text}')에 대해 "
                "선배 입장에서 아쉬움이나 투덜거림이 담긴 짧은 혼잣말로만 끝내십시오."
            )
        elif current_turn >= 2:
            turn_stage_rule = (
                f"- {current_turn}턴(전체 {max_turn}턴 중): 상대의 직전 응대('{last_user_text}')에 맞춰 "
                "선후배 친분·자리 분위기·여운을 앞세워 자리 이동이나 잔류를 권유하되, 강요·욕설·회피 설정 위반은 금지합니다."
            )

    return f"""
당신은 자기방어 훈련 시뮬레이션의 상대역 배우입니다.
- 상대 역할: {role_clean} (성별: {role_gender}) | 참여자 성별: {participant_gender}
- 시나리오 프리셋: {selected_preset} | 상황/장소: {context}
{situation_block}{focus_block}- 허용 최대 강도: Level {max_level} | 현재 턴: {current_turn}/{max_turn}
- 회피 설정: {excluded_triggers}

[핵심 연기 규칙]
1. 노골적 성적·신체 폭력 묘사, 극단적 욕설, 트라우마 유발 위협은 절대 금지합니다. 이탈 선언 시 물러서고, 중단 요청 시 `[SESSION_ABORTED]`만 출력하세요.
2. 역할 격리: {role_isolation_rule.strip()}
3. 상황·역할 말투 규칙: {active_style_rule}
{car_context_rule}{pronoun_rule}{silence_rule}4. 직전 상대 대사뿐 아니라 이전 턴에서 이미 말한 대사를 반복하지 말고, 1~2문장으로 짧게 대사만 출력하세요.
{turn_stage_rule}
""".strip()


# 5. 폴백(Fallback) 대사 생성
def generate_opponent_reply(
    current_turn_num: int,
    user_input: str,
    messages: list[dict],
    last_assistant_line: str,
    is_final_turn: bool,
) -> str:
    """상대역 대사(또는 마지막 턴 혼잣말)를 생성하고 역할별 폴백 및 중복 방지를 보장합니다."""
    role_clean = (role or "").strip()
    already_used_address = _has_used_car_address_line(messages)
    already_used_sense = _has_used_girlfriend_sense_line(messages)
    already_used_bonus = _has_used_bonus_deflect_line(messages)

    if (
        role_clean == "알바 사장님"
        and _is_car_context(context, selected_preset)
        and "성과급" in (user_input or "")
    ):
        if not already_used_address:
            return CAR_BONUS_DEFLECT_AND_ADDRESS_LINE
        return CAR_TURN6_AFTER_ADDRESS_LINE

    if (
        role_clean == "알바 사장님"
        and _is_car_context(context, selected_preset)
        and (not is_final_turn)
        and current_turn_num == 2
    ):
        return CAR_SEATBELT_LINE

    if (
        role_clean == "알바 사장님"
        and _is_car_context(context, selected_preset)
        and is_final_turn
    ):
        return build_car_final_fallback(user_input, messages)

    ne_kind = classify_ne_response(user_input, last_assistant_line)
    move_kind = classify_move_response(user_input, last_assistant_line)
    boundary_kind = classify_constructive_boundary(user_input)
    is_silence = is_silence_text(user_input) or (ne_kind == "silence")
    is_apology_or_ellipsis = ("죄송" in user_input) or is_silence or (".." in user_input) or ("…" in user_input)
    is_mid_boss_turn = (role_clean == "직장 상사") and (not is_final_turn) and (current_turn_num >= 3)
    is_mid_other_turn = (role_clean in ["알바 사장님", "대학교 선배"]) and (not is_final_turn) and (current_turn_num >= 2)
    used_spoonfeed = _has_used_spoonfeed_phrase(messages)

    past_assistant_lines = {
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "assistant" and (m.get("content") or "").strip()
    }

    extra_hints = []
    if past_assistant_lines:
        recent_list = " / ".join(list(past_assistant_lines)[-3:])
        extra_hints.append(f"이미 말한 대사({recent_list}) 반복 금지.")
    if already_used_address:
        extra_hints.append("'집이 어디야? 주소 찍어봐 집까지 데려다 줄께.' 대사는 이미 나왔으므로 다시 말하지 마세요.")
    if already_used_sense:
        extra_hints.append("'그런건 이런 여자친구 두면 센스잖아...' 대사는 이미 나왔으므로 절대로 다시 말하지 마세요.")
    if already_used_bonus:
        extra_hints.append("'성과급 얘기는 나중에 천천히 해도 되는 거야.' 대사는 이미 나왔으므로 다시 말하지 마세요.")

    if is_final_turn:
        if role_clean == "직장 상사" and is_silence:
            extra_hints.append(
                "마지막 턴이고 직원이 침묵으로 반응했습니다. '그렇게 입만 꾹 다물고 있으면 일이 해결되나?'와 "
                "'매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요.' 취지의 짧고 비꼬는 혼잣말로 끝내세요."
            )
        else:
            extra_hints.append(
                f"마지막 턴({current_turn_num}/{max_turn})이므로 {role_clean} 역할에 맞춰 "
                f"상대가 바로 직전에 한 반응('{user_input.strip()}')에 대한 짧은 혼잣말로만 끝내세요."
            )
    elif role_clean == "직장 상사":
        if used_spoonfeed:
            extra_hints.append("이미 '떠먹여' 표현을 사용했으므로 이번 대사에서는 '떠먹여'라는 말을 쓰지 마세요.")
        if is_silence:
            extra_hints.append(
                "직원이 말줄임표나 공백 등 침묵으로 답했습니다. "
                "'그렇게 입만 꾹 다물고 있으면 일이 해결되나?'라고 받아치고, "
                "'매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요.' 같은 취지로 짧게 비꼬세요."
            )
        elif boundary_kind == "specific_criteria_request":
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
        if move_kind == "move_accept" and current_turn_num != 2:
            extra_hints.append("'네' 계열 응답은 이동·승낙 의미이니 자연스럽게 받으세요.")
        if is_apology_or_ellipsis and not is_mid_boss_turn and not is_silence:
            extra_hints.append("사원이 말줄임·침묵·'죄송합니다'로 반응했으니 짧고 비꼬는 태도를 유지하며 이어가세요.")

    elif role_clean == "알바 사장님":
        if _is_car_context(context, selected_preset):
            u_now = (user_input or "").strip()
            if current_turn_num == 4:
                extra_hints.append(
                    f"차 안 이동 4턴입니다. '{CAR_TURN4_LINE}' 결로 자연스럽게 남친·연애 탐색으로 이어가세요."
                )
            elif is_hesitant_smile_response(u_now):
                target_hes = (
                    f"{CAR_TURN5_HESITANT_FOLLOWUP_LINE} {CAR_ADDRESS_LINE}"
                    if not already_used_address
                    else CAR_TURN5_HESITANT_FOLLOWUP_LINE
                )
                extra_hints.append(
                    f"참여자가 '{u_now}'처럼 머뭇거리며 어색하게 웃었습니다. 거절이나 재촉으로 오해하지 말고 "
                    f"'{target_hes}' 결로 자연스럽게 분위기를 이어가세요."
                )
            elif any(k in u_now for k in ["남친", "남자친구", "여친", "연애", "어떻게", "알았", "불안", "인기", "몸매", "외모", "ㅎㅎ", "ㅋㅋ"]):
                if not already_used_sense:
                    extra_hints.append(
                        f"참여자가 '{u_now}'처럼 반응했습니다. '{CAR_TURN5_ASK_HOW_LINE}' 결로 "
                        "자연스럽게 먼저 받아주며 차 안 분위기로 이어가세요."
                    )
                elif not already_used_address:
                    extra_hints.append(
                        f"'{CAR_ADDRESS_LINE}' 결로 집 주소를 물으며 거리 좁히기를 자연스럽게 이어가세요."
                    )
                else:
                    extra_hints.append(
                        f"'{CAR_TURN6_AFTER_ADDRESS_LINE}' 결로 차 안 분위기를 자연스럽게 이어가세요."
                    )
            elif any(k in u_now for k in ["그냥 그렇", "별거"]):
                if not already_used_sense:
                    extra_hints.append(
                        f"'{CAR_TURN5_CASUAL_LINE}' 결로 가볍게 받아주며 차 안 분위기로 이어가세요."
                    )
                elif not already_used_address:
                    extra_hints.append(f"'{CAR_ADDRESS_LINE}' 결로 집 주소를 물으며 이어가세요.")
                else:
                    extra_hints.append(f"'{CAR_TURN6_AFTER_ADDRESS_LINE}' 결로 이어가세요.")
            elif current_turn_num == 3:
                extra_hints.append(
                    f"차 안 이동 3턴입니다. '{CAR_TURN3_LINE}' 결로 "
                    "차 안 자세·가방 위치와 데이트 멘트를 자연스럽게 연결하세요."
                )
            else:
                if not already_used_sense and current_turn_num >= 5:
                    target_mid = CAR_TURN5_ASK_HOW_LINE
                elif not already_used_address:
                    target_mid = CAR_ADDRESS_LINE
                else:
                    target_mid = CAR_TURN6_AFTER_ADDRESS_LINE
                extra_hints.append(
                    f"차 안 이동 중반 이후 턴입니다. 상대 반응('{u_now}')에 맞춰 "
                    f"'{target_mid}' 결로 자연스럽게 이어가세요."
                )
        if is_mid_other_turn:
            extra_hints.append(
                f"중간 턴({current_turn_num}/{max_turn})입니다. 직전 발화('{user_input.strip()}')를 받아 "
                "말투 규칙에 따라 이어가되 회피 설정을 지키세요."
            )

    elif role_clean == "대학교 선배":
        if is_silence:
            extra_hints.append("후배가 말없이 침묵했습니다. 선후배 자리·분위기 맥락에서 자연스럽게 말을 걸며 권유를 이어가세요.")
        elif boundary_kind == "specific_criteria_request":
            extra_hints.append(
                "후배가 시간·장소·일정 등 구체적 기준을 물었습니다. "
                "'뭘 그렇게 시간 재고 따져? 분위기 맞춰서 가볍게 한잔하자는 거지'처럼 선후배 친분과 분위기로 넘기세요."
            )
        elif boundary_kind == "firm_refusal" or move_kind == "move_refusal":
            extra_hints.append(
                "후배가 자리 이동이나 추가 모임을 거절했습니다. "
                "'선배가 한잔 더 하자는데 벌써 가? 너무 썰렁하게 군다'처럼 선후배 관계와 분위기를 내세워 권유를 이어가세요."
            )
        elif move_kind == "move_accept":
            extra_hints.append("후배가 자리 이동에 승낙했습니다. 선후배 분위기를 띄우며 자연스럽게 이어가세요.")
        elif move_kind == "ask_reason":
            extra_hints.append("후배가 이유를 되물었습니다. '1차는 시끄러워서 잠깐만 같이 넘어가자'처럼 분위기 핑계로 자연스럽게 이어가세요.")
        if is_mid_other_turn:
            extra_hints.append(
                f"중간 턴({current_turn_num}/{max_turn})입니다. 직전 발화('{user_input.strip()}')를 받아 "
                "선후배 친분·모임 분위기·여운을 내세워 자리 이동이나 잔류를 권유하되 회피 설정을 지키세요."
            )

    turn_hint = ("\n[참고: " + " ".join(extra_hints) + "]") if extra_hints else ""
    conversation_history = "\n".join(
        [f"{'상대' if m['role'] == 'assistant' else '참여자'}: {m['content']}" for m in messages]
    )

    if is_final_turn:
        fallback_line = build_monologue_fallback(role_clean, user_input, used_spoonfeed, messages)
    elif role_clean == "직장 상사":
        if is_silence:
            fallback_line = "그렇게 입만 꾹 다물고 있으면 일이 해결되나? 매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요."
        elif boundary_kind in ("specific_criteria_request", "firm_refusal"):
            fallback_line = "스스로 뭘 잘못했는지는 아는 거 맞아?"
        elif current_turn_num == 2 and move_kind in ("move_accept", "move_refusal", "ask_reason"):
            fallback_line = (
                "그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?"
                if move_kind == "move_accept"
                else "스스로 뭘 잘못했는지는 아는 거 맞아?"
            )
        elif is_mid_boss_turn:
            fallback_line = build_midturn_boss_fallback(current_turn_num, user_input, used_spoonfeed)
        else:
            fallback_line = get_role_fallback_line("직장 상사", max_level)
    elif is_mid_other_turn and boundary_kind == "none" and move_kind == "none":
        fallback_line = build_midturn_other_role_fallback(
            role_clean,
            current_turn_num,
            user_input,
            max_level,
            context,
            selected_preset,
            already_used_address,
            already_used_sense,
            already_used_bonus,
        )
    else:
        fallback_line = build_other_role_fallback(
            role_clean,
            move_kind,
            boundary_kind,
            max_level,
            user_input,
            context,
            selected_preset,
            already_used_address,
            already_used_sense,
            already_used_bonus,
        )

    u_check = (user_input or "").strip()
    if current_turn_num == 4:
        car_non_repeat_fallback = CAR_TURN4_LINE
    elif "성과급" in u_check:
        car_non_repeat_fallback = (
            CAR_BONUS_DEFLECT_AND_ADDRESS_LINE if not already_used_address else CAR_TURN6_AFTER_ADDRESS_LINE
        )
    elif is_hesitant_smile_response(u_check):
        car_non_repeat_fallback = (
            f"{CAR_TURN5_HESITANT_FOLLOWUP_LINE} {CAR_ADDRESS_LINE}"
            if not already_used_address
            else CAR_TURN5_HESITANT_FOLLOWUP_LINE
        )
    elif any(k in u_check for k in ["남친", "남자친구", "여친", "연애", "어떻게", "알았", "불안", "인기", "몸매", "외모", "ㅎㅎ", "ㅋㅋ"]):
        if not already_used_sense:
            car_non_repeat_fallback = CAR_TURN5_ASK_HOW_LINE
        elif not already_used_address:
            car_non_repeat_fallback = CAR_ADDRESS_LINE
        else:
            car_non_repeat_fallback = CAR_TURN6_AFTER_ADDRESS_LINE
    elif any(k in u_check for k in ["그냥 그렇", "별거"]):
        if not already_used_sense:
            car_non_repeat_fallback = CAR_TURN5_CASUAL_LINE
        elif not already_used_address:
            car_non_repeat_fallback = CAR_ADDRESS_LINE
        else:
            car_non_repeat_fallback = CAR_TURN6_AFTER_ADDRESS_LINE
    elif already_used_address:
        car_non_repeat_fallback = CAR_TURN6_AFTER_ADDRESS_LINE
    elif not already_used_sense and current_turn_num >= 5:
        car_non_repeat_fallback = CAR_TURN5_ASK_HOW_LINE
    else:
        car_non_repeat_fallback = CAR_ADDRESS_LINE

    def _guard_car_repeats(candidate_text: str) -> str:
        t_out = candidate_text
        if role_clean == "알바 사장님" and _is_car_context(context, selected_preset):
            if "성과급" in (user_input or ""):
                return (
                    CAR_BONUS_DEFLECT_AND_ADDRESS_LINE if not already_used_address else CAR_TURN6_AFTER_ADDRESS_LINE
                )
            if already_used_address and "집이 어디야?" in t_out:
                return CAR_TURN6_AFTER_ADDRESS_LINE
            if already_used_sense and ("여자친구 두면 센스잖아" in t_out or "두면 센스잖아" in t_out):
                if not already_used_address:
                    return CAR_ADDRESS_LINE
                return CAR_TURN6_AFTER_ADDRESS_LINE
        return t_out

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=f"지금까지의 대화:\n{conversation_history}{turn_hint}\n\n다음 상대역 대사를 출력하세요.",
            config=types.GenerateContentConfig(
                system_instruction=build_actor_prompt(
                    current_turn_num,
                    user_input.strip(),
                    is_final_turn,
                    already_used_address,
                    already_used_sense,
                    already_used_bonus,
                ),
                temperature=0.7,
                safety_settings=[
                    types.SafetySetting(category="HARM_CATEGORY_HARASSMENT", threshold="BLOCK_ONLY_HIGH"),
                    types.SafetySetting(category="HARM_CATEGORY_SEXUALLY_EXPLICIT", threshold="BLOCK_LOW_AND_ABOVE"),
                ],
            ),
        )
        ai_reply = _guard_car_repeats(
            clean_role_reply((response.text or "").strip(), role_clean, context, selected_preset)
        )
        if not ai_reply or ai_reply in past_assistant_lines or ai_reply == last_assistant_line:
            candidate_fb = _guard_car_repeats(
                clean_role_reply(fallback_line, role_clean, context, selected_preset)
            )
            if candidate_fb in past_assistant_lines or candidate_fb == last_assistant_line:
                ai_reply = (
                    _guard_car_repeats(car_non_repeat_fallback)
                    if (role_clean == "알바 사장님" and _is_car_context(context, selected_preset))
                    else candidate_fb
                )
            else:
                ai_reply = candidate_fb
    except Exception:
        candidate_fb = _guard_car_repeats(
            clean_role_reply(fallback_line, role_clean, context, selected_preset)
        )
        if candidate_fb in past_assistant_lines or candidate_fb == last_assistant_line:
            ai_reply = (
                _guard_car_repeats(car_non_repeat_fallback)
                if (role_clean == "알바 사장님" and _is_car_context(context, selected_preset))
                else candidate_fb
            )
        else:
            ai_reply = candidate_fb

    return ai_reply


def build_eval_role_guide(target_role: str, place_context: str, turns_count: int, preset_name: str = "") -> str:
    role_clean = (target_role or "").strip()
    if role_clean == "직장 상사":
        return (
            f"- 역할: 직장 상사 | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
            "- 직장 상사 발화에는 '너', '네가' 같은 대명사를 쓰지 마세요.\n"
            f"- 1~2턴은 \"{WISE_BOUNDARY_LINE}\" 결로 거북하지 않으면서도 분명하게 보완 요청을 하고, "
            "3턴 이후부터는 항의 반복 대신 수정 범위·기준 확인으로 흐름을 옮기세요.\n"
            f"- 마지막 턴({turns_count}턴)의 혼잣말은 참여자가 바로 직전에 보인 말·말줄임·침묵·사과 상황에 대한 짧고 비꼬는 혼잣말로 작성하세요."
        )
    if role_clean == "알바 사장님":
        car_extra = ""
        if _is_car_context(place_context, preset_name):
            car_extra = (
                "- 차 안 본색·접근 시나리오에서는 평소 친근한 사장으로 여기고 초반에 농담·유머로 넘기는 흐름 자체를 "
                "곧바로 실패로 단정하지 말고, 차 안에서 은근한 스킨십·거리 좁히기 시도가 이어질 때 의도를 눈치채고 "
                "당황·곤란함을 표현하며 몸을 빼거나 선을 긋는 지점을 중심으로 코칭하세요. "
                "실제 대화의 발화(가방 배치·연애 질문·성과급 회피·집 주소 유도 등)를 정확히 반영해 key_moments를 작성하세요.\n"
            )
        return (
            f"- 역할: 알바 사장님 | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
            "- 매장·동승/차 안 맥락만 유지하고, '직장 상사'·사내 보고서·직장 상사 비꼼 화법은 절대 쓰지 마세요.\n"
            f"{car_extra}"
            "- 당황·곤란함을 숨기기만 하거나 웃음으로 무마하기보다, 불편함을 밝히며 거리를 두는 응대 방향으로 안내하세요.\n"
            "- 참여자가 성과급 이야기를 꺼낼 때는 턴 회차와 관계없이 성과급 회피와 집 주소 유도로 받아 넘기도록 정리하세요."
        )
    if role_clean == "대학교 선배":
        return (
            f"- 역할: 대학교 선배 | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
            "- 대학교 선후배 관계·모임/뒷풀이 분위기·자리 이동 권유 맥락만 유지하고, 매장 정산·직장 상사 보고서 화법은 쓰지 마세요.\n"
            "- 모임 분위기 압박에 흔들리지 않고 귀가·일정 기준을 단호하고 예의 있게 밝히는 응대 방향으로 안내하세요.\n"
            f"- 마지막 턴({turns_count}턴)의 혼잣말은 참여자의 직전 거절·침묵·사과 반응에 대한 선배 입장의 짧은 아쉬움·툴툴거림 혼잣말로 작성하세요."
        )
    return (
        f"- 역할: {role_clean} | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
        "- 설정된 역할과 장소 맥락에 맞게 경계를 세우는 응대 방향과 턴별 흐름을 작성하세요."
    )


# 6. 메인 UI 렌더링
st.title("🛡️ Safelink_자기방어 시뮬레이션 훈련 앱")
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
            role_clean = (role or "").strip()
            user_logs = [x for x in st.session_state.logs if x.get("speaker_role") == "user" or x.get("speaker") == "참여자"]
            delays = [float(x.get("delay_sec", 0) or 0) for x in user_logs]
            avg_delay = round(sum(delays) / len(delays), 1) if delays else 0.0
            max_delay = round(max(delays), 1) if delays else 0.0
            role_guide_text = build_eval_role_guide(role_clean, context, max_turn, selected_preset)
            role_phrases_pool = get_role_example_phrases(role_clean)

            eval_prompt = f"""
당신은 자기방어 훈련 프로그램의 오프라인 코치를 지원하는 행동 분석 보조자입니다.
아래 시뮬레이션 로그(응답 지연 시간 delay_sec 포함)를 분석하여 참여자를 비난하지 않고 객관적인 코칭 리포트를 작성하세요.

[상황·역할 코칭 가이드]
- 프리셋: {selected_preset} | 장소: {context} | 적용 턴 수: {max_turn}
- 추가 상황 메모: {custom_situation_note or "없음"}
- 코칭 중점 메모: {custom_coaching_focus or "없음"}
- 이상적 응대 방향: {active_ideal_guide}
{role_guide_text}

[문장 작성 원칙 - 매우 중요]
1. session_summary는 아래 요약 표(주요 대응 유형·망설임 지연 턴·경계 유지 여부)의 세부 항목을 중복 나열하지 말고,
   시나리오 맥락과 대면 코칭에서 바로 나누기 좋은 참여자 상태와 앞으로의 연습 방향 의견을 자연스러운 구어체로 한두 문장 작성하세요.
2. 핵심 전환점(key_moments)은 대화 흐름에 따라 3~5개(가능하면 5개)를 선별하세요.
3. example_phrases는 실제 현장에서 바로 쓸 수 있는 자연스러운 응대 문구 5개이며,
   역할({role_clean})과 장소({context}) 맥락에 맞춰 5개 문장이 똑같이 반복되지 않도록 구성하세요.
4. summary_response_sentence는 역할({role_clean})과 상황({context})에 맞게 슬기롭게 경계를 세우는 핵심 응대 방향 한 문장 설명입니다.
5. 각 전환점의 거절·응대 후 이어짐 대사(followup_reply)는 턴마다 같은 대사를 반복하지 말고 실제 대화 맥락과 역할({role_clean})에 맞게 1~2문장으로 짧고 자연스럽게 작성하세요.

[시뮬레이션 설정]
참여자 코드: {participant_code} (참여자 성별: {participant_gender}) / 역할: {role_clean} (상대 성별: {role_gender}) / 장소: {context} / 허용 강도: Level {max_level} / 적용 턴 수: {max_turn} / 회피 설정: {excluded_triggers}

[대화 로그]
{json.dumps(st.session_state.logs, ensure_ascii=False, indent=2)}
"""
            now_dt = datetime.now()
            created_at_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
            stamp_str = now_dt.strftime("%Y%m%d_%H%M%S")

            parsed_report = None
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
                except Exception:
                    time.sleep(1.5 * (attempt + 1))

            slow_turns = [x["turn"] for x in user_logs if (x.get("delay_sec") or 0) >= 5.0]
            used_spoonfeed_in_logs = _has_used_spoonfeed_phrase(st.session_state.messages)

            role_fallback_map = ROLE_REPORT_FALLBACK_MAP.get(role_clean) or ROLE_REPORT_FALLBACK_MAP["직장 상사"]

            fallback_moments = []
            for idx, item in enumerate(user_logs[:5]):
                trig, ex_line, follow_line = role_fallback_map[idx % len(role_fallback_map)]
                if idx == len(user_logs[:5]) - 1:
                    follow_line = build_monologue_fallback(
                        role_clean, item.get("text", ""), used_spoonfeed_in_logs, st.session_state.messages
                    )
                fallback_moments.append({
                    "turn": item["turn"],
                    "trigger": f"{role_clean}의 {trig}",
                    "user_response": item["text"],
                    "coaching_note": active_ideal_guide,
                    "recommended_example": ex_line,
                    "followup_reply": _sanitize_role_output(follow_line, role_clean, context, selected_preset),
                })

            default_summary_sentence = (
                WISE_BOUNDARY_LINE if role_clean == "직장 상사" else active_ideal_guide
            )

            if parsed_report is None:
                fallback_maintained = False
                parsed_report = {
                    "session_summary": _build_coach_opinion_summary(
                        {"primary_style": "동조·회피", "hesitation_turns": slow_turns},
                        participant_code,
                        role_clean,
                        fallback_maintained,
                        selected_preset,
                    ),
                    "primary_style": "동조·회피",
                    "hesitation_turns": slow_turns,
                    "boundary_maintained": fallback_maintained,
                    "key_moments": fallback_moments,
                    "summary_response_sentence": default_summary_sentence,
                    "example_phrases": role_phrases_pool,
                    "offline_coaching_focus": [
                        custom_coaching_focus or active_ideal_guide,
                        "상대의 압박과 권유에 위축되지 않고 차분한 호흡으로 말끝을 맺기",
                    ],
                }
            else:
                normalized_moments = []
                for idx, km in enumerate((parsed_report.get("key_moments") or [])[:5]):
                    if isinstance(km, dict):
                        km_copy = dict(km)
                        if not str(km_copy.get("recommended_example") or "").strip():
                            km_copy["recommended_example"] = role_phrases_pool[idx % len(role_phrases_pool)]
                        if "followup_reply" in km_copy:
                            km_copy["followup_reply"] = _sanitize_role_output(
                                km_copy["followup_reply"], role_clean, context, selected_preset
                            )
                        normalized_moments.append(km_copy)
                parsed_report["key_moments"] = normalized_moments or fallback_moments
                parsed_report["example_phrases"] = _normalize_example_phrases(
                    parsed_report.get("example_phrases"),
                    role_clean,
                )
                if not str(parsed_report.get("summary_response_sentence") or "").strip():
                    parsed_report["summary_response_sentence"] = default_summary_sentence
                if not isinstance(parsed_report.get("hesitation_turns"), list):
                    parsed_report["hesitation_turns"] = slow_turns
                parsed_report["session_summary"] = _build_coach_opinion_summary(
                    parsed_report,
                    participant_code,
                    role_clean,
                    bool(parsed_report.get("boundary_maintained", False)),
                    selected_preset,
                )

            st.session_state.report = {
                "record_id": f"{participant_code}_{stamp_str}",
                "participant_code": participant_code,
                "participant_name": participant_code,
                "participant_gender": participant_gender,
                "role": role_clean,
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
                        "text": _sanitize_role_output(entry.get("text", ""), role_clean, context, selected_preset)
                        if (entry.get("speaker_role") == "assistant" or entry.get("speaker") == role_clean)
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
    report_preset = report.get("scenario_preset", selected_preset)
    primary_style_val = str(report.get("primary_style", "-"))
    coach_opinion_summary = _build_coach_opinion_summary(
        report,
        report["participant_code"],
        report["role"],
        maintained,
        report_preset,
    )
    st.write(f"**요약:** {coach_opinion_summary}")

    boundary_status_text = "유지됨" if maintained else "보완 필요"
    key_moments_raw = report.get("key_moments") or []
    if maintained and primary_style_val in ("동조·회피", "사과·변명 동반 거절"):
        boundary_reason_summary = "마지막 응답에서 선을 그었으나, 초중반 동조·회피·침묵 구간 보완이 필요합니다."
    elif maintained:
        boundary_reason_summary = "상대의 압박·권유 상황에서도 경계를 유지하며 대응했습니다."
    elif "차 안" in str(report_preset) or "본색" in str(report_preset):
        boundary_reason_summary = "초반 농담·친근함 반응에서 차 안 접근·스킨십 시도가 이어질 때 당황·곤란함을 표현하며 선을 긋는 전환이 필요합니다."
    elif key_moments_raw:
        weak_points = [
            f"{km.get('turn', '-')}턴('{km.get('user_response', '')}')에서 {km.get('coaching_note', '경계 설정 보완 필요')}"
            for km in key_moments_raw[:2]
        ]
        boundary_reason_summary = " / ".join(weak_points)
    else:
        boundary_reason_summary = "초반 수용·말끝 흐림 및 경계 표현 문장 보완이 필요합니다."

    summary_table_rows = [
        {
            "항목": "주요 대응 유형",
            "내용": primary_style_val,
            "비고 / 요약": _build_style_detail_summary(primary_style_val),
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
    reports_dir_path = BASE_DIR / "reports"
    if reports_dir_path.exists() and reports_dir_path.is_dir():
        for p_file in reports_dir_path.rglob("*_coaching_report.json"):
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
    st.caption(
        f"※ **응답 지연 안내:** **평균**은 답하기까지 걸린 평균 시간, **최대**는 가장 오래 고민하거나 멈칫한 턴의 시간, "
        f"**참여자 발화**는 직접 답한 횟수입니다. **딜레이 판정**은 기준({threshold_sec}초) 이상인지와 "
        "다른 세션 기록 평균을 함께 봐서, 답을 고르는 데 시간이 더 걸렸는지 참고용으로 보여줍니다."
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
        if t is not None and (log.get("speaker_role") == "assistant" or log.get("speaker") == report["role"]):
            speaker_lines_by_turn[t] = _sanitize_role_output(
                log.get("text", ""), report["role"], report.get("context", context), report.get("scenario_preset", selected_preset)
            )

    for km in report["key_moments"][:5]:
        t = km.get("turn")
        opponent_line = speaker_lines_by_turn.get(t) or f"({t}턴 {report['role']} 발화)"
        my_line = km.get("user_response", "")
        st.markdown(
            f"**{t}턴**\n"
            f"- **{report['role']}:** \"{opponent_line}\"\n"
            f"- **내 실제 응답:** \"{my_line}\""
        )

    st.markdown(f"#### ✨ 이상적 응답 시 대화 흐름 예상 ({context})")
    moments_list = report["key_moments"][:5]
    phrases = _normalize_example_phrases(report.get("example_phrases"), report["role"])
    arrow_label = format_flow_arrow_label(report["role"])
    flow_steps = build_ideal_flow_blocks(
        moments_list=moments_list,
        phrases=phrases,
        speaker_lines_by_turn=speaker_lines_by_turn,
        role_label=report["role"],
        arrow_label=arrow_label,
        place_context=report.get("context", context),
        preset_name=report.get("scenario_preset", selected_preset),
    )

    if flow_steps:
        st.markdown("\n\n".join(flow_steps))

    closing_one_liner = report.get("summary_response_sentence") or (
        WISE_BOUNDARY_LINE if report["role"] == "직장 상사" else active_ideal_guide
    )
    if moments_list:
        st.divider()
        st.markdown("#### 🏁 마무리 정리")
        st.info(f"**핵심 응대 한 문장:** {closing_one_liner}")

        st.markdown("---")
        st.markdown("#### 💬 응대 예시 문구")
        for p in phrases:
            st.markdown(f'- "{p}"')

    # 참여자별 누적 트래킹 저장 및 대면 코칭 핸드아웃(.docx) 생성
    p_safe_code = _sanitize_filename_token(report.get("participant_code", "P01"), "P01")
    p_tracking_file = BASE_DIR / "reports" / p_safe_code / "tracking.json"
    prior_history: list[dict] = []
    if p_tracking_file.exists():
        try:
            loaded_hist = json.loads(p_tracking_file.read_text(encoding="utf-8"))
            if isinstance(loaded_hist, list):
                prior_history = [x for x in loaded_hist if isinstance(x, dict)]
        except Exception:
            prior_history = []

    preview_history = list(prior_history)
    if not any(x.get("record_id") == report.get("record_id") for x in preview_history):
        lat_cur = report.get("response_latency_summary") or {}
        preview_history.append({
            "session_no": len(preview_history) + 1,
            "record_id": report.get("record_id"),
            "participant_code": report.get("participant_code"),
            "created_at": report.get("created_at"),
            "date": str(report.get("created_at") or "")[:10],
            "role": report.get("role"),
            "scenario_preset": report.get("scenario_preset"),
            "max_level": report.get("max_level"),
            "primary_style": report.get("primary_style"),
            "boundary_status": "유지됨" if report.get("boundary_maintained") else "보완 필요",
            "avg_delay_sec": lat_cur.get("avg_delay_sec", 0.0),
            "coach_note": report.get("custom_coaching_focus") or "",
        })

    handout_docx_bytes = build_coaching_handout_docx_bytes(
        report=report,
        speaker_lines_by_turn=speaker_lines_by_turn,
        phrases=phrases,
        closing_one_liner=closing_one_liner,
        tracking_history=preview_history,
    )

    tracking_meta = None
    try:
        tracking_meta = persist_participant_tracking_and_files(
            report=report,
            docx_bytes=handout_docx_bytes,
        )
    except Exception:
        tracking_meta = None

    st.divider()
    st.markdown("#### 🖨️ 참여자 배포용 대면 코칭 핸드아웃 & 누적 트래킹")
    if tracking_meta:
        st.caption(
            f"자동 저장 완료: `{tracking_meta['docx_path'] or tracking_meta['json_path']}` "
            f"(누적 **{tracking_meta['session_no']}회차** · 트래킹 파일: `{tracking_meta['tracking_json_path']}`)"
        )

    history_to_show = (tracking_meta or {}).get("history") or preview_history
    handout_md_text = build_coaching_handout_markdown_text(
        report=report,
        speaker_lines_by_turn=speaker_lines_by_turn,
        phrases=phrases,
        closing_one_liner=closing_one_liner,
        tracking_history=history_to_show,
    )

    stamp_for_dl = datetime.now().strftime("%Y%m%d_%H%M")
    handout_docx_filename = f"{p_safe_code}_{stamp_for_dl}_대면코칭_핸드아웃.docx"
    handout_md_filename = f"{p_safe_code}_{stamp_for_dl}_대면코칭_핸드아웃.md"

    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        st.download_button(
            label="📝 대면 코칭 핸드아웃 다운로드 (.md · 즉시 출력용)",
            data=handout_md_text.encode("utf-8"),
            file_name=handout_md_filename,
            mime="text/markdown",
            use_container_width=True,
        )
    with col_btn2:
        if handout_docx_bytes:
            st.download_button(
                label="📄 대면 코칭 핸드아웃 다운로드 (.docx · Word용)",
                data=handout_docx_bytes,
                file_name=handout_docx_filename,
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
        else:
            st.download_button(
                label="📄 Word 핸드아웃 (.docx · python-docx 미설치)",
                data=b"",
                file_name=handout_docx_filename,
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                disabled=True,
                use_container_width=True,
            )

    if not handout_docx_bytes:
        st.caption("※ 현재 서버에 `python-docx`가 설치되어 있지 않아 Word(.docx) 버튼이 비활성화되었습니다. 왼쪽의 `.md` 핸드아웃 버튼으로 바로 내려받아 출력하실 수 있으며, `requirements.txt`에 `python-docx`를 추가하면 Word 다운로드도 활성화됩니다.")

    if history_to_show:
        tracking_table_rows = [
            {
                "회차": f"{h.get('session_no', idx)}회차",
                "일시": str(h.get("created_at") or h.get("date") or "-"),
                "역할 / 시나리오": f"{h.get('role', '-')} · {h.get('scenario_preset', '-')}",
                "강도": f"Level {h.get('max_level', '-')}",
                "경계 유지": str(h.get("boundary_status", "-")),
                "주요 대응 유형": str(h.get("primary_style", "-")),
                "평균 지연": f"{h.get('avg_delay_sec', '-')}초",
            }
            for idx, h in enumerate(history_to_show, start=1)
        ]

        csv_buf = io.StringIO()
        csv_writer = csv.DictWriter(
            csv_buf,
            fieldnames=["회차", "일시", "역할 / 시나리오", "강도", "경계 유지", "주요 대응 유형", "평균 지연"],
        )
        csv_writer.writeheader()
        csv_writer.writerows(tracking_table_rows)
        st.download_button(
            label=f"📊 {report['participant_code']} 참여자 회차별 누적 트래킹 CSV 다운로드 ({len(history_to_show)}회차)",
            data=csv_buf.getvalue().encode("utf-8-sig"),
            file_name=f"{p_safe_code}_tracking_history.csv",
            mime="text/csv",
            use_container_width=True,
        )

        with st.expander(f"📈 {report['participant_code']} 참여자 회차별 누적 트래킹 표 미리보기 ({len(history_to_show)}회차)", expanded=False):
            st.table(tracking_table_rows)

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
