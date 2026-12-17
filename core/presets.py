import json
from pathlib import Path

# core/presets.py 기준 한 단계 위가 저장소 루트입니다.
BASE_DIR = Path(__file__).resolve().parent.parent

DEFAULT_SAFETY_CONFIG = {
    "max_level": 2,
    "max_turns": 5,
    "avoid_items": ["욕설", "노골적 성적 묘사", "신체 폭력"],
}

# 불러올 시나리오 JSON 파일 목록 (순서 고정)
SCENARIO_FILE_NAMES = [
    "scenarios_직장_상사.json",
    "scenarios_알바_사장님.json",
    "scenarios_대학교_선배.json",
]

DEFAULT_SCENARIO_PRESETS = [
    {
        "id": "직장_상사_사무실_내_보고_비꼼_(5턴)",
        "role": "직장 상사",
        "title": "사무실 내 보고 비꼼 (5턴)",
        "location": "사무실 안",
        "turns": 5,
        "first_line": "아까 가져온 자료 말이야, 구성이 허술하네. 학교에선 이런 식으로 가르치나? 잠깐 내 자리로 와요!",
        "style_rule": "",
        "ideal_response_guide": "보완할 부분만 말씀해주시면 좋을 것 같습니다.",
    },
]


def load_scenario_presets() -> list[dict]:
    """저장소 루트의 시나리오 JSON 3종을 읽어 프리셋 목록으로 반환합니다."""
    presets: list[dict] = []

    for filename in SCENARIO_FILE_NAMES:
        filepath = BASE_DIR / filename
        if not filepath.exists():
            continue

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            continue

        if not isinstance(data, dict):
            continue

        for role_name, role_info in data.items():
            if not isinstance(role_info, dict):
                continue
            default_turns = role_info.get("default_turns", 5)
            raw_presets = role_info.get("presets", {})
            if not isinstance(raw_presets, dict):
                continue

            for title, detail in raw_presets.items():
                if not isinstance(detail, dict):
                    continue
                presets.append(
                    {
                        "id": f"{role_name}_{title}".replace(" ", "_"),
                        "role": role_name,
                        "title": title,
                        "location": detail.get("context", ""),
                        "turns": detail.get("turns", default_turns),
                        "first_line": detail.get("opening", ""),
                        "style_rule": detail.get("style_rule", ""),
                        "ideal_response_guide": detail.get("ideal_response_guide", ""),
                    }
                )

    return presets if presets else list(DEFAULT_SCENARIO_PRESETS)


def get_presets_by_role(role_name: str) -> list[dict]:
    """특정 역할(예: '직장 상사')에 해당하는 프리셋 목록만 반환합니다."""
    return [p for p in SCENARIO_PRESETS if p.get("role") == role_name]


SCENARIO_PRESETS = load_scenario_presets()
