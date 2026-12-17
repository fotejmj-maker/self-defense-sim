import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DEFAULT_SAFETY_CONFIG = {
    "max_level": 2,
    "max_turns": 5,
    "avoid_items": ["욕설", "노골적 성적 묘사", "신체 폭력"],
}

DEFAULT_SCENARIO_PRESETS = [
    {
        "id": "boss_report_sarcasm",
        "role": "직장 상사",
        "title": "사무실 내 보고 비꼼 (5턴)",
        "location": "사무실 안",
        "first_line": "아까 가져온 자료 말이야, 구성이 허술하네. 학교에선 이런 식으로 가르치나? 잠깐 내 자리로 와요!",
    },
]


def load_scenario_presets() -> list[dict]:
    """저장소 루트의 scenarios_*.json 파일들을 읽어 프리셋 목록을 반환합니다."""
    presets: list[dict] = []
    scenario_files = sorted(BASE_DIR.glob("scenarios_*.json"))

    for filepath in scenario_files:
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                continue
            for role_name, role_info in data.items():
                if not isinstance(role_info, dict):
                    continue
                raw_presets = role_info.get("presets", {})
                default_turns = role_info.get("default_turns", 5)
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
        except Exception:
            continue

    return presets if presets else list(DEFAULT_SCENARIO_PRESETS)


SCENARIO_PRESETS = load_scenario_presets()
