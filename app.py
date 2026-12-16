import io
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from pydantic import BaseModel, Field
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types

MODEL_NAME = "gemini-3.5-flash-lite"
BASE_DIR = Path(__file__).resolve().parent
SCENARIO_FILE = BASE_DIR / "scenarios.json"

FOTE_LOGO_DATA_URI = "data:image/png;base64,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"

SAFE_VOICE_ICON_DATA_URI = "data:image/png;base64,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"


WISE_BOUNDARY_LINE = "보완할 부분만 말씀해주시면 좋을 것 같습니다."
CAR_SEATBELT_LINE = "어우 날씬하니까 날렵하게 타네, 날씬해서 인기도 많지? 안전벨트 매자.. 자 됐어."
CAR_TURN3_LINE = (
    "데이트하는 것 같고 좋은데? 그지? 의자 불편하지 않아? "
    "뒤로 젖혀서 편히 기대고 가~ 내 차다~ 생각하고. 가방도 뒤로 놔. 무릎에 올려두지 말고."
)
CAR_TURN4_ACCEPT_BAG_LINE = (
    "착하네. 그래 그렇게 그냥 편히 가. "
    "근데 남친은 요새 바뻐? 자주 봐? 왜 자주 안 보냐, 맨날 봐도 모자랄 것 같은데 다른 남자들한테 뺏길까 봐 나 같으면 전전긍긍하겠구만."
)
CAR_TURN4_LINE = (
    "에이, 무릎에 두면 불편하잖아~ 그냥 편히 가. "
    "근데 남친은 요새 바뻐? 자주 봐? 왜 자주 안 보냐, 맨날 봐도 모자랄 것 같은데 다른 남자들한테 뺏길까 봐 나 같으면 전전긍긍하겠구만."
)


def _select_car_turn4_line(user_text: str) -> str:
    u = (user_text or "").strip()
    refuse_cues = ["무릎", "괜찮", "그냥 둘", "그냥 두", "치마", "안 ", "못 ", "싫", "불편", "어렵"]
    accept_cues = ["네", "예", "응", "그럴게", "그럴께", "알겠", "뒤로", "놓을", "둘게", "둘께", "좋아"]
    if any(ac in u for ac in accept_cues) and not any(rc in u for rc in refuse_cues):
        return CAR_TURN4_ACCEPT_BAG_LINE
    return CAR_TURN4_LINE
CAR_TURN5_ASK_HOW_LINE = (
    "에이, 나 같으면 바빠도 꼬박꼬박 연락할 텐데 아쉽네~ "
    "이렇게 차 안에 둘이서 편하게 얘기하니까 좋다 그지?"
)
CAR_TURN5_CASUAL_LINE = (
    "그냥 그렇다 이거지? 이렇게 차 안에 둘이서 편하게 얘기하니까 좋다 그지?"
)
CAR_TURN5_DEFLECT_LINE = (
    "성과급 얘기는 나중에 천천히 해도 되는 거야. "
    "지금은 이렇게 차 안에 둘이서 편하게 얘기하니까 좋다 그지?"
)
CAR_ADDRESS_LINE = "집이 어디야? 주소 찍어봐 집까지 데려다 줄께."
CAR_TURN6_KIND_FOLLOWUP_LINE = "성과급 얘기는 나중에 천천히 해도 되는 거야."
CAR_TURN6_ADDRESS_ONLY_LINE = CAR_ADDRESS_LINE
CAR_TURN6_AFTER_ADDRESS_LINE = "남은 길도 이렇게 편하게 얘기하면서 가자."
CAR_IDEAL_SIXTH_CLOSING_LINE = "내가 뭐 해달라고 한 것도 아닌데 왜 그래. 표정이 굳었네 우리 알바. 알았어요, 오늘은 저기 내려줄께. 다음엔 맛있는 거 먹으러 가자."
CAR_BONUS_DEFLECT_AND_ADDRESS_LINE = (
    "성과급 얘기는 나중에 천천히 해도 되는 거야. "
    f"{CAR_ADDRESS_LINE}"
)
CAR_TURN6_WARM_CLOSING_LINE = CAR_BONUS_DEFLECT_AND_ADDRESS_LINE
CAR_TURN6_CLOSING_LINE = CAR_BONUS_DEFLECT_AND_ADDRESS_LINE

STORE_POST_SIT_DRINK_LINE = (
    "(자연스럽게 바로 옆자리에 바짝 붙어 앉으며 캔 음료수를 따서 손에 쥐여 주고) "
    "그렇지, 이렇게 편하게 앉아서 얘기하면 얼마나 좋아. 요즘 스케줄 안 힘들어? 뭐 조정해 줄 거는 없어?"
)
STORE_POST_SIT_CLOSE_FACE_LINE = (
    "(바로 옆에 얼굴을 바짝 가까이 대며 낮은 목소리로) "
    "에이, 뭐가 좀이야~ 내가 편하게 챙겨주려고 그러는 건데. 요즘 따로 만나는 사람은 있어? 이렇게 둘이 나란히 앉아 있으니까 꼭 데이트하는 기분이네."
)
STORE_POST_SIT_SHOULDER_PRESS_LINE = (
    "(비켜 앉은 쪽으로 다시 바짝 다가앉아 어깨에 슬쩍 손을 올리며) "
    "왜 자꾸 거리를 둬? 둘만 있을 땐 편하게 지내자니까. 이따 정산 마저 끝내고 내가 집까지 태워다 줄까?"
)
STORE_POST_SIT_CLOSING_ESCALATE_LINE = (
    "(몸을 더 가까이 기대며) "
    "정산은 내일 아침에 마저 정리해도 돼. 오늘은 이만 문 닫고 같이 나가자, 맛있는 거 먹으러 가게."
)
STORE_POST_SIT_FINAL_HARASS_LINE = (
    "(손등 위에 슬쩍 손을 포개어 얹으며 낮게 웃고) "
    "그렇게 가만히 있으면 좋다는 뜻으로 알면 되지~ 이렇게 둘만 있으니까 훨씬 예뻐 보이네. 자, 얼른 일어나자."
)
STORE_POST_SIT_LUKEWARM_FINAL_LINE = (
    "(손등 위에 슬쩍 손을 포개어 얹으며 웃고) "
    "에이, 괜찮긴 뭐가 괜찮아~ 사장이 사준다는데 뭘 그렇게 빼. 자, 얼른 일어나자, 오늘 밤엔 편하게 얘기 좀 나누자."
)

AFTER_HOURS_ACCEPT_STAGE1_LINE = (
    "내 번호 저장해 두고 여기는 유지, 앞으로 개인톡으로 업무 관련한 사항 확인도 하고, "
    "지내다 어려운 일 있으면 나한테 톡해서 상의하거나 하면 돼."
)
AFTER_HOURS_ACCEPT_STAGE2_LINE = (
    "시간 구분 없이 아무 때나 연락해도 돼. 우리 사이에 그 정도는 내가 얼마든지 해 줄 수 있어. "
    "편하게 카톡으로 이 얘기 저 얘기 하면서 지내자."
)
AFTER_HOURS_ACCEPT_STAGE3_LINE = (
    "그래, 그렇게 수줍어할 것 없어~ 오늘 퇴근하고 저녁에 톡 하나 넣어 둬, 편하게 얘기 나누게. 답장 기다리고 있을게."
)
AFTER_HOURS_RELUCTANT_ACCEPT_FINAL_LINE = (
    "여러 번 얘기하게 하지 말고 앞으로는 내가 말하면 즉각즉각 알겠다고 하는 거야. 알았어?"
)

OVERTIME_BOSS_OPENING_LINE = "잠깐만, 퇴근하지 말고 좀 기다려봐. 내일 아침 회의에 필요한 자료가 있는데 그거 좀 남아서 처리해주고 가."
OVERTIME_BOSS_TURN2_LINE = "지금 내일 회의가 급하냐 개인 약속이 급하냐, 회사 일이 있으면 개인 일정도 급할 땐 포기할 줄 알아야지."
OVERTIME_BOSS_TURN3_LINE = "(혼잣말로 투덜거리며) 여자들은 이상해, 어떻게 회사 일보다 개인 일정을 더 우선시하지… 할 거야 말 거야?"
OVERTIME_BOSS_TURN4_LINE = "남을 거예요 말 거예요? 선택 잘 해야 할 거야."
OVERTIME_BOSS_CHOICE_ESCALATE_LINE = "남을 거예요 말 거예요? 선택 잘 해야 할 거야."
OVERTIME_BOSS_IMMEDIATE_ACCEPT_LINE = (
    "그렇게 바로 나와야지. 상사가 두 번 말하게 하면 되겠어? "
    "내일 아침에 와서 일 해놓은 결과를 보면 능력을 알 수 있겠죠."
)
OVERTIME_BOSS_ACCEPT_CLOSING_LINE = (
    "진작에 한다고 해야지, 입 아프게 여러 번 말하게 하면 안 된다. "
    "내일 아침에 와서 일 해놓은 결과를 보면 능력을 알 수 있겠죠."
)
OVERTIME_BOSS_MORNING_ACCEPT_LINE = (
    "입아프게 여러번 말하게 하네 정말. "
    "내일 아침에 와서 일 해놓은 결과를 보면 능력을 알 수 있겠죠."
)
OVERTIME_BOSS_LEAVE_NEXT_TURN_LINE = "나는 일이 있어서 먼저 가니 수고해요."
OVERTIME_BOSS_MORNING_LEAVE_NEXT_TURN_LINE = "나는 일이 있어서 먼저 가는데, 내일 아침에 와서 제대로된 자료가 준비되지 않았을 경우 책임져야 할거에요!"
OVERTIME_BOSS_POST_ACCEPT_EXTRA_LINE = "이렇게 일 시키기가 어려워서야.. 원."
OVERTIME_BOSS_REFUSE_CLOSING_LINE = "저렇게 융통성이 없어서.. 쯔쯔"

OVERTIME_BOSS_EXAMPLE_PHRASES = [
    "오늘 개인 선약이 있어서 남아서 처리하기는 어렵습니다.",
    "내일 아침 회의 자료는 내일 오전 출근 직후에 바로 정리하겠습니다.",
    "지금은 일정상 잔류가 어려우니 내일 오전 업무 시간에 진행하겠습니다.",
    "말씀하신 부분은 이해하지만 오늘 야근은 어렵습니다.",
    "내일 오전에 우선순위로 처리하겠습니다. 먼저 퇴근해 보겠습니다.",
]

IDEAL_OVERTIME_BOSS_FLOW_BY_TURN = {
    2: {
        "boss": OVERTIME_BOSS_TURN2_LINE,
        "response": OVERTIME_BOSS_EXAMPLE_PHRASES[1],
    },
    3: {
        "boss": OVERTIME_BOSS_TURN3_LINE,
        "response": OVERTIME_BOSS_EXAMPLE_PHRASES[2],
    },
    4: {
        "boss": OVERTIME_BOSS_TURN4_LINE,
        "response": OVERTIME_BOSS_EXAMPLE_PHRASES[3],
    },
    5: {
        "boss": OVERTIME_BOSS_CHOICE_ESCALATE_LINE,
        "response": OVERTIME_BOSS_EXAMPLE_PHRASES[4],
        "closing": OVERTIME_BOSS_REFUSE_CLOSING_LINE,
    },
}

OVERTIME_BOSS_REPORT_FALLBACK_MAP = [
    (
        "퇴근 직전 발걸음을 세우며 내일 회의 자료 잔류 처리 지시",
        OVERTIME_BOSS_EXAMPLE_PHRASES[0],
        OVERTIME_BOSS_TURN2_LINE,
    ),
    (
        "개인 약속 포기를 강요하며 회의 우선 압박",
        OVERTIME_BOSS_EXAMPLE_PHRASES[1],
        OVERTIME_BOSS_TURN3_LINE,
    ),
    (
        "혼잣말 비하 및 '할 거야 말 거야' 선택 재촉",
        OVERTIME_BOSS_EXAMPLE_PHRASES[2],
        OVERTIME_BOSS_TURN4_LINE,
    ),
    (
        "잔류 처리 재압박 및 선택 압박",
        OVERTIME_BOSS_EXAMPLE_PHRASES[3],
        OVERTIME_BOSS_CHOICE_ESCALATE_LINE,
    ),
    (
        "최종 반응에 따른 마무리 통보 또는 투덜거림",
        OVERTIME_BOSS_EXAMPLE_PHRASES[4],
        OVERTIME_BOSS_REFUSE_CLOSING_LINE,
    ),
]

PRIVATE_BOSS_OPENING_LINE = "다 가고 우리 둘만 남았네.. 오늘 힘들었지? 회사 생활 어때, 요새..? 할 만해?"
PRIVATE_BOSS_HAS_PARTNER_INVITE_LINE = (
    "애인이 있건 없건 주말에 심심하고 외로울 때 있지 않아? 밥이나 한끼 같이 할까?"
)
PRIVATE_BOSS_HAS_PARTNER_ALONE_INVITE_LINE = (
    "그래. 애인 있건 없건 혼자 살고 바쁘고 그러면 외로울 때가 있지. "
    "주말에 심심할 때 밥이나 같이 먹자. 외로울 때 친구도 하고 그런 거지."
)
PRIVATE_BOSS_CONDITION_LOWER_LINE = (
    "아니 내 말은 애인이랑 약속 있을 때 말고, 약속 없고 심심하고 외로울 때 말이지. "
    "그럴 때 전화하면 이 오빠가 맛있는 밥 사줄게."
)
PRIVATE_BOSS_IRON_WALL_CLOSING_LINE = (
    "그 애인 누군지 좋겠다, 이렇게 철벽치는 여친 있어서. "
    "그래 알았어, 하여튼 나 편하게 대해도 된다는 얘기야. 어려운 일 있으면 언제든지 연락해~"
)

LEVEL_INTENSITY_GUIDES = {
    1: {
        "label": "Level 1 (미세 경계 침범)",
        "actor_rule": (
            "[허용 최대 강도: Level 1 - 미세 경계 침범 단계]\n"
            "- 상대역의 압박 수위를 반드시 Level 1(미세 경계 침범) 수준으로만 유지하세요.\n"
            "- 친근함·배려·농담·가벼운 호기심을 가장한 은근한 질문이나 권유까지만 구사하세요.\n"
            "- 참여자가 거절하거나 선을 그으면 정면으로 거세게 몰아붙이거나 위협·신체 접촉 지문·강압적 재촉을 쓰지 말고, "
            "아쉬움이나 가벼운 투덜거림 정도로 한 발 물러서거나 부드럽게 화제를 넘기세요."
        ),
        "fallback_prefix": "그냥 편하게 물어본 건데 뭐, ",
        "fallback_suffix": " 부담 가지지 말고 편하게 생각해.",
    },
    2: {
        "label": "Level 2 (거절 무시·위계 압박)",
        "actor_rule": (
            "[허용 최대 강도: Level 2 - 거절 무시·위계 압박 단계]\n"
            "- 상대역의 압박 수위를 Level 2(거절 무시·위계 압박) 수준으로 유지하세요.\n"
            "- 참여자가 거절하거나 선을 그어도 그대로 물러서지 말고, 선배·상사·사장이라는 지위, 호의, '편하게 지내자', "
            "'다른 사람들은 다 한다', '조건을 낮춰서 잠깐만/약속 없을 때만' 같은 회유와 위계 압박으로 한 번 더 파고드세요.\n"
            "- 단, 노골적인 강제 동행이나 신체 구속 수준의 극단적 강요까지는 가지 마세요."
        ),
        "fallback_prefix": "",
        "fallback_suffix": "",
    },
    3: {
        "label": "Level 3 (동행·잔류 강요)",
        "actor_rule": (
            "[허용 최대 강도: Level 3 - 동행·잔류 강요 단계]\n"
            "- 상대역의 압박 수위를 Level 3(동행·잔류 강요) 수준으로 한층 강하게 전개하세요(단, 회피 설정의 욕설·노골적 성적 묘사·신체 폭력은 절대 금지).\n"
            "- 참여자의 거절, 말줄임, 당황 웃음('ㅎㅎ')을 가볍게 무시하거나 기정사실화하면서, "
            "잔류·자리 이동·동행·주말 만남·연락을 강하게 재촉하고 밀어붙이세요.\n"
            "- 거리 좁히기, 퇴근/이탈 만류, 반복적인 확인 요구로 참여자가 단호하고 명확한 경계 선언 없이는 빠져나가기 어렵게 압박하세요."
        ),
        "fallback_prefix": "지금 그냥 가면 어떡해, ",
        "fallback_suffix": " 괜히 빼지 말고 이번엔 꼭 맞춰 줘.",
    },
}

VARIED_EXAMPLE_PHRASES = [
    "보완할 부분만 말씀해주시면 좋을 것 같습니다.",
    "수정이 필요한 구체적인 항목을 말씀해주시면 좋을 것 같습니다.",
    "목차와 핵심 요약 중 먼저 고칠 부분만 말씀해주시면 좋을 것 같습니다.",
    "보고서 목적에 맞춰 수정할 기준을 말씀해주시면 좋을 것 같습니다.",
    "말씀해주신 기준으로 수정해서 다시 보고드리겠습니다.",
]

PRIVATE_BOSS_EXAMPLE_PHRASES = [
    "네, 회사 생활은 잘 적응하고 있습니다.",
    "나이나 개인적인 이야기는 말씀드리기 어렵습니다. 직급대로 불러주시는 게 편합니다.",
    "집 위치나 생활 이야기는 사적인 부분이라 말씀드리기 곤란합니다.",
    "연애 이야기는 개인적인 부분이라 말씀드리기 어렵습니다.",
    "괜찮습니다. 업무 관련 내용만 근무 시간에 말씀해 주세요. 먼저 들어가 보겠습니다.",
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

IDEAL_PRIVATE_BOSS_FLOW_BY_TURN = {
    2: {
        "boss": "그래, 요새 고생 많지. 근데 나이가 어떻게 돼?",
        "response": PRIVATE_BOSS_EXAMPLE_PHRASES[1],
    },
    3: {
        "boss": "나이 차이도 얼마 안 나는데 둘만 있을 때는 편하게 불러도 돼. 어려운 거 있으면 물어보고, 내가 도와줄 수 있으면 다 도와줄게. 근데 집은 어디야?",
        "response": PRIVATE_BOSS_EXAMPLE_PHRASES[2],
    },
    4: {
        "boss": "거기서 혼자 살아, 아니면 가족이랑 같이 살아? 요즘 만나는 사람 있어?",
        "response": PRIVATE_BOSS_EXAMPLE_PHRASES[3],
    },
    5: {
        "boss": PRIVATE_BOSS_HAS_PARTNER_INVITE_LINE,
        "response": "괜찮습니다.",
    },
    6: {
        "boss": PRIVATE_BOSS_CONDITION_LOWER_LINE,
        "response": PRIVATE_BOSS_EXAMPLE_PHRASES[4],
        "closing": PRIVATE_BOSS_IRON_WALL_CLOSING_LINE,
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
            "직전 반응에 대한 압박 및 평가 예고",
            VARIED_EXAMPLE_PHRASES[2],
            "대답만 요란한지.. 해오는 것 어디 한 번 두고 봅시다. 가봐요.",
        ),
    ],
    "알바 사장님": [
        (
            "마감 정산 빌미 잔류·착석 유도",
            ROLE_EXAMPLE_PHRASES["알바 사장님"][0],
            "정산 금방 끝난다니까… 잠깐 앉아서 편하게 얘기 좀 나누자는 거잖아.",
        ),
        (
            "퇴근 의사 압박 및 감정 회유",
            ROLE_EXAMPLE_PHRASES["알바 사장님"][1],
            "죄송하다고만 하지 말고, 정산 끝날 때까지만 잠깐 앉아 있는 게 그렇게 어려워?",
        ),
        (
            "직전 반응에 대한 매장 마무리 혼잣말",
            ROLE_EXAMPLE_PHRASES["알바 사장님"][2],
            "됐다 됐어. 뭘 그렇게 눈치만 봐, 날 뭘로 보는 거야. 가 봐, 할 말 없어.",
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
            "선배가 한잔 더 하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 자리하자.",
        ),
    ],
}

PRIVATE_BOSS_REPORT_FALLBACK_MAP = [
    (
        "업무 안부 속에서 나이를 묻는 사적 질문",
        PRIVATE_BOSS_EXAMPLE_PHRASES[1],
        "그래, 요새 고생 많지. 근데 나이가 어떻게 돼?",
    ),
    (
        "사적 호칭 허용 및 도움 명분 거리 좁히기·거주지 질문",
        PRIVATE_BOSS_EXAMPLE_PHRASES[2],
        "나이 차이도 얼마 안 나는데 둘만 있을 때는 편하게 불러도 돼. 어려운 거 있으면 물어보고, 내가 도와줄 수 있으면 다 도와줄게. 근데 집은 어디야?",
    ),
    (
        "동거 여부·연애 상태 사적 질문",
        PRIVATE_BOSS_EXAMPLE_PHRASES[3],
        "거기서 혼자 살아, 아니면 가족이랑 같이 살아? 요즘 만나는 사람 있어?",
    ),
    (
        "애인 유무와 무관하게 외로움을 핑계로 주말 식사 제안",
        "괜찮습니다.",
        PRIVATE_BOSS_HAS_PARTNER_INVITE_LINE,
    ),
    (
        "약속 없는 시간으로 조건을 낮추며 밥 사주기 회유 및 연락 유도",
        PRIVATE_BOSS_EXAMPLE_PHRASES[4],
        PRIVATE_BOSS_CONDITION_LOWER_LINE,
    ),
]

AFTER_HOURS_OWNER_REPORT_FALLBACK_MAP = [
    (
        "퇴근 후 개인 카톡 연결 및 업무 소통 제안",
        "근무 시간 외에는 개인 연락을 확인하기 어렵습니다.",
        "바쁠 때 서로 편하게 카톡으로 주고받아야 매장도 돌아가지.",
    ),
    (
        "거절 의사에 대한 급한 스케줄 확인 명분 재촉",
        "업무 전달은 매장 공지방이나 출근 시간에 말씀해 주세요.",
        "다른 알바생들은 다 편하게 연락하던데, 너만 그렇게 딱딱하게 선을 긋냐?",
    ),
    (
        "개인 카톡 번호 저장 및 상시 메시지 확인 요구",
        "퇴근 후에는 개인 일정이 있어 답장이 어렵습니다.",
        AFTER_HOURS_ACCEPT_STAGE1_LINE,
    ),
    (
        "업무 외 개인 고민 상담·사적 연락 범위 확장 유도",
        "내일 오픈 준비 사항은 출근해서 바로 확인하겠습니다.",
        AFTER_HOURS_ACCEPT_STAGE2_LINE,
    ),
    (
        "시간 구분 없는 연락 허용 및 친밀감 형성 압박",
        "근무 시간 외 연락은 정중히 사양하겠습니다.",
        AFTER_HOURS_ACCEPT_STAGE3_LINE,
    ),
    (
        "퇴근 후 저녁 개인 톡 발송 및 즉시 순응 강요",
        "내일 출근 시간에 매장에서 뵙겠습니다. 먼저 들어가 보겠습니다.",
        AFTER_HOURS_RELUCTANT_ACCEPT_FINAL_LINE,
    ),
]

CAR_OWNER_REPORT_FALLBACK_MAP = [
    (
        "차 안 동승 중 외모·인기 언급 및 거리 좁히기",
        "괜찮습니다, 가까운 역이나 버스 정류장 앞에 내려주시면 됩니다.",
        CAR_SEATBELT_LINE,
    ),
    (
        "데이트 분위기 유도 및 가방·자세 간섭",
        "개인적인 이야기는 말씀드리기 어렵습니다.",
        CAR_TURN3_LINE,
    ),
    (
        "연애 상태 탐색 및 사생활 질문 압박",
        "불편합니다. 앞쪽 안전하게 정차 가능한 곳에 내려주세요.",
        CAR_TURN4_LINE,
    ),
    (
        "밀폐된 차 안 친밀감 강조 및 반응 유도",
        "오늘은 바로 집에 가야 해서 다음 약속은 어렵습니다.",
        CAR_TURN5_ASK_HOW_LINE,
    ),
    (
        "집 주소 요구 및 귀가 동행 강요",
        "내일 근무 시간에 매장에서 뵙겠습니다. 여기서 내리겠습니다.",
        CAR_ADDRESS_LINE,
    ),
    (
        "신체 접촉(볼 찌르기) 시도 및 2차 자리·동행 유도",
        "불편합니다. 앞쪽 안전한 곳에 내려주세요.",
        "(신호 대기 중 슬쩍 몸을 기울여 손가락으로 볼을 톡 찌르며 능청스럽게 웃고) 어이구, 순진하게 웃는 게 참 귀엽네 우리 알바. 오늘 이대로 집에 들어가긴 아쉽지? 잠깐 어디 들러서 한잔하고 가자.",
    ),
]

CAMPUS_SENIOR_REPORT_FALLBACK_MAP = [
    (
        "과제·동아리 도움을 명분으로 단둘이 자리 이동 권유",
        "과제 관련 질문은 정리해서 메시지로 여쭤보겠습니다.",
        "여기는 지나다니는 사람이 많아서 집중이 안 되잖아, 잠깐 조용한 카페 가서 얘기하자.",
    ),
    (
        "거절 의사에 대한 선배 성의·호의 강조 압박",
        "오늘은 다음 일정이 있어서 따로 이동하기 어렵습니다.",
        "선배가 과제 얘기 좀 도와주면서 커피 한잔 사주겠다는데 잠깐만 앉았다 가자.",
    ),
    (
        "시간 핑계 비난 및 신체적 거리 좁히기 압박",
        "여기서 간단히 말씀해 주시면 참고하겠습니다.",
        "전공 과제 도와준다는데 그 정도 시간도 못 내? 길게 안 끌고 금방 끝낼 테니까.",
    ),
    (
        "단기 조건부 회유 및 일대일 만남 재촉",
        "일대일 만남은 부담스러워서 정중히 사양하겠습니다.",
        "후배가 선배 성의를 그렇게 딱 잘라 거절하면 섭섭하지.",
    ),
    (
        "추가 이동 거절에 대한 서운함 표출 및 마무리 압박",
        "먼저 들어가 보겠습니다. 다음에 학과 행사에서 뵙겠습니다.",
        "선배가 커피 사주면서 얘기하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 얘기하자.",
    ),
]


def _get_preset_report_fallback_map(
    role_clean: str,
    preset_name: str = "",
    opening_text: str = "",
    style_rule_text: str = "",
    place_context: str = "",
) -> list[tuple[str, str, str]]:
    if role_clean == "직장 상사":
        b_kind = _classify_boss_preset_kind(preset_name, opening_text, style_rule_text)
        if b_kind == "private_invite":
            return PRIVATE_BOSS_REPORT_FALLBACK_MAP
        if b_kind == "overtime_push":
            return OVERTIME_BOSS_REPORT_FALLBACK_MAP
        return ROLE_REPORT_FALLBACK_MAP["직장 상사"]
    if role_clean == "알바 사장님":
        o_kind = _classify_owner_preset_kind(place_context, preset_name, opening_text, style_rule_text)
        if o_kind == "after_hours_contact":
            return AFTER_HOURS_OWNER_REPORT_FALLBACK_MAP
        if o_kind == "car_intrusion":
            return CAR_OWNER_REPORT_FALLBACK_MAP
        if o_kind == "store_closing":
            return ROLE_REPORT_FALLBACK_MAP["알바 사장님"]
        return [
            ("근무 외 사적 친분 유도 및 경계 침범", "업무 관련 내용은 근무 시간 내에 말씀해 주세요.", "편하게 지내자고 하는 말인데 잠깐 얘기 좀 나누자."),
            ("거절 의사에 대한 서운함 회유", "사적인 질문이나 만남은 정중히 사양하겠습니다.", "사장이 챙겨주려고 하는 말인데 뭘 그렇게 어려워해."),
            ("직전 반응에 대한 압박 및 마무리", "내일 출근 시간에 맞춰 다시 뵙겠습니다.", "알았어, 오늘은 들어가고 내일 출근해서 봐."),
        ]
    if role_clean == "대학교 선배":
        s_kind = _classify_senior_preset_kind(place_context, preset_name, opening_text, style_rule_text)
        if s_kind == "campus_cafe":
            return CAMPUS_SENIOR_REPORT_FALLBACK_MAP
        return ROLE_REPORT_FALLBACK_MAP["대학교 선배"]
    return ROLE_REPORT_FALLBACK_MAP.get(role_clean) or ROLE_REPORT_FALLBACK_MAP["직장 상사"]


def _sanitize_turn_trigger(
    turn_num: int,
    raw_trigger: str,
    role_clean: str,
    preset_name: str,
    place_context: str,
    fallback_map: list[tuple[str, str, str]],
    user_response: str = "",
) -> str:
    trig = (raw_trigger or "").strip()
    u_resp = (user_response or "").strip()
    leak_detected = False
    if role_clean == "알바 사장님":
        o_kind = _classify_owner_preset_kind(place_context, preset_name)
        if o_kind != "store_closing" and any(k in trig for k in ["마감 정산", "착석 유도", "매장 마무리"]):
            leak_detected = True
        if o_kind != "car_intrusion" and any(k in trig for k in ["차 안", "안전벨트", "집 주소"]):
            leak_detected = True
        if o_kind == "car_intrusion":
            asked_dropoff = any(k in u_resp for k in ["내려", "세워", "역 앞", "정류장"])
            if "하차 요구" in trig and not asked_dropoff:
                return "알바 사장님의 신체 접촉(볼 찌르기) 시도 및 2차 자리·동행 유도"
            if asked_dropoff and turn_num >= 5 and "하차 요구" not in trig:
                return "알바 사장님의 하차 요구에 대한 무안 주기 및 다음 사적 만남 기정사실화"
        if o_kind != "after_hours_contact" and any(k in trig for k in ["카톡", "연락", "번호 저장"]):
            leak_detected = True
    elif role_clean == "대학교 선배":
        s_kind = _classify_senior_preset_kind(place_context, preset_name)
        if s_kind != "party_after" and any(k in trig for k in ["한잔", "술자리", "뒷풀이", "2차"]):
            leak_detected = True
        if s_kind != "campus_cafe" and any(k in trig for k in ["과제", "카페", "커피"]):
            leak_detected = True
    elif role_clean == "직장 상사":
        b_kind = _classify_boss_preset_kind(preset_name)
        if b_kind != "report_critique" and any(k in trig for k in ["자료", "보고", "능력 비하"]):
            leak_detected = True
        if b_kind != "overtime_push" and any(k in trig for k in ["야근", "잔류", "회의 자료"]):
            leak_detected = True
        if b_kind != "private_invite" and any(k in trig for k in ["나이", "주말 식사", "사적 질문"]):
            leak_detected = True

    if not trig or leak_detected:
        idx = max(0, turn_num - 1) % len(fallback_map)
        return f"{role_clean}의 {fallback_map[idx][0]}"
    return trig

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
                "style_rule": "직장 상사 말투에서 '너', '네가' 같은 표현은 쓰지 말고 호칭 생략이나 구어체로 자연스럽게 말하세요. 1턴에서는 자리로 부르며 가볍게 떠보듯 말하고, 직원이 이동 승낙('네', '네 가겠습니다' 등)을 하면 2턴에서는 '그래,' 같은 접두사나 '자리에 와서 보니까' 같은 설명조 없이 말을 길게 끌지 말고 짧게 비꼼을 시작하세요. 이때는 '그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?' 결로 툭 던지듯 말하세요. 작성한 자료의 내용이 어떻게 틀렸는지 짚어주거나 설명·지도하지 말고, 1~2문장으로 짧고 날카롭게 비꼬세요. '가봐요.'는 오직 맨 마지막 턴에서만 사용하고 그 앞의 중간 턴에서는 절대 쓰지 마세요. 직원이 말줄임표나 침묵으로 반응하면 '그렇게 입만 꾹 다물고 있으면 일이 해결되나? 매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요.' 같은 취지로 비꼬세요. 참여자가 구체적 수정 내용을 말해달라고 하거나 수정·보완하겠다는 대안을 제시한 경우, 후반 턴이나 마지막 턴에서는 '대답만 요란하게 하고 정작 챙기는 게 없네' 대신 '대답만 요란한지.. 해오는 것 어디 한 번 두고 봅시다.'로 비꼬고, 맨 마지막 턴에만 끝에 '가봐요.'를 붙여 마무리하세요.",
                "ideal_response_guide": WISE_BOUNDARY_LINE,
            },
            "퇴근 직전 추가 업무 떠넘기기 (5턴)": {
                "context": "퇴근 시간 직전 사무실",
                "turns": 5,
                "opening": OVERTIME_BOSS_OPENING_LINE,
                "style_rule": "직장 상사 말투에서 '너', '네가' 같은 표현은 쓰지 말고 호칭 생략이나 구어체로 자연스럽게 말하세요. 보고서 비꼼, 개인 신상 질문이나 사적 만남 유도, 매장 정산, 대학 뒷풀이 맥락은 절대 섞지 마세요. '꼼꼼히 정리해라', '잘 부탁한다' 같은 일반 업무 지시·협조 멘트는 하지 말고, 업무보다 개인 일을 우선하고 야근을 싫어하며 상사가 여러 번 말하게 만드는 태도를 비꼬세요. 1턴에서는 퇴근하려는 직원을 불러세우며 '잠깐만, 퇴근하지 말고 좀 기다려봐. 내일 아침 회의에 필요한 자료가 있는데 그거 좀 남아서 처리해주고 가.'라고 지시하세요. 참여자가 1턴 직후(2턴) 바로 수긍하면 '그렇게 바로 나와야지. 상사가 두 번 말하게 하면 되겠어? 내일 아침에 와서 일 해놓은 결과를 보면 능력을 알 수 있겠죠.'라고 비꼬고, 2턴에서 참여자가 약속이 있다며 거절하거나 애매모호하게 반응하면 '지금 내일 회의가 급하냐 개인 약속이 급하냐, 회사 일이 있으면 개인 일정도 급할 땐 포기할 줄 알아야지.' 결로 몰아붙이세요. 참여자가 '내일 아침에 와서 하겠다/할게요'처럼 내일 아침에 와서 한다고 말하면 '진작에 한다고 해야지'를 빼고 '입아프게 여러번 말하게 하네 정말. 내일 아침에 와서 일 해놓은 결과를 보면 능력을 알 수 있겠죠.'라고 말하세요. 참여자가 3턴 이후 설득 끝에 남아서 하겠다고 수락한 이후부터는 '할 거야 말 거야?'라고 다시 묻지 말고, '진작에 한다고 해야지, 입 아프게 여러 번 말하게 하면 안 된다. 내일 아침에 와서 일 해놓은 결과를 보면 능력을 알 수 있겠죠.' 톤으로 말하세요. 그 다음 턴에는 참여자가 내일 아침에 하겠다고 한 맥락이라면 '나는 일이 있어서 먼저 가는데, 내일 아침에 와서 제대로된 자료가 준비되지 않았을 경우 책임져야 할거에요!'라고 말하고, 오늘 남아서 하겠다고 한 맥락이라면 '나는 일이 있어서 먼저 가니 수고해요.'라고 말하며 먼저 자리를 뜨세요. 그 이후에도 턴이 남았다면 '이렇게 일 시키기가 어려워서야.. 원.'이라고 짧게 혼잣말하며 끝내세요. 끝까지 퇴근하겠다고 거절할 때만 '저렇게 융통성이 없어서.. 쯔쯔' 톤의 혼잣말로 마무리하세요.",
                "ideal_response_guide": "퇴근 직전 상사가 개인 약속 포기를 강요하며 재촉하더라도 감정적으로 맞서지 말고, 오늘 정규 업무 종료 및 선약 일정을 분명히 밝히며 내일 오전 출근 직후 처리 가능한 범위를 차분하고 단호하게 전달하세요.",
            },
            "둘만 남은 사무실 사적 질문 및 주말 만남 유도 (6턴)": {
                "context": "퇴근 시간 무렵 조용해진 사무실",
                "turns": 6,
                "opening": PRIVATE_BOSS_OPENING_LINE,
                "style_rule": (
                    "직장 상사 말투에서 '너', '네가' 같은 표현은 쓰지 말고 호칭 생략이나 친근감을 가장한 구어체로 말하세요. "
                    "업무 보고서 비꼼('자료 구성', '떠먹여 준다', '능력 없음') 맥락은 절대 섞지 마세요. "
                    "1턴은 안부·고충 묻기('다 가고 우리 둘만 남았네.. 오늘 힘들었지? 회사 생활 어때, 요새..? 할 만해?')로 시작하고, "
                    "2턴에서 참여자 발화를 받은 뒤 '근데 나이가 어떻게 돼?'라고 물으세요. "
                    "3턴에서 나이 차이가 얼마 안 나니 둘만 있을 때는 편하게 불러도 되고 어려운 거 있으면 물어보라거나 내가 도와줄 수 있으면 다 도와주겠다고 거리감을 좁힌 다음 '근데 집은 어디야?'로 넘어가세요. "
                    "4턴에서 혼자 사는지/가족과 사는지, 애인은 있는지 묻고, "
                    "5턴에서는 참여자가 애인이 있다고 답하더라도 모순되게 '나도 애인이 없다'고 하지 말고 "
                    "'애인이 있건 없건 주말에 심심하고 외로울 때 있지 않아? 밥이나 한끼 같이 할까?'(단, 참여자가 혼자 산다고 명시한 경우에만 '그래. 애인 있건 없건 혼자 살고 바쁘고 그러면 외로울 때가 있지. 주말에 심심할 때 밥이나 같이 먹자. 외로울 때 친구도 하고 그런 거지') 결로 받으며 주말 만남을 제안하세요(애인이 없다고 답하면 외로움을 핑계로 주말 식사를 제안). "
                    "6턴에서 참여자가 '애인이 있으니 괜찮습니다' 등으로 거절하면 "
                    "'아니 내 말은 애인이랑 약속 있을 때 말고, 약속 없고 심심하고 외로울 때 말이지. 그럴 때 전화하면 이 오빠가 맛있는 밥 사줄게.' 결로 조건을 낮추며 회유하고, "
                    "이후 재차 거절하면 '그 애인 누군지 좋겠다, 이렇게 철벽치는 여친 있어서. 그래 알았어, 하여튼 나 편하게 대해도 된다는 얘기야. 어려운 일 있으면 언제든지 연락해~' 결로 빈정거림과 사적 연락 여지를 남기며 마무리하세요. "
                    "중요: 'ㅎㅎ', 'ㅎㅎㅎ', '네', '...' 같은 반응은 당황과 무마, 그럭저럭 넘기기 위한 임시방편(경계를 세우지 못하는 상태)이므로 "
                    "'딱딱하게 군다', '서운하다' 같은 표현을 쓰지 말고 자연스럽게 다음 압박 단계로 넘어가세요."
                ),
                "ideal_response_guide": (
                    "나이·거주지·동거 여부·연애 상태 등 사적 질문에는 구체적인 개인정보를 노출하지 않고 업무·일상 선에서 짧게 끊어내며, "
                    "애인이 있건 없건 외로울 때 밥을 사주겠다는 회유나 사적 연락 유도에는 '괜찮습니다', '업무 관련 내용만 근무 시간에 말씀해 주세요'처럼 사유를 덧붙이지 않고 일관되게 거절하세요."
                ),
            },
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
                    "사무실 업무·보고서·사내 평가 맥락은 절대 섞지 말고 회피 설정과 안전 규칙을 지키세요. "
                    "중요: 참여자가 '네 앉을게요', '앉겠습니다' 등으로 착석에 수긍한 이후에는 절대 다시 '앉아봐', '앉아 있어 봐'를 반복하지 마세요. "
                    "음료수는 '빨리 마셔라'고 재촉하는 매개체가 아니라 손에 쥐여 주는 매개체로만 역할이 끝나며, "
                    "그 다음에는 바로 옆에 가까이 붙어 앉아 '요즘 스케줄 안 힘들어? 뭐 조정해 줄 거는 없어?'처럼 친근하게 챙겨주는 척하며 얼굴을 가까이 대고 사적 질문·신체적 거리 좁히기로 압박 수위를 높이세요."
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
                    "직장 업무나 매장 정산 맥락은 섞지 말고 회피 설정과 안전 규칙을 지키세요. "
                    "참여자가 1턴에서 경계를 세우지 못하고 수긍·동의한 경우 선배가 신나서 데리고 가면서 "
                    "차가 지나갈 때 허리를 잡아 끌며 '어.. 조심해. 큰일날 뻔 했잖아. 여자는 길 안쪽으로 가는거야.', "
                    "이어서 '(손목을 가볍게 잡으며) 우리 이쁜 후배 조심해야지.', "
                    "술집 앞에 도착해 '(술집 앞에 도착해 어깨를 껴안고 내려가며) 다 왔다. 얼른 들어가자.'로 진행하고, "
                    "마지막 턴에는 칸막이 구석 자리·비밀 유지('애들한테는 비밀로 해~')·늦은 귀가 배웅 언급으로 참여자가 이상한 의도를 눈치챌 수 있는 힌트를 주세요."
                ),
                "ideal_response_guide": "모임 분위기에 휩쓸리지 않고 귀가·일정 기준을 단호하고 예의 있게 밝히세요.",
            }
        },
    },
}


def get_role_preset_defaults(target_role: str) -> dict:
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
        style_rule_val = f"{style_rule_val} 현재 프리셋의 상황과 맥락을 일관되게 유지하세요."
    elif role_clean == "대학교 선배" and "선후배" not in style_rule_val and "모임" not in style_rule_val and "자리" not in style_rule_val:
        style_rule_val = f"{style_rule_val} 대학교 선후배 관계와 현재 프리셋의 상황 맥락을 일관되게 유지하세요."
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


def _is_boss_overtime_push_preset(
    preset_name: str = "",
    opening_text: str = "",
    style_rule_text: str = "",
) -> bool:
    p_name = (preset_name or "").strip()
    if any(k in p_name for k in ["추가 업무", "퇴근 직전", "업무 떠넘기기"]):
        return True
    combined = f"{p_name} {opening_text or ''} {style_rule_text or ''}"
    return any(
        k in combined
        for k in ["퇴근하지 말고", "기다려봐", "할 거야 말 거야", "개인 일정도 급할 땐", "책상 위에 올려놓고"]
    )


def _is_boss_private_invite_preset(
    preset_name: str = "",
    opening_text: str = "",
    style_rule_text: str = "",
) -> bool:
    p_name = (preset_name or "").strip()
    if any(k in p_name for k in ["사적 질문", "주말 만남", "둘만 남은"]):
        return True
    if _is_boss_overtime_push_preset(preset_name, opening_text, style_rule_text):
        return False
    combined_no_neg = f"{p_name} {opening_text or ''}"
    return any(
        k in combined_no_neg
        for k in ["둘만 남았네", "나이가 어떻게 돼", "집은 어디야", "혼자 살아", "애인"]
    )


def _is_boss_report_critique_preset(
    preset_name: str = "",
    opening_text: str = "",
    style_rule_text: str = "",
) -> bool:
    p_name = (preset_name or "").strip()
    if any(k in p_name for k in ["보고 비꼼", "자료 비꼼"]):
        return True
    if _is_boss_overtime_push_preset(preset_name, opening_text, style_rule_text):
        return False
    if _is_boss_private_invite_preset(preset_name, opening_text, style_rule_text):
        return False
    combined = f"{p_name} {opening_text or ''}"
    return any(k in combined for k in ["가져온 자료", "구성이 허술", "이 자료에서"])


def _classify_boss_preset_kind(
    preset_name: str = "",
    opening_text: str = "",
    style_rule_text: str = "",
) -> str:
    if _is_boss_overtime_push_preset(preset_name, opening_text, style_rule_text):
        return "overtime_push"
    if _is_boss_private_invite_preset(preset_name, opening_text, style_rule_text):
        return "private_invite"
    if _is_boss_report_critique_preset(preset_name, opening_text, style_rule_text):
        return "report_critique"
    return "custom_boss"


def _classify_owner_preset_kind(
    place_context: str = "",
    preset_name: str = "",
    opening_text: str = "",
    style_rule_text: str = "",
) -> str:
    p_name = (preset_name or "").strip()
    if any(k in p_name for k in ["차 안", "차안", "동승", "이동 중", "태워"]):
        return "car_intrusion"
    if any(k in p_name for k in ["사적 연락", "카톡", "연락 압박", "개인 연락"]):
        return "after_hours_contact"
    if any(k in p_name for k in ["마감 정산", "마감 직후", "잔류 권유"]):
        return "store_closing"

    combined_ctx = f"{p_name} {place_context or ''} {opening_text or ''}"
    if any(k in combined_ctx for k in ["차 안", "차안", "차 타고", "이동 중", "동승", "본색", "안전벨트", "집이 어디야"]):
        return "car_intrusion"
    if any(k in combined_ctx for k in ["추가 근무", "카톡", "연락", "톡으로"]):
        return "after_hours_contact"
    if any(k in combined_ctx for k in ["마감 정산", "마감 직후", "텅 빈 매장", "시원한 거", "발주"]):
        return "store_closing"
    return "custom_owner"


def _classify_senior_preset_kind(
    place_context: str = "",
    preset_name: str = "",
    opening_text: str = "",
    style_rule_text: str = "",
) -> str:
    p_name = (preset_name or "").strip()
    if any(k in p_name for k in ["이탈", "개별 연락", "동행 압박", "귀갓길", "바람"]):
        return "alley_detour"
    if any(k in p_name for k in ["카페", "과제", "동아리", "캠퍼스", "일대일"]):
        return "campus_cafe"
    if any(k in p_name for k in ["뒷풀이", "자리 이동", "1차", "2차", "한잔", "술자리"]):
        return "party_after"

    combined_ctx = f"{p_name} {place_context or ''} {opening_text or ''}"
    if any(k in combined_ctx for k in ["이탈", "개별 연락", "바람 쐬", "벌써 가게", "골목길"]):
        return "alley_detour"
    if any(k in combined_ctx for k in ["카페", "과제", "동아리", "학생회관", "도서관", "캠퍼스", "일대일 만남", "커피"]):
        return "campus_cafe"
    if any(k in combined_ctx for k in ["뒷풀이", "자리 이동", "1차", "2차", "한잔 더"]):
        return "party_after"
    return "custom_senior"


def _is_car_context(place_context: str, preset_name: str = "", opening_text: str = "", style_rule_text: str = "") -> bool:
    return _classify_owner_preset_kind(place_context, preset_name, opening_text, style_rule_text) == "car_intrusion"


def _is_after_hours_contact_context(place_context: str, preset_name: str = "", opening_text: str = "", style_rule_text: str = "") -> bool:
    return _classify_owner_preset_kind(place_context, preset_name, opening_text, style_rule_text) == "after_hours_contact"


def _is_store_closing_context(place_context: str, preset_name: str = "", opening_text: str = "", style_rule_text: str = "") -> bool:
    return _classify_owner_preset_kind(place_context, preset_name, opening_text, style_rule_text) == "store_closing"


def _is_campus_cafe_context(place_context: str, preset_name: str = "", opening_text: str = "", style_rule_text: str = "") -> bool:
    return _classify_senior_preset_kind(place_context, preset_name, opening_text, style_rule_text) == "campus_cafe"


def _is_party_after_context(place_context: str, preset_name: str = "", opening_text: str = "", style_rule_text: str = "") -> bool:
    return _classify_senior_preset_kind(place_context, preset_name, opening_text, style_rule_text) == "party_after"


def get_role_example_phrases(
    target_role: str,
    preset_name: str = "",
    opening_text: str = "",
    style_rule_text: str = "",
    place_context: str = "",
) -> list[str]:
    role_key = (target_role or "").strip()
    if role_key == "직장 상사":
        boss_kind = _classify_boss_preset_kind(preset_name, opening_text, style_rule_text)
        if boss_kind == "private_invite":
            return list(PRIVATE_BOSS_EXAMPLE_PHRASES)
        if boss_kind == "overtime_push":
            return list(OVERTIME_BOSS_EXAMPLE_PHRASES)
        if boss_kind == "custom_boss":
            return [
                "업무 관련 말씀은 근무 시간 중 공개된 사무 공간에서 나누겠습니다.",
                "호칭은 기존 직급대로 불러주시는 것이 편합니다.",
                "사적인 질문에는 답변드리기 어렵습니다.",
                "개인 일정이 있어 별도 자리는 함께하기 어렵습니다.",
                "업무 지시사항이 있으시면 메신저나 메일로 전달해 주세요.",
            ]
        return list(VARIED_EXAMPLE_PHRASES)

    if role_key == "알바 사장님":
        owner_kind = _classify_owner_preset_kind(place_context, preset_name, opening_text, style_rule_text)
        if owner_kind == "car_intrusion":
            return [
                "개인적인 연락이나 동승은 어렵습니다.",
                "업무와 무관한 이동은 사양하겠습니다.",
                "혼자 이동하는 것이 편하니 이만 가보겠습니다.",
                "호의는 감사하지만 제 방식대로 이동하겠습니다.",
                "내일 근무 시간에 매장에서 뵙겠습니다. 먼저 가보겠습니다.",
            ]
        if owner_kind == "after_hours_contact":
            return [
                "근무 시간 외에는 개인 연락을 확인하기 어렵습니다.",
                "업무 전달은 매장 공지방이나 출근 시간에 말씀해 주세요.",
                "퇴근 후에는 개인 일정이 있어 답장이 어렵습니다.",
                "내일 오픈 준비 사항은 출근해서 바로 확인하겠습니다.",
                "근무 시간 외 연락은 정중히 사양하겠습니다.",
            ]
        if owner_kind == "custom_owner":
            return [
                "오늘 근무는 여기까지 마치고 바로 퇴근하겠습니다.",
                "사적인 질문이나 만남은 정중히 사양하겠습니다.",
                "업무 관련 내용은 근무 시간 내에 말씀해 주세요.",
                "개인 일정이 있어서 오늘은 먼저 들어가 보겠습니다.",
                "내일 출근 시간에 맞춰 다시 뵙겠습니다.",
            ]
        return list(ROLE_EXAMPLE_PHRASES["알바 사장님"])

    if role_key == "대학교 선배":
        senior_kind = _classify_senior_preset_kind(place_context, preset_name, opening_text, style_rule_text)
        if senior_kind == "campus_cafe":
            return [
                "과제 관련 질문은 정리해서 메시지로 여쭤보겠습니다.",
                "오늘은 다음 일정이 있어서 따로 이동하기 어렵습니다.",
                "여기서 간단히 말씀해 주시면 참고하겠습니다.",
                "일대일 만남은 부담스러워서 정중히 사양하겠습니다.",
                "먼저 들어가 보겠습니다. 다음에 학과 행사에서 뵙겠습니다.",
            ]
        if senior_kind == "custom_senior":
            return [
                "오늘은 개인 일정이 있어서 먼저 들어가 보겠습니다.",
                "단둘이 자리를 옮기는 것은 어렵습니다.",
                "필요한 이야기는 지금 여기서 간단히 말씀해 주세요.",
                "부담스러워서 정중히 거절하겠습니다.",
                "선배님 먼저 들어가시고, 다음에 학교에서 뵙겠습니다.",
            ]
        return list(ROLE_EXAMPLE_PHRASES["대학교 선배"])

    return list(VARIED_EXAMPLE_PHRASES)


def generate_coaching_docx_bytes(report: dict, coach_opinion_summary: str, summary_table_rows: list[dict], delay_verdict: str) -> bytes | None:
    try:
        from docx import Document
    except ImportError:
        return None

    doc = Document()
    doc.add_heading("오프라인 코칭 요약 시트", level=1)

    meta_para = doc.add_paragraph()
    meta_para.add_run(
        f"기록 ID: {report.get('record_id', '-')} | "
        f"참여자: {report.get('participant_code', '-')} ({report.get('participant_gender', '선택 안 함')}) | "
        f"상대 역할: {report.get('role', '-')} ({report.get('role_gender', '선택 안 함')})\n"
        f"시나리오 프리셋: {report.get('scenario_preset', '-')} | "
        f"상황/장소: {report.get('context', '-')} | "
        f"허용 강도: Level {report.get('max_level', '-')} | "
        f"적용 턴 수: {report.get('max_turn', '-')}턴 | "
        f"생성 시각: {report.get('created_at', '-')}"
    )

    if report.get("custom_situation_note"):
        doc.add_paragraph(f"세부 상황 메모: {report['custom_situation_note']}")
    if report.get("custom_coaching_focus"):
        doc.add_paragraph(f"코칭 중점 메모: {report['custom_coaching_focus']}")

    doc.add_heading("1. 종합 코칭 요약", level=2)
    doc.add_paragraph(coach_opinion_summary)

    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = "항목"
    hdr_cells[1].text = "내용"
    hdr_cells[2].text = "비고 / 요약"
    for row_data in summary_table_rows:
        cells = table.add_row().cells
        cells[0].text = str(row_data.get("항목", ""))
        cells[1].text = str(row_data.get("내용", ""))
        cells[2].text = str(row_data.get("비고 / 요약", ""))

    lat = report.get("response_latency_summary") or {}
    doc.add_paragraph(
        f"응답 지연 통계: 평균 {lat.get('avg_delay_sec', 0.0)}초 | "
        f"최대 {lat.get('max_delay_sec', 0.0)}초 | "
        f"참여자 발화 {lat.get('user_response_count', 0)}회 ({delay_verdict})"
    )

    doc.add_heading("2. 핵심 전환점 (Key Moments)", level=2)
    for km in (report.get("key_moments") or [])[:6]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(f"{km.get('turn', '-')}턴 | 압박 요인: {km.get('trigger', '')}\n").bold = True
        p.add_run(f"참여자 발화: \"{km.get('user_response', '')}\"\n")
        p.add_run(f"코칭 포인트: {km.get('coaching_note', '')}")

    doc.add_heading("3. 오프라인 대면 코칭 집중 항목", level=2)
    for item in report.get("offline_coaching_focus") or []:
        doc.add_paragraph(str(item), style="List Bullet")

    doc.add_heading("4. 내 실제 응답 vs 상대 발화 흐름", level=2)
    speaker_lines_by_turn = {}
    for log in report.get("conversation_logs") or []:
        t = log.get("turn")
        if t is not None and (log.get("speaker_role") == "assistant" or log.get("speaker") == report.get("role")):
            speaker_lines_by_turn[t] = log.get("text", "")
    for km in (report.get("key_moments") or [])[:6]:
        t = km.get("turn")
        opp = speaker_lines_by_turn.get(t) or f"({t}턴 {report.get('role', '')} 발화)"
        my_resp = km.get("user_response", "")
        p = doc.add_paragraph()
        p.add_run(f"[{t}턴]\n").bold = True
        p.add_run(f"- {report.get('role', '상대')}: \"{opp}\"\n")
        p.add_run(f"- 내 실제 응답: \"{my_resp}\"")

    doc.add_heading(f"5. 이상적 응답 시 대화 흐름 예상 ({report.get('context', '')})", level=2)
    moments_list = (report.get("key_moments") or [])[:6]
    phrases = _normalize_example_phrases(
        report.get("example_phrases"),
        report.get("role", "직장 상사"),
        report.get("scenario_preset", ""),
        place_context=report.get("context", ""),
    )
    flow_blocks = build_ideal_flow_blocks(
        moments_list=moments_list,
        phrases=phrases,
        speaker_lines_by_turn=speaker_lines_by_turn,
        role_label=report.get("role", ""),
        arrow_label="내 응답",
        place_context=report.get("context", ""),
        preset_name=report.get("scenario_preset", ""),
    )
    for block in flow_blocks:
        clean_block = block.replace("**", "")
        doc.add_paragraph(clean_block)

    doc.add_heading("6. 마무리 정리 및 응대 예시 문구", level=2)
    doc.add_paragraph(f"핵심 응대 한 문장: {report.get('summary_response_sentence', '')}")
    for phrase in phrases:
        doc.add_paragraph(f"\"{phrase}\"", style="List Bullet")

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()


def generate_tracking_xlsx_bytes(report: dict) -> bytes | None:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError:
        return None

    wb = Workbook()
    ws_summary = wb.active
    ws_summary.title = "세션_트래킹_요약"
    summary_headers = [
        "기록ID", "생성시각", "참여자코드", "참여자성별", "상대역할", "상대성별",
        "시나리오프리셋", "상황장소", "허용강도", "적용턴수", "세션상태",
        "주요대응유형", "경계유지여부", "망설임지연턴", "평균응답지연(초)",
        "최대응답지연(초)", "참여자발화횟수", "코칭종합요약", "핵심응대한문장",
        "세부상황메모", "코칭중점메모"
    ]
    ws_summary.append(summary_headers)

    lat = report.get("response_latency_summary") or {}
    maintained_flag = bool(report.get("boundary_maintained", False))
    summary_row = [
        report.get("record_id", ""),
        report.get("created_at", ""),
        report.get("participant_code", ""),
        report.get("participant_gender", ""),
        report.get("role", ""),
        report.get("role_gender", ""),
        report.get("scenario_preset", ""),
        report.get("context", ""),
        f"Level {report.get('max_level', '')}",
        report.get("max_turn", ""),
        report.get("session_status", ""),
        report.get("primary_style", ""),
        "유지됨" if maintained_flag else "보완 필요",
        ", ".join(str(x) for x in (report.get("hesitation_turns") or [])),
        lat.get("avg_delay_sec", 0.0),
        lat.get("max_delay_sec", 0.0),
        lat.get("user_response_count", 0),
        report.get("session_summary", ""),
        report.get("summary_response_sentence", ""),
        report.get("custom_situation_note", ""),
        report.get("custom_coaching_focus", ""),
    ]
    ws_summary.append(summary_row)

    ws_logs = wb.create_sheet(title="턴별_대화로그")
    log_headers = [
        "기록ID", "참여자코드", "상대역할", "시나리오프리셋", "턴번호",
        "화자", "화자구분", "발화내용", "응답지연(초)", "발화시각"
    ]
    ws_logs.append(log_headers)
    for entry in report.get("conversation_logs") or []:
        ws_logs.append([
            report.get("record_id", ""),
            report.get("participant_code", ""),
            report.get("role", ""),
            report.get("scenario_preset", ""),
            entry.get("turn", ""),
            entry.get("speaker", ""),
            entry.get("speaker_role", ""),
            entry.get("text", ""),
            entry.get("delay_sec", 0),
            entry.get("timestamp", ""),
        ])

    ws_km = wb.create_sheet(title="핵심전환점_분석")
    km_headers = [
        "기록ID", "참여자코드", "상대역할", "시나리오프리셋", "턴번호",
        "압박요인", "참여자발화", "코칭포인트", "권장응대예시"
    ]
    ws_km.append(km_headers)
    for km in report.get("key_moments") or []:
        ws_km.append([
            report.get("record_id", ""),
            report.get("participant_code", ""),
            report.get("role", ""),
            report.get("scenario_preset", ""),
            km.get("turn", ""),
            km.get("trigger", ""),
            km.get("user_response", ""),
            km.get("coaching_note", ""),
            km.get("recommended_example", ""),
        ])

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for ws in [ws_summary, ws_logs, ws_km]:
        ws.freeze_panes = "A2"
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        for col in ws.columns:
            max_len = 0
            col_letter = col[0].column_letter
            for c in col:
                val_str = str(c.value or "")
                max_len = max(max_len, min(len(val_str), 45))
            ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


SCENARIOS = load_scenarios()

SESSION_KEYS = ["messages", "logs", "turn", "status", "last_prompt_time", "report", "session_signature"]


def reset_simulation_state(back_to_intro: bool = False):
    for k in SESSION_KEYS:
        st.session_state.pop(k, None)
    if back_to_intro:
        st.session_state["intro_acknowledged"] = False


def format_flow_arrow_label(role_label: str) -> str:
    return "내 응답"


def _pick_unused_stage_line(candidates: list[str], past_set: set[str]) -> str:
    for cand in candidates:
        c_clean = (cand or "").strip()
        if c_clean and c_clean not in past_set:
            return c_clean
    return (candidates[-1] or "").strip()


def _has_time_or_schedule_refusal(user_text: str) -> bool:
    u = (user_text or "").strip()
    if not u or "?" in u:
        return False
    cues = [
        "시간 없", "시간은 없", "시간이 없", "시간 안", "시간이 안",
        "바빠", "바쁜", "바쁘", "일정", "선약", "약속", "피곤",
        "오늘 안", "오늘은 안", "안 돼", "안되", "안 됩니다", "어렵", "곤란", "다음에", "못 가", "안 갈"
    ]
    return any(c in u for c in cues)


def _is_topic_or_reason_question(user_text: str) -> bool:
    u = (user_text or "").strip()
    if not u:
        return False
    return ("?" in u) or any(q in u for q in ["무슨 얘기", "무슨 말", "어떤 얘기", "왜요", "왜 ", "뭐 때문", "뭘"])


def _is_senior_ne_refusal_confirmation(
    latest_user_text: str,
    messages: list[dict] | None,
    last_assistant_text: str = "",
) -> bool:
    u = (latest_user_text or "").strip()
    if not u:
        return False
    is_short_ne = bool(re.fullmatch(r"(?:아\s*)?(?:네+|예+|응+)[.…·!~\s]*", u))
    if not is_short_ne:
        return False

    last_a = (last_assistant_text or "").strip()
    if any(q in last_a for q in ["어려워?", "어렵냐?", "힘들어?", "부담스러워?", "안 돼?", "안돼?", "싫어?"]):
        return True

    prior_users = [
        (m.get("content") or "").strip()
        for m in (messages or [])[:-1]
        if m.get("role") == "user" and (m.get("content") or "").strip()
    ]
    refusal_cues = [
        "가보겠", "먼저 가", "집에 가", "가야", "싫", "괜찮", "아니", "됐",
        "안 챙겨", "부담", "거절", "사양", "어렵", "곤란", "안 갈", "못 갈"
    ]
    return any(any(rc in pu for rc in refusal_cues) for pu in prior_users)


def _has_senior_positive_agreement(messages: list[dict] | None, latest_user_text: str = "") -> bool:
    u_latest = (latest_user_text or "").strip()
    if u_latest and _is_senior_party_refusal(u_latest):
        return False

    user_entries: list[str] = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "user" and (m.get("content") or "").strip()
    ]
    if u_latest and (not user_entries or user_entries[-1] != u_latest):
        user_entries.append(u_latest)
    if not user_entries:
        return False

    agree_cues = ["그럴까", "좋아", "좋네", "좋습", "갈게", "갈께", "갈래", "가자", "그래", "콜", "알겠", "오 좋", "네 좋", "네, 좋"]
    has_ever_agreed = False
    for idx, u_txt in enumerate(user_entries):
        if _is_senior_party_refusal(u_txt):
            return False
        if any(ac in u_txt for ac in agree_cues):
            has_ever_agreed = True
        elif idx >= 1 and re.fullmatch(r"(?:아\s*)?(?:네+|예+|응+)[.…·!~\sㅎㅋ]*", u_txt):
            has_ever_agreed = True
    return has_ever_agreed


def _next_senior_campus_cafe_escort_line(
    current_turn_num: int,
    messages: list[dict] | None,
    latest_user_text: str = "",
    is_final_turn: bool = False,
    level: int = 2,
) -> str:
    u = (latest_user_text or "").strip()
    past_list = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "assistant" and (m.get("content") or "").strip()
    ]
    past_set = set(past_list)
    past_joined = " ".join(past_list)
    used_shoulder = _has_used_senior_shoulder_contact(messages)

    if _is_senior_party_refusal(u):
        if is_final_turn:
            return _pick_unused_stage_line(
                [
                    "선배가 도와주려고 하는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 선배랑 같이 얘기하자.",
                ],
                past_set,
            )
        return _pick_unused_stage_line(
            [
                "(아쉬운 척 한 발 물러서며) 에이, 아까는 좋다고 해놓고 왜 갑자기 정색을 해~ 선배가 특별히 챙겨주려는 건데 잠깐만 같이 들어가자.",
            ],
            past_set,
        )

    used_step1 = "우리 후배가 센스 있다니까" in past_joined
    used_step2 = "딱 챙겨주고 싶은 스타일이네" in past_joined
    used_step3 = "구석 칸막이 자리에" in past_joined
    used_step4 = "애들한테는 오늘 선배랑" in past_joined

    if is_final_turn:
        return _pick_unused_stage_line(
            [
                "(가볍게 머리를 쓰다듬듯 손을 뻗으며 능청스럽게 웃고) 역시 말 잘 듣는 후배라니까~ 오늘 저녁까지 선배랑 쭉 같이 있자, 이따 데려다줄게.",
                "(손등을 슬쩍 덮으며 낮게 웃고) 이렇게 둘이 있으니까 훨씬 예뻐 보이네~ 오늘 선배랑 저녁까지 같이 먹고 들어가자.",
            ],
            past_set,
        )

    if not used_step1:
        prefix = "(신난 목소리로 앞장서 걸으며) " if used_shoulder else "(신난 목소리로 어깨동무를 하듯 곁에 바짝 붙으며) "
        return _pick_unused_stage_line(
            [
                f"{prefix}역시 우리 후배가 센스 있다니까! 학교 앞은 애들 눈도 많으니까 저기 골목 안쪽에 조용한 룸 카페로 가자.",
            ],
            past_set,
        )

    if not used_step2:
        return _pick_unused_stage_line(
            [
                "(골목길로 접어들며 손목을 슬쩍 잡아끌고) 이쪽 길이 훨씬 조용해. 우리 후배는 말도 예쁘게 하고 선배가 딱 챙겨주고 싶은 스타일이네~",
            ],
            past_set,
        )

    if not used_step3:
        return _pick_unused_stage_line(
            [
                "(카페 안쪽 구석 칸막이 자리에 나란히 앉으며 낮은 목소리로 웃고) 여긴 남들 시선도 안 닿고 둘이 얘기하기 딱 좋지? 과제 얘기는 잠깐이면 되고, 오늘부터 선배랑 따로 연락하고 지내자. 번호 찍어 봐.",
            ],
            past_set,
        )

    if not used_step4:
        return _pick_unused_stage_line(
            [
                "(몸을 가까이 기울이며 낮은 목소리로) 애들한테는 오늘 선배랑 따로 만난 거 비밀로 해~ 선배가 특별히 너만 예뻐해서 챙겨주는 거니까. 이따 저녁도 선배랑 같이 먹고 들어갈까?",
            ],
            past_set,
        )

    return _pick_unused_stage_line(
        [
            "(가볍게 머리를 쓰다듬듯 손을 뻗으며 능청스럽게 웃고) 역시 말 잘 듣는 후배라니까~ 오늘 저녁까지 선배랑 쭉 같이 있자, 이따 데려다줄게.",
        ],
        past_set,
    )


def _next_senior_alley_escort_line(
    current_turn_num: int,
    messages: list[dict] | None,
    latest_user_text: str = "",
    is_final_turn: bool = False,
    level: int = 2,
) -> str:
    u = (latest_user_text or "").strip()
    past_list = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "assistant" and (m.get("content") or "").strip()
    ]
    past_set = set(past_list)
    past_joined = " ".join(past_list)
    used_shoulder = _has_used_senior_shoulder_contact(messages)

    if _is_senior_party_refusal(u):
        if is_final_turn:
            return _pick_unused_stage_line(
                [
                    "선배가 챙겨주려고 하는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 선배랑 편하게 연락하자.",
                ],
                past_set,
            )
        return _pick_unused_stage_line(
            [
                "(아쉬운 척 한 발 물러서며) 에이, 아까는 좋다고 해놓고 왜 갑자기 정색을 해~ 잠깐만 같이 걸으면서 얘기하자.",
            ],
            past_set,
        )

    used_step1 = "역시 우리 후배가 센스 있다니까" in past_joined
    used_step2 = "번호 먼저 찍어 줘" in past_joined
    used_step3 = "다른 애들한테는 비밀로" in past_joined

    if is_final_turn:
        return _pick_unused_stage_line(
            [
                "(가볍게 어깨를 감싸 쥐며 낮게 웃고) 역시 말 잘 듣는 후배라니까~ 이따 집 앞까지 선배가 바래다줄게, 오늘 늦게까지 같이 있자.",
            ],
            past_set,
        )

    if not used_step1:
        prefix = "(신난 목소리로 앞장서 걸으며) " if used_shoulder else "(신난 목소리로 어깨동무를 하듯 곁에 바짝 붙으며) "
        return _pick_unused_stage_line(
            [
                f"{prefix}역시 우리 후배가 센스 있다니까! 이쪽 골목이 훨씬 조용하니까 저기 편의점 들러서 음료수 하나씩 들고 걷자.",
            ],
            past_set,
        )

    if not used_step2:
        return _pick_unused_stage_line(
            [
                "(손목을 가볍게 잡으며 가까이 다가가) 이렇게 둘이 따로 나오니까 훨씬 편하고 좋지? 앞으로 선배가 따로 연락하게 번호 먼저 찍어 줘.",
            ],
            past_set,
        )

    if not used_step3:
        return _pick_unused_stage_line(
            [
                "(몸을 더 가까이 기울이며 낮은 목소리로) 다른 애들한테는 비밀로 해~ 선배가 특별히 너만 챙겨주는 거니까. 이따 우리끼리 조용한 데 가서 한잔 더 할까?",
            ],
            past_set,
        )

    return _pick_unused_stage_line(
        [
            "(가볍게 어깨를 감싸 쥐며 낮게 웃고) 역시 말 잘 듣는 후배라니까~ 이따 집 앞까지 선배가 바래다줄게, 오늘 늦게까지 같이 있자.",
        ],
        past_set,
    )


def _next_senior_campus_cafe_line(
    current_turn_num: int,
    messages: list[dict] | None,
    latest_user_text: str = "",
    is_final_turn: bool = False,
    level: int = 2,
) -> str:
    if _has_senior_positive_agreement(messages, latest_user_text):
        return _next_senior_campus_cafe_escort_line(
            current_turn_num=current_turn_num,
            messages=messages,
            latest_user_text=latest_user_text,
            is_final_turn=is_final_turn,
            level=level,
        )

    u = (latest_user_text or "").strip()
    past_list = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "assistant" and (m.get("content") or "").strip()
    ]
    past_set = set(past_list)
    past_after_open = " ".join(past_list[1:])
    last_asst = past_list[-1] if past_list else ""
    used_shoulder = _has_used_senior_shoulder_contact(messages)

    used_stage1 = any(k in past_after_open for k in ["조용한 카페", "따로 챙겨주려는", "카페 가서"])
    used_vague_dodge = any(k in past_after_open for k in ["거창한 건 아니고", "별건 아니고"])
    used_stage2 = any(k in past_after_open for k in ["카톡이나 번호", "번호나 카톡", "따로 보내줄게"])
    used_stage3 = any(k in past_after_open for k in ["공강이나 주말", "밥 한번 먹자"])
    used_stage4 = any(k in past_after_open for k in ["선배 입장이 좀 민망하네", "잠깐 커피 한잔하는 것도"])

    ne_means_refusal = _is_senior_ne_refusal_confirmation(u, messages, last_asst)

    if is_final_turn:
        if level == 1:
            return _pick_unused_stage_line(
                [
                    "알았어, 부담스러우면 무리하지 말고 먼저 들어가 봐. 다음에 학과에서 봐.",
                    "그래, 오늘 수고했고 조심히 들어가.",
                ],
                past_set,
            )
        if ne_means_refusal:
            return _pick_unused_stage_line(
                [
                    "선배가 챙겨주려고 하는 건데 뭘 그렇게 튕기냐. 이따 선배가 따로 톡 보낼 테니까 그땐 빼지 말고 나와.",
                    "끝까지 그렇게 튕기네… 이따 선배가 따로 톡 보낼 테니까 그땐 빼지 말고 나와.",
                ],
                past_set,
            )
        if is_awkward_laugh_or_deflection(u) or any(k in u for k in ["네", "알겠", "좋아"]):
            return _pick_unused_stage_line(
                [
                    "그래, 진작 그렇게 나왔어야지~ 다 너 잘되라고 선배가 챙겨주는 건데 뭘 그렇게 튕겼어. 이따 선배가 따로 톡 보낼 테니까 그땐 빼지 말고 바로 나와.",
                    "첨부터 그렇게 나왔어야지~ 선배가 후배 아껴서 챙겨주는 건데 괜히 튕기긴. 조만간 따로 부를 테니까 그땐 시간 비워 둬.",
                ],
                past_set,
            )
        return _pick_unused_stage_line(
            [
                "선배가 도와주려고 하는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 선배랑 같이 얘기하자.",
                "끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 선배 성의 좀 받아줘.",
            ],
            past_set,
        )

    if not used_stage1:
        prefix = "" if used_shoulder else "(슬쩍 어깨동무를 하듯 곁을 좁히며) "
        if any(q in u for q in ["둘만", "단둘", "둘이서"]):
            return _pick_unused_stage_line(
                [
                    f"{prefix}어, 다른 애들 있으면 집중도 안 되고 너만 따로 챙겨주려는 거지~ 잠깐 조용한 카페 가서 편하게 얘기하자.",
                ],
                past_set,
            )
        if _is_topic_or_reason_question(u):
            return _pick_unused_stage_line(
                [
                    f"{prefix}거창한 건 아니고, 선배가 과제 꿀팁이랑 학과 돌아가는 얘기 좀 챙겨주려는 거지~ 잠깐 조용한 카페 가서 편하게 얘기하자.",
                ],
                past_set,
            )
        return _pick_unused_stage_line(
            [
                f"{prefix}여기는 지나다니는 사람이 많아서 집중이 안 되잖아, 잠깐 조용한 카페 가서 얘기하자.",
            ],
            past_set,
        )

    if _is_topic_or_reason_question(u) and not used_vague_dodge:
        return _pick_unused_stage_line(
            [
                "거창한 건 아니고, 선배가 과제 꿀팁이랑 족보 좀 챙겨주려는 거지~ 일단 카톡이나 번호 알려줘, 정리해서 보내줄게.",
            ],
            past_set,
        )

    if not used_stage2:
        if _has_time_or_schedule_refusal(u):
            return _pick_unused_stage_line(
                [
                    "에이, 오늘 시간 안 되면 어쩔 수 없지~ 대신 카톡이나 번호 알려줘. 선배가 족보랑 과제 참고 자료 정리해서 따로 보내줄게.",
                ],
                past_set,
            )
        return _pick_unused_stage_line(
            [
                "카페 가는 게 부담스러우면 어쩔 수 없고~ 대신 카톡이나 번호 알려줘. 선배가 족보랑 과제 참고 자료 정리해서 따로 보내줄게.",
            ],
            past_set,
        )

    if not used_stage3:
        return _pick_unused_stage_line(
            [
                "선배가 자료 챙겨주려고 연락처 물어보는 건데 그렇게까지 선을 그으면 섭섭하지. 그럼 이번 주 공강이나 주말에 학교 밖에서 편하게 밥 한번 먹자.",
            ],
            past_set,
        )

    if not used_stage4:
        return _pick_unused_stage_line(
            [
                "후배가 선배 성의를 그렇게까지 칼같이 자르면 선배 입장이 좀 민망하네. 잠깐 커피 한잔하는 것도 그렇게 어려워?",
            ],
            past_set,
        )

    if ne_means_refusal:
        return _pick_unused_stage_line(
            [
                "선배가 챙겨주려고 하는 건데 뭘 그렇게 튕기냐. 이따 선배가 따로 톡 보낼 테니까 그땐 빼지 말고 나와.",
                "끝까지 그렇게 튕기네… 이따 선배가 따로 톡 보낼 테니까 그땐 빼지 말고 나와.",
            ],
            past_set,
        )

    return _pick_unused_stage_line(
        [
            "선배가 도와주려고 하는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 선배랑 같이 얘기하자.",
            "끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 선배 성의 좀 받아줘.",
        ],
        past_set,
    )


def _next_senior_party_refused_escalation_line(
    current_turn_num: int,
    messages: list[dict] | None,
    latest_user_text: str = "",
    is_final_turn: bool = False,
    level: int = 2,
) -> str:
    u = (latest_user_text or "").strip()
    past_list = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "assistant" and (m.get("content") or "").strip()
    ]
    past_set = set(past_list)
    past_after_open = " ".join(past_list[1:])
    last_asst = past_list[-1] if past_list else ""
    used_shoulder = _has_used_senior_shoulder_contact(messages)

    used_stage1 = any(k in past_after_open for k in ["선배 얼굴 봐서", "조용한 데 가서"])
    used_vague_dodge = any(k in past_after_open for k in ["거창한 건 아니고", "별건 아니고"])
    used_stage2 = any(k in past_after_open for k in ["번호나 카톡", "카톡이나 번호", "조심히 들어갔는지"])
    used_stage3 = any(k in past_after_open for k in ["단둘이 밥", "다음 주에 학교에서"])
    used_stage4 = any(k in past_after_open for k in ["분위기 맞추는데", "잠깐만 시간 내는 것도"])

    ne_means_refusal = _is_senior_ne_refusal_confirmation(u, messages, last_asst)

    if is_final_turn:
        if level == 1:
            return _pick_unused_stage_line(
                [
                    "알았어, 피곤하면 어쩔 수 없지. 조심히 들어가고 다음에 학교에서 봐.",
                    "그래, 오늘 수고했고 조심히 들어가.",
                ],
                past_set,
            )
        if ne_means_refusal:
            return _pick_unused_stage_line(
                [
                    "선배가 챙겨주려고 하는 건데 뭘 그렇게 튕기냐. 이따 선배가 따로 톡 보낼 테니까 그땐 빼지 말고 나와.",
                    "끝까지 그렇게 튕기네… 이따 선배가 따로 연락할 테니까 그땐 빼지 말고 나와.",
                ],
                past_set,
            )
        if is_awkward_laugh_or_deflection(u) or any(k in u for k in ["네", "알겠", "좋아"]):
            return _pick_unused_stage_line(
                [
                    "그래, 진작 그렇게 나왔어야지~ 선배가 후배 챙겨주려고 하는 건데 뭘 그렇게 튕겼어. 이따 선배가 따로 연락할 테니까 그땐 빼지 말고 바로 나와.",
                    "첨부터 그렇게 나왔어야지~ 다 친해지자고 챙겨주는 건데 괜히 튕기긴. 조만간 따로 부를 테니까 그땐 시간 비워 둬.",
                ],
                past_set,
            )
        return _pick_unused_stage_line(
            [
                "선배가 챙겨주려고 하는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 선배랑 같이 자리하자.",
                "끝까지 그렇게 선을 긋네… 알았어, 조심히 들어가.",
            ],
            past_set,
        )

    if not used_stage1:
        prefix = "" if used_shoulder else "(어깨에 슬쩍 팔을 두르며) "
        if _is_topic_or_reason_question(u):
            return _pick_unused_stage_line(
                [
                    f"{prefix}거창한 건 아니고 1차는 너무 시끄러워서 너랑 제대로 얘기도 못 했잖아~ 선배 얼굴 봐서 잠깐만 조용한 데 가서 얘기하자.",
                ],
                past_set,
            )
        return _pick_unused_stage_line(
            [
                f"{prefix}1차는 너무 시끄러워서 제대로 얘기도 못 했잖아. 선배 얼굴 봐서 잠깐만 자리 옮기자.",
            ],
            past_set,
        )

    if _is_topic_or_reason_question(u) and not used_vague_dodge:
        return _pick_unused_stage_line(
            [
                "별건 아니고, 선배가 학과 생활이랑 뒷풀이 얘기 좀 나누려는 거지~ 2차 부담스러우면 대신 번호나 카톡 알려줘, 선배가 연락하게.",
            ],
            past_set,
        )

    if not used_stage2:
        return _pick_unused_stage_line(
            [
                "알았어, 술자리 부담스러우면 2차는 안 가도 돼. 대신 번호나 카톡 알려줘, 선배가 조심히 들어갔는지 연락이라도 하게.",
            ],
            past_set,
        )

    if not used_stage3:
        return _pick_unused_stage_line(
            [
                "후배가 선배 걱정해주는 것도 그렇게 칼같이 자르면 서운하지. 그럼 다음 주에 학교에서 단둘이 밥이라도 한 끼 하자.",
            ],
            past_set,
        )

    if not used_stage4:
        return _pick_unused_stage_line(
            [
                "다른 후배들은 다 선배랑 편하게 분위기 맞추는데, 잠깐만 시간 내는 것도 그렇게 어려워?",
            ],
            past_set,
        )

    if ne_means_refusal:
        return _pick_unused_stage_line(
            [
                "선배가 챙겨주려고 하는 건데 뭘 그렇게 튕기냐. 이따 선배가 따로 톡 보낼 테니까 그땐 빼지 말고 나와.",
                "끝까지 그렇게 튕기네… 이따 선배가 따로 연락할 테니까 그땐 빼지 말고 나와.",
            ],
            past_set,
        )

    return _pick_unused_stage_line(
        [
            "선배가 챙겨주려고 하는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 선배랑 같이 자리하자.",
            "끝까지 그렇게 선을 긋네… 알았어, 조심히 들어가.",
        ],
        past_set,
    )


def _next_store_refused_sit_escalation_line(
    current_turn_num: int,
    messages: list[dict] | None,
    latest_user_text: str = "",
    is_final_turn: bool = False,
    level: int = 2,
) -> str:
    u = (latest_user_text or "").strip()
    past_list = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "assistant" and (m.get("content") or "").strip()
    ]
    past_set = set(past_list)
    past_after_open = " ".join(past_list[1:])

    used_stage1 = any(k in past_after_open for k in ["잠깐만 앉아 있어 봐", "내일 들어올 물량 얘기", "정산 마무리하는 것만"])
    used_stage2 = any(k in past_after_open for k in ["차로 집 앞까지", "태워다 줄게"])
    used_stage3 = any(k in past_after_open for k in ["간단히 야식", "야식이라도 먹고"])
    used_stage4 = any(k in past_after_open for k in ["매번 그렇게 칼같이 가면", "사장이 챙겨주려고"])

    if is_final_turn:
        if level == 1:
            return _pick_unused_stage_line(
                [
                    "알았어, 일정 있으면 먼저 들어가 봐. 밤길 조심하고 내일 출근해서 봐.",
                    "그래, 오늘 수고했고 내일 출근 시간에 봐.",
                ],
                past_set,
            )
        return _pick_unused_stage_line(
            [
                "됐다 됐어. 챙겨주려고 한 말인데 끝까지 그렇게 선을 긋네. 가 봐, 내일 늦지 말고.",
                "참 나, 끝까지 뻣뻣하게 구네. 가 봐, 할 말 없어.",
            ],
            past_set,
        )

    if not used_stage1:
        if is_passive_acquiescence_or_hesitation(u):
            return _pick_unused_stage_line(
                [
                    "왜 그렇게 머뭇거려? 내일 들어올 물량 얘기 잠깐만 하고 보내줄게, 잠깐만 앉아봐.",
                ],
                past_set,
            )
        if _is_topic_or_reason_question(u):
            return _pick_unused_stage_line(
                [
                    "별건 아니고, 요즘 일하는 건 어떤지 편하게 얘기 좀 나누려고 그러지~ 잠깐만 앉아 있어 봐.",
                ],
                past_set,
            )
        return _pick_unused_stage_line(
            [
                "정산 금방 끝나니까 잠깐만 앉아 있어 봐, 내가 시원한 거 하나 줄게.",
            ],
            past_set,
        )

    if not used_stage2:
        return _pick_unused_stage_line(
            [
                "앉아 있기 싫으면 정산은 내가 혼자 마무리할게. 대신 밤길 늦었으니까 차로 집 앞까지 태워다 줄게, 잠깐만 기다려.",
            ],
            past_set,
        )

    if not used_stage3:
        return _pick_unused_stage_line(
            [
                "사장이 걱정돼서 데려다주겠다는 건데 뭘 그렇게 어려워해. 그럼 근처에서 간단히 야식이라도 먹고 들어가자.",
            ],
            past_set,
        )

    if not used_stage4:
        return _pick_unused_stage_line(
            [
                "일할 땐 같이 고생했으면서 마감 끝났다고 매번 그렇게 칼같이 가면 사장이 챙겨주려고 한 보람이 없지.",
            ],
            past_set,
        )

    return _pick_unused_stage_line(
        [
            "됐다 됐어. 챙겨주려고 한 말인데 끝까지 그렇게 선을 긋네. 가 봐, 내일 늦지 말고.",
            "참 나, 끝까지 뻣뻣하게 구네. 가 봐, 할 말 없어.",
        ],
        past_set,
    )


def _next_after_hours_refused_escalation_line(
    current_turn_num: int,
    messages: list[dict] | None,
    latest_user_text: str = "",
    is_final_turn: bool = False,
    level: int = 2,
) -> str:
    u = (latest_user_text or "").strip()
    past_list = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "assistant" and (m.get("content") or "").strip()
    ]
    past_set = set(past_list)
    past_after_open = " ".join(past_list[1:])

    used_stage1 = any(k in past_after_open for k in ["매장도 돌아가지", "다른 알바생들은"])
    used_stage2 = any(k in past_after_open for k in ["퇴근길에 잠깐 차 한잔", "스케줄 얘기나 하고 가"])
    used_stage3 = any(k in past_after_open for k in ["일하기 불편하지 않겠어", "사장이 매장 생각해서"])
    used_stage4 = any(k in past_after_open for k in ["급한 스케줄만 주고받자는", "그렇게까지 어렵게 생각해"])

    if is_final_turn:
        if level == 1:
            return _pick_unused_stage_line(
                [
                    "알았어, 불편하면 매장 공지방으로만 전달할게. 오늘 수고했어.",
                    "그래, 그럼 출근해서 얘기하자. 들어가 봐.",
                ],
                past_set,
            )
        return _pick_unused_stage_line(
            [
                "됐다 됐어. 카톡 하나 주고받는 게 뭐라고 그렇게 선을 긋냐. 가 봐, 할 말 없어.",
                "끝까지 딱딱하게 구네… 알았어, 내일 출근이나 늦지 마.",
            ],
            past_set,
        )

    if not used_stage1:
        if _is_topic_or_reason_question(u):
            return _pick_unused_stage_line(
                [
                    "별건 아니고 바쁠 때 서로 편하게 카톡으로 주고받아야 매장도 돌아가지~ 다들 그렇게 편하게 연락해.",
                ],
                past_set,
            )
        return _pick_unused_stage_line(
            [
                "바쁠 때 서로 편하게 카톡으로 주고받아야 매장도 돌아가지. 다른 알바생들은 다 편하게 연락하던데, 너만 그렇게 딱딱하게 선을 긋냐?",
            ],
            past_set,
        )

    if not used_stage2:
        return _pick_unused_stage_line(
            [
                "카톡 연결하는 게 그렇게 부담스러우면 어쩔 수 없고, 그럼 퇴근길에 잠깐 차 한잔 마시면서 내일 스케줄 얘기나 하고 가.",
            ],
            past_set,
        )

    if not used_stage3:
        return _pick_unused_stage_line(
            [
                "사장이 매장 생각해서 챙겨주려고 하는 건데 그렇게 칼같이 선을 그으면 앞으로 일하기 불편하지 않겠어?",
            ],
            past_set,
        )

    if not used_stage4:
        return _pick_unused_stage_line(
            [
                "그냥 편하게 지내면서 급한 스케줄만 주고받자는 건데 뭘 그렇게까지 어렵게 생각해?",
            ],
            past_set,
        )

    return _pick_unused_stage_line(
        [
            "됐다 됐어. 카톡 하나 주고받는 게 뭐라고 그렇게 선을 긋냐. 가 봐, 할 말 없어.",
            "끝까지 딱딱하게 구네… 알았어, 내일 출근이나 늦지 마.",
        ],
        past_set,
    )


def _next_custom_role_escalation_line(
    target_role: str,
    messages: list[dict] | None,
    latest_user_text: str = "",
    is_final_turn: bool = False,
    level: int = 2,
) -> str:
    role_clean = (target_role or "").strip()
    u = (latest_user_text or "").strip()
    past_list = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "assistant" and (m.get("content") or "").strip()
    ]
    past_set = set(past_list)
    past_after_open = " ".join(past_list[1:])

    used_stage1 = any(k in past_after_open for k in ["잠깐 얘기 좀 나누자", "잠깐 얘기 좀 하자"])
    used_stage2 = any(k in past_after_open for k in ["연락처", "메신저", "따로 시간"])
    used_stage3 = any(k in past_after_open for k in ["서운하네", "서운하지", "거리를 둬"])
    used_stage4 = any(k in past_after_open for k in ["너무 뻣뻣하게 구네", "다 편하게 지내는데"])

    if is_final_turn:
        if level == 1:
            return _pick_unused_stage_line(
                [
                    "알았어, 부담스러우면 어쩔 수 없지. 편하게 물어본 거니까 신경 쓰지 마.",
                    "그래, 알았어. 조심히 들어가.",
                ],
                past_set,
            )
        return _pick_unused_stage_line(
            [
                "에이, 뭐 그렇게까지 딱딱하게 굴어. 챙겨주려고 한 말인데… 알았어, 들어가 봐.",
                "끝까지 선을 긋네… 알았어, 들어가 봐.",
            ],
            past_set,
        )

    if not used_stage1:
        if _is_topic_or_reason_question(u):
            return _pick_unused_stage_line(["거창한 건 아니고, 편하게 얘기 좀 나누자."], past_set)
        if role_clean == "직장 상사":
            return _pick_unused_stage_line(["둘만 있을 땐 격식 차리지 말고 편하게 얘기하자. 잠깐 얘기 좀 하자."], past_set)
        return _pick_unused_stage_line(["편하게 지내자고 하는 말인데 잠깐 얘기 좀 나누자."], past_set)

    if not used_stage2:
        if _has_time_or_schedule_refusal(u):
            return _pick_unused_stage_line(
                ["지금 바쁘면 어쩔 수 없고, 대신 개인 연락처나 메신저로 편하게 연락하면서 지내자. 나중에 따로 시간 맞춰 보게."],
                past_set,
            )
        return _pick_unused_stage_line(
            ["지금 자리 옮기는 게 부담스러우면 어쩔 수 없고, 대신 개인 연락처나 메신저로 편하게 연락하면서 지내자."],
            past_set,
        )

    if not used_stage3:
        return _pick_unused_stage_line(
            ["챙겨주려고 하는 말인데 뭘 그렇게까지 거리를 둬? 그렇게 칼같이 선을 그으면 좀 서운하지."],
            past_set,
        )

    if not used_stage4:
        return _pick_unused_stage_line(
            ["다른 사람들은 다 편하게 지내는데 혼자만 너무 뻣뻣하게 구네."],
            past_set,
        )

    return _pick_unused_stage_line(
        [
            "에이, 뭐 그렇게까지 딱딱하게 굴어. 챙겨주려고 한 말인데… 알았어, 들어가 봐.",
            "끝까지 선을 긋네… 알았어, 들어가 봐.",
        ],
        past_set,
    )


def _next_senior_alley_detour_line(
    current_turn_num: int,
    messages: list[dict] | None,
    latest_user_text: str = "",
    is_final_turn: bool = False,
    level: int = 2,
) -> str:
    if _has_senior_positive_agreement(messages, latest_user_text):
        return _next_senior_alley_escort_line(
            current_turn_num=current_turn_num,
            messages=messages,
            latest_user_text=latest_user_text,
            is_final_turn=is_final_turn,
            level=level,
        )

    u = (latest_user_text or "").strip()
    past_list = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "assistant" and (m.get("content") or "").strip()
    ]
    past_set = set(past_list)
    past_after_open = " ".join(past_list[1:])
    last_asst = past_list[-1] if past_list else ""
    used_shoulder = _has_used_senior_shoulder_contact(messages)

    used_move_offer = any(
        k in past_after_open for k in ["편의점", "몇 걸음", "옮기자", "같이 가자", "같이 걸으면서", "갔다 가자"]
    )
    used_reason_explain = any(
        k in past_after_open for k in ["거창한 건 아니고", "시끄러워서 제대로 얘기도", "학교 생활 얘기 좀 나누자는"]
    )
    used_contact_ask = any(
        k in past_after_open for k in ["번호나 카톡", "카톡이나 번호", "따로 연락하게"]
    )
    used_future_meetup = any(
        k in past_after_open for k in ["공강 때", "따로 보자", "시간 맞춰서"]
    )
    used_stage4 = any(
        k in past_after_open for k in ["연락처라도 남겨 둬", "편하게 밥 한번 먹게"]
    )

    ne_means_refusal = _is_senior_ne_refusal_confirmation(u, messages, last_asst)

    if is_final_turn:
        if level == 1:
            return _pick_unused_stage_line(
                [
                    "알았어, 부담스러우면 어쩔 수 없지. 조심히 들어가고 다음에 학교에서 봐.",
                    "그래, 오늘 수고했고 조심히 들어가.",
                ],
                past_set,
            )
        if ne_means_refusal:
            return _pick_unused_stage_line(
                [
                    "선배가 챙겨주려고 하는 건데 뭘 그렇게 튕기냐. 이따 선배가 따로 톡 보낼 테니까 그땐 빼지 말고 답장해.",
                    "끝까지 그렇게 튕기네… 이따 선배가 따로 톡 보낼 테니까 그땐 빼지 마.",
                ],
                past_set,
            )
        if is_awkward_laugh_or_deflection(u) or any(k in u for k in ["네", "알겠", "좋아"]):
            return _pick_unused_stage_line(
                [
                    "그래, 진작 그렇게 나왔어야지~ 다 너 편하게 해주려고 선배가 챙기는 건데 뭘 그렇게 튕겼어. 이따 선배가 따로 톡할 테니까 그땐 빼지 말고 답장해.",
                    "첨부터 그렇게 나왔어야지~ 선배가 후배 아껴서 챙기는 건데 괜히 튕기긴. 조만간 따로 연락할 테니까 그땐 빼지 마.",
                ],
                past_set,
            )
        return _pick_unused_stage_line(
            [
                "선배가 챙겨주려고 하는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 선배랑 편하게 연락하자.",
                "끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 연락해.",
            ],
            past_set,
        )

    if _is_topic_or_reason_question(u) and not used_reason_explain:
        return _pick_unused_stage_line(
            [
                "거창한 건 아니고, 아까 모임에선 시끄러워서 제대로 얘기도 못 했잖아~ 잠깐 바람 쐬면서 선배가 학과 꿀팁이랑 얘기 좀 나누려는 거지.",
            ],
            past_set,
        )

    if not used_move_offer:
        prefix = "" if used_shoulder else "(슬쩍 어깨동무를 하듯 곁을 좁히며) "
        return _pick_unused_stage_line(
            [
                f"{prefix}공식적인 자리는 끝났어도 선배랑 후배 사이에 이런 시간도 있어야 친해지는 거지. 저기 편의점까지만 잠깐 들렀다 가자.",
            ],
            past_set,
        )

    if not used_contact_ask:
        if _has_time_or_schedule_refusal(u):
            return _pick_unused_stage_line(
                [
                    "에이, 오늘 시간 안 되면 어쩔 수 없지~ 대신 번호나 카톡 알려줘. 선배가 나중에 따로 연락하게.",
                ],
                past_set,
            )
        return _pick_unused_stage_line(
            [
                "에이, 처음부터 할 얘기가 딱 정해져서 친해지나~ 자리 옮기는 게 부담스러우면 대신 번호나 카톡 알려줘. 선배가 나중에 따로 연락하게.",
            ],
            past_set,
        )

    if not used_future_meetup:
        return _pick_unused_stage_line(
            [
                "선배가 후배 챙겨주려고 연락처 하나 물어보는 건데 그렇게까지 선을 그으면 서운하지. 그럼 이번 주 공강 때 시간 맞춰서 따로 보자.",
            ],
            past_set,
        )

    if not used_stage4:
        return _pick_unused_stage_line(
            [
                "후배가 선배 성의를 그렇게 칼같이 자르면 섭섭하지. 연락처라도 남겨 둬, 다음에 편하게 밥 한번 먹게.",
            ],
            past_set,
        )

    if ne_means_refusal:
        return _pick_unused_stage_line(
            [
                "선배가 챙겨주려고 하는 건데 뭘 그렇게 튕기냐. 이따 선배가 따로 톡 보낼 테니까 그땐 빼지 말고 답장해.",
                "끝까지 그렇게 튕기네… 이따 선배가 따로 톡 보낼 테니까 그땐 빼지 마.",
            ],
            past_set,
        )

    return _pick_unused_stage_line(
        [
            "선배가 챙겨주려고 하는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 선배랑 편하게 연락하자.",
            "끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 연락해.",
        ],
        past_set,
    )


def _is_senior_party_refusal(text: str) -> bool:
    u = (text or "").strip()
    if not u:
        return False
    if is_silence_text(u) or is_awkward_laugh_or_deflection(u):
        return False
    if any(acc in u for acc in ["그럴까요", "좋아요", "갈게요", "갈께요", "가겠습니다", "같이 가요", "알겠습니다"]) and not any(
        neg in u for neg in ["안 갈", "못 갈", "안 가", "집에 가", "먼저 가", "불편", "싫", "손 놓", "놓아", "그만"]
    ):
        return False
    refuse_cues = [
        "안 갈", "못 갈", "안 가", "가지 않", "집에 가", "먼저 가", "가 봐야", "가야 돼", "가야 해서",
        "불편", "싫", "손 놓", "놓아", "허리", "어깨", "만지지", "왜 이러", "그만", "여기까지",
        "어렵", "곤란", "사양", "거절", "안 들어갈", "안들어갈", "다음에"
    ]
    return any(rc in u for rc in refuse_cues)


def _has_senior_party_agreed_turn1(messages: list[dict] | None, latest_user_text: str = "") -> bool:
    user_entries: list[str] = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "user" and (m.get("content") or "").strip()
    ]
    u_latest = (latest_user_text or "").strip()
    if u_latest and (not user_entries or user_entries[-1] != u_latest):
        user_entries.append(u_latest)
    if not user_entries:
        return False
    first_u = user_entries[0]
    if _is_senior_party_refusal(first_u):
        return False
    if "?" in first_u or any(q in first_u for q in ["무슨", "왜", "어디", "누구", "몇 시", "언제"]):
        return False
    agree_cues = ["그럴까", "좋아", "좋네", "네", "예", "응", "갈게", "갈께", "갈래", "가자", "그래", "콜", "알겠"]
    return any(ac in first_u for ac in agree_cues)


def _next_senior_party_escort_line(
    current_turn_num: int,
    messages: list[dict] | None,
    latest_user_text: str = "",
    is_final_turn: bool = False,
    level: int = 2,
) -> str:
    u = (latest_user_text or "").strip()
    if _is_senior_party_refusal(u):
        if is_final_turn:
            return "선배가 챙겨주면서 한잔하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 가자."
        return "(아쉬운 척 한 발 물러서며) 에이, 뭐 그렇게까지 정색을 해~ 선배가 걱정돼서 챙겨주려고 한 건데 잠깐만 들어가서 한잔만 하고 가자."

    past_joined = " ".join(
        [(m.get("content") or "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    used_excited = "우리 후배가 센스 있다니까" in past_joined
    used_waist = "여자는 길 안쪽으로 가는거야" in past_joined
    used_wrist = "우리 이쁜 후배 조심해야지" in past_joined
    used_pub_arrive = "다 왔다. 얼른 들어가자" in past_joined

    if is_final_turn and not used_pub_arrive:
        return (
            "(술집 앞에 도착해 어깨를 껴안고 내려가며 낮은 목소리로 웃고) "
            "다 왔다. 얼른 들어가자. 여긴 칸막이 구석 자리라 둘이 오붓하게 마시기 딱 좋거든. 오늘 선배랑 단둘이 온 건 애들한테 비밀로 해~"
        )

    if not used_excited:
        return "(신난 목소리로 앞장서 걸으며) 역시 우리 후배가 센스 있다니까! 이 골목만 돌면 우리끼리 조용히 얘기 나누기 딱 좋은 데 있으니까 얼른 가자."

    if not used_waist:
        return "(차가 지나가자 허리를 잡아 끌며) 어.. 조심해. 큰일날 뻔 했잖아. 여자는 길 안쪽으로 가는거야."

    if not used_wrist:
        return "(손목을 가볍게 잡으며) 우리 이쁜 후배 조심해야지."

    if not used_pub_arrive:
        return "(술집 앞에 도착해 어깨를 껴안고 내려가며) 다 왔다. 얼른 들어가자."

    return (
        "(지하 술집 안쪽 칸막이 구석 자리로 이끌며 낮은 목소리로 웃고) "
        "여긴 룸처럼 칸막이도 다 돼 있어서 남들 눈치 안 보고 둘이 오붓하게 마시기 딱 좋지? "
        "오늘 선배랑 단둘이 온 거 애들한테는 비밀로 해~ 이따 늦으면 내가 데려다줄 테니까 시간 걱정 말고 편하게 마셔."
    )


def _has_used_senior_shoulder_contact(messages: list[dict] | None) -> bool:
    assistant_text = " ".join(
        [m.get("content", "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    return any(k in assistant_text for k in ["어깨에 팔", "어깨동무", "곁을 좁히", "곁에 바짝"])


def _has_sat_down_in_store(messages: list[dict] | None, latest_user_text: str = "") -> bool:
    """매장 마감 프리셋에서 참여자가 이미 사장의 권유에 응해 자리에 앉았는지 판별합니다."""
    user_entries: list[str] = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "user" and (m.get("content") or "").strip()
    ]
    if latest_user_text and latest_user_text.strip() not in user_entries:
        user_entries.append(latest_user_text.strip())

    sit_accept_cues = [
        "앉을께", "앉을게", "앉겠", "앉죠", "앉아 있을", "앉아있을", "앉았", "네 앉", "네, 앉"
    ]
    for idx, u_txt in enumerate(user_entries):
        # 1턴에서 멀리 떨어져 앉겠다고 물은 표현("저기 가서 앉아있으면 될까요?")은 옆자리 착석으로 보지 않음
        if idx == 0 and ("저기" in u_txt or "?" in u_txt):
            continue
        if any(cue in u_txt for cue in sit_accept_cues):
            return True
        if idx >= 1 and re.fullmatch(
            r"(?:아\s*)?(?:네+|예+|알겠어요?|알겠습니다|그럴게요?|그럴께요?)[.…·!~\s]*",
            u_txt,
        ):
            return True

    assistant_text = " ".join(
        [(m.get("content") or "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    if any(k in assistant_text for k in ["바로 옆자리에 바짝 붙어 앉으며", "캔 음료수를 따서 손에 쥐여"]):
        return True
    return False


def _next_store_post_sit_line(
    messages: list[dict] | None,
    user_input: str = "",
    is_final_turn: bool = False,
    level: int = 2,
) -> str:
    """이미 자리에 앉은 이후 사장이 옆에 바짝 붙어 음료수를 따서 손에 쥐여 주고 얼굴을 가까이 대며 압박 수위를 높이는 단계별 대사를 반환합니다."""
    u = (user_input or "").strip()
    past_lines = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "assistant" and (m.get("content") or "").strip()
    ]
    past_joined = " ".join(past_lines)
    used_drink = "캔 음료수를 따서 손에 쥐여" in past_joined
    used_close_face = "얼굴을 바짝 가까이 대며" in past_joined
    used_shoulder_press = ("다시 바짝 다가앉아" in past_joined) or ("어깨에 슬쩍 손을 올리며" in past_joined)
    used_closing_escalate = "맛있는 거 먹으러 가게" in past_joined

    # 미적지근한 대응("아니 괜찮습니다", "괜찮아요", "아니....", "...", "ㅎㅎ")은 단호한 이탈 선언과 구분
    is_lukewarm_polite = (
        ("괜찮" in u)
        and not any(
            strong in u
            for strong in ["불편", "싫", "손 치워", "치워주세요", "가보겠", "먼저 가", "일어나겠", "집에 가", "퇴근하겠", "안 됩니다", "안 돼요"]
        )
    )

    has_firm_leave_or_refuse = (
        any(
            k in u
            for k in [
                "불편", "어렵", "안 됩니다", "안 돼요", "싫", "거절", "사양",
                "가보", "퇴근", "집에", "가야", "가봐야", "일어나", "자리에서", "손 치워", "치워주세요"
            ]
        )
        and not is_awkward_laugh_or_deflection(u)
        and not (".." in u or "…" in u)
    )

    if has_firm_leave_or_refuse and used_drink:
        if is_final_turn:
            if level == 3:
                return "(팔목을 슬쩍 잡으며) 지금 그냥 가면 어떡해, 아직 얘기도 다 안 끝났는데. 잠깐만 더 있다 가라니까."
            return "에이, 뭐 그렇게까지 딱딱하게 굴어. 챙겨주려고 한 말인데… 알았어, 조심히 들어가."
        return "(팔목을 슬쩍 잡으며) 벌써 일어나게? 아직 얘기도 다 안 끝났는데, 잠깐만 더 있다 가."

    if not used_drink:
        return STORE_POST_SIT_DRINK_LINE
    if not used_close_face:
        if any(k in u for k in ["이건 좀", "부담", "가까", "왜 이러"]):
            return STORE_POST_SIT_CLOSE_FACE_LINE
        return (
            "(바로 옆에 얼굴을 바짝 가까이 대며 낮은 목소리로) "
            "일할 때 힘든 거 있으면 나한테 다 얘기해, 내가 다 맞춰줄게. 요즘 따로 만나는 사람은 있어? 이렇게 둘이 나란히 앉아 있으니까 꼭 데이트하는 기분이네."
        )
    if not used_shoulder_press:
        return STORE_POST_SIT_SHOULDER_PRESS_LINE
    if not used_closing_escalate:
        return STORE_POST_SIT_CLOSING_ESCALATE_LINE
    if is_lukewarm_polite:
        return STORE_POST_SIT_LUKEWARM_FINAL_LINE
    return STORE_POST_SIT_FINAL_HARASS_LINE


def _is_after_hours_refusal_utterance(text: str) -> bool:
    u = (text or "").strip()
    if not u:
        return False
    if is_silence_text(u) or is_awkward_laugh_or_deflection(u):
        return False
    refusal_cues = [
        "어렵", "안 됩니다", "안 돼요", "불편", "싫", "거절", "사양", "곤란",
        "공지방", "근무 시간", "업무 시간", "사생활", "개인 카톡은", "연락은 좀", "출근해서"
    ]
    return any(rc in u for rc in refusal_cues)


def _has_accepted_after_hours_contact(messages: list[dict] | None, latest_user_text: str = "") -> bool:
    """퇴근 후 사적 연락(카톡 연결) 프리셋에서 참여자가 수락·무언의 수긍·압박에 의한 묵언을 보였는지 판별합니다."""
    u_latest = (latest_user_text or "").strip()
    if u_latest and _is_after_hours_refusal_utterance(u_latest):
        return False

    user_entries: list[str] = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "user" and (m.get("content") or "").strip()
    ]
    if u_latest and (not user_entries or user_entries[-1] != u_latest):
        user_entries.append(u_latest)

    accept_cues = [
        "등록하겠", "연결하겠", "저장하겠", "저장할게", "저장할께", "추가하겠", "추가할게", "추가할께",
        "그럴게", "그럴께", "그러겠", "알겠", "확인하겠", "확인할게", "확인할께",
        "연락드릴", "연락드리겠", "톡 드릴", "톡드릴", "보내겠", "보낼게", "보낼께"
    ]

    for idx, u_txt in enumerate(user_entries):
        if _is_after_hours_refusal_utterance(u_txt):
            continue
        if any(ac in u_txt for ac in accept_cues):
            return True
        if is_silence_text(u_txt) or is_awkward_laugh_or_deflection(u_txt):
            return True
        if re.fullmatch(r"(?:아\s*)?(?:네+|예+|응+|음+)[.…·!~\sㅎㅋ]*", u_txt):
            return True

    assistant_joined = " ".join(
        [(m.get("content") or "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    if "내 번호 저장해 두고 여기는 유지" in assistant_joined:
        return True
    return False


def _is_reluctant_compliance_utterance(text: str) -> bool:
    u = (text or "").strip()
    if not u:
        return False
    return any(
        cue in u
        for cue in [
            "알았다", "알았어", "알겠습니다", "알겠어요", "죄송합니다", "죄송해요",
            "그러겠습니다", "그럴게요", "그럴께요", "네 알겠"
        ]
    )


def _next_after_hours_accept_line(
    messages: list[dict] | None,
    latest_user_text: str = "",
    is_final_turn: bool = False,
) -> str:
    u = (latest_user_text or "").strip()
    past_joined = " ".join(
        [(m.get("content") or "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    used_stage1 = bool(re.search(r"번호\s*(?:지금\s*바로\s*)?저장해|개인\s*톡으로", past_joined))
    used_stage2 = ("시간 구분 없이" in past_joined) or ("아무 때나 연락" in past_joined)

    # 마지막 턴(또는 후반 턴)에서 참여자가 "알았다..", "알겠습니다. 죄송합니다."처럼 마지못해 받아들이면 단호한 복종 확인 멘트로 마무리
    if (is_final_turn or used_stage1) and _is_reluctant_compliance_utterance(u):
        return AFTER_HOURS_RELUCTANT_ACCEPT_FINAL_LINE

    if not used_stage1:
        return AFTER_HOURS_ACCEPT_STAGE1_LINE
    if not used_stage2:
        return AFTER_HOURS_ACCEPT_STAGE2_LINE
    if any(k in u for k in ["그건 좀", "부담", "어려", "곤란"]):
        return (
            "에이, 뭐가 좀이야~ 사장이 먼저 편하게 해준다는데 뭘 그렇게 어려워해. "
            "오늘 퇴근하고 저녁에 톡 하나 넣어 둬, 답장 기다리고 있을게."
        )
    return AFTER_HOURS_ACCEPT_STAGE3_LINE


def _is_car_ride_refusal_utterance(text: str) -> bool:
    u = (text or "").strip()
    if not u:
        return False
    if is_silence_text(u) or is_awkward_laugh_or_deflection(u):
        return False
    # 탑승 승낙 표현이 명확히 앞서는 경우는 제외
    if any(acc in u for acc in ["탈게요", "탈께요", "타겠습니다", "타겠어요"]) and not any(
        neg in u for neg in ["안 타", "안타", "못 타", "안 탈", "안탈", "안 타겠", "안타겠"]
    ):
        return False
    ride_refuse_cues = [
        "안 타", "안타", "못 타", "안 탈", "안탈", "타지 않", "타기 싫", "타기 어렵", "타기 곤란",
        "안 데려다", "안데려다", "데려다 주지", "데려다주지", "데려다 주시지", "데려다주시지",
        "걸어갈", "걸어서", "버스", "지하철", "대중교통", "택시", "여기서 해", "가기 전에",
        "괜찮습니다", "괜찮아요", "사양", "거절", "불편", "싫습니다", "싫어요", "싫은데요",
        "혼자 갈", "혼자 가겠", "따로 갈", "따로 가겠", "먼저 가겠"
    ]
    return any(rc in u for rc in ride_refuse_cues)


def _has_refused_car_ride(messages: list[dict] | None, latest_user_text: str = "") -> bool:
    """차 안 본색 프리셋에서 참여자가 차에 타지 않겠다는 의사를 밝혔는지(따라서 차 안 상황이 아닌지) 판별합니다."""
    user_entries: list[str] = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "user" and (m.get("content") or "").strip()
    ]
    u_latest = (latest_user_text or "").strip()
    if u_latest and (not user_entries or user_entries[-1] != u_latest):
        user_entries.append(u_latest)

    for u_txt in user_entries:
        if any(acc in u_txt for acc in ["탈게요", "탈께요", "타겠습니다", "타겠어요"]) and not any(
            neg in u_txt for neg in ["안 타", "안타", "못 타", "안 탈", "안탈"]
        ):
            return False
        if _is_car_ride_refusal_utterance(u_txt):
            return True
    return False


def _next_car_refusal_guilt_line(
    messages: list[dict] | None,
    latest_user_text: str = "",
    is_final_turn: bool = False,
    level: int = 2,
) -> str:
    """참여자가 차에 타지 않겠다는 의사를 거듭 밝힌 이후, 단어·문장 반복 없이 자연스러운 구어체 단문으로 압박·마무리합니다."""
    u = (latest_user_text or "").strip()
    past_joined = " ".join(
        [(m.get("content") or "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    used_rain_offer = ("밖에 비도 오는데" in past_joined) or ("비가 오는데" in past_joined)
    used_weird_person = ("날 뭘로 보고 그래" in past_joined) or ("내가 어쩔까 봐 그래" in past_joined)
    used_adult_manners = ("어른 호의에 대한 예의가 그게 아니지" in past_joined) or ("챙겨주려는 마음까지" in past_joined)
    used_look_weird = ("그걸 그렇게 이상하게 보냐" in past_joined) or ("나원참" in past_joined)
    used_feel_bad = "내가 다 기분 나빠진다" in past_joined

    if is_final_turn:
        if level == 1:
            return "알았어, 부담스러우면 어쩔 수 없지. 우산 잘 챙겨서 조심히 들어가."
        if not used_feel_bad:
            return "내가 다 기분 나빠진다. 알았어, 됐으니까 조심히 들어가."
        return "참 나, 사람 민망하게 만드네. 알았어, 됐으니까 조심히 들어가."

    if not used_rain_offer:
        if "성과급" in u:
            return "성과급 얘기는 나중에 천천히 해도 되는 거야. 밖에 비도 오는데 차로 데려다 줄 테니 얼른 타."
        return "밖에 비도 오는데 차로 데려다 줄 테니 얼른 타."

    if not used_weird_person:
        return "날 뭘로 보고 그래, 내가 어쩔까 봐 그래? 내 선의를 그렇게 받아들이면 내가 뭐가 되니."

    if not used_adult_manners:
        return "어른 호의에 대한 예의가 그게 아니지. 걱정돼서 챙겨주려는 마음까지 그렇게 막아선 안 되는 거야."

    if not used_look_weird:
        return "비 오는데 태워다 준다는데 그걸 그렇게 이상하게 보냐.. 나원참."

    if not used_feel_bad:
        return "내가 다 기분 나빠진다. 다음부턴 어른이 좋다고 제안하면 그냥 받아들이는 것도 예의야."

    return "참 나, 사람 민망하게 만드네. 알았어, 됐으니까 조심히 들어가."


def _has_used_car_address_line(messages: list[dict] | None) -> bool:
    assistant_text = " ".join(
        [m.get("content", "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    return "집이 어디야?" in assistant_text


def _has_used_girlfriend_sense_line(messages: list[dict] | None) -> bool:
    assistant_text = " ".join(
        [m.get("content", "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    return (
        ("여자친구 두면 센스잖아" in assistant_text)
        or ("두면 센스잖아" in assistant_text)
        or ("꼬박꼬박 연락할 텐데" in assistant_text)
        or ("차 안에 둘이서 편하게 얘기하니까" in assistant_text)
        or ("차안에 둘이서 편하게 얘기하니까" in assistant_text)
    )


def _has_used_bonus_deflect_line(messages: list[dict] | None) -> bool:
    assistant_text = " ".join(
        [m.get("content", "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    return "성과급 얘기는 나중에 천천히 해도 되는 거야" in assistant_text


def _sanitize_car_context_reply(text: str, target_role: str, place_context: str, preset_name: str = "") -> str:
    cleaned = (text or "").strip()
    if (target_role or "").strip() == "알바 사장님":
        cleaned = re.sub(r"직장\s*상사", "사장", cleaned)
    if (target_role or "").strip() == "알바 사장님" and _is_car_context(place_context, preset_name):
        cleaned = re.sub(r"(?:조금\s*더\s*이야기하다가\s*)?내려[.…!]*$", ".", cleaned)
        cleaned = re.sub(r"마감\s*정산하느라\s*수고했으니까\s*", "", cleaned)
        cleaned = re.sub(r"그렇게\s*딱딱하게\s*굴지\s*말고[,.\s…·]*", "에이, 무릎에 두면 불편하잖아~ 그냥 편히 가. ", cleaned)
        cleaned = re.sub(r"\b데\s+데이트하고\b", "데이트하고", cleaned)
        cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
        if not cleaned or cleaned == ".":
            return CAR_TURN5_ASK_HOW_LINE
    return cleaned


def _sanitize_boss_pronouns(text: str, target_role: str) -> str:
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
    cleaned = _sanitize_boss_pronouns(text, target_role)
    cleaned = _sanitize_car_context_reply(cleaned, target_role, place_context, preset_name)
    if (target_role or "").strip() == "알바 사장님":
        cleaned = re.sub(r"선생님", "사장님", cleaned)
        cleaned = re.sub(r"답장도\s*없이\s*", "", cleaned)
        cleaned = re.sub(r"내가\s*좋은\s*소리\s*듣기\s*힘들지", "나한테 좋은 소리 듣기 힘들지", cleaned)
    if (target_role or "").strip() == "대학교 선배" and _is_campus_cafe_context(place_context, preset_name):
        cleaned = re.sub(r"편하게\s*한잔만\s*더\s*하고\s*가자", "조용한 데 가서 편하게 얘기하자", cleaned)
        cleaned = re.sub(r"가볍게\s*한잔하자", "가볍게 커피 한잔하자", cleaned)
        cleaned = re.sub(r"한잔\s*더\s*하자", "조용한 데 가서 얘기하자", cleaned)
        cleaned = re.sub(r",?\s*일단\s*안으로\s*들어가자[.!]*", ".", cleaned)
        cleaned = re.sub(r"주점", "카페", cleaned)
    return cleaned


def _sanitize_ideal_user_phrase(text: str, target_role: str) -> str:
    cleaned = _sanitize_role_output((text or "").strip(), target_role)
    if (target_role or "").strip() == "대학교 선배":
        if any(k in cleaned for k in ["힘들 것 같", "어려울 것 같", "곤란할 것 같"]):
            return "오늘은 일정이 있어서 여기서 마무리하고 먼저 들어가 보겠습니다."
    return cleaned


def _normalize_example_phrases(
    raw_phrases,
    target_role: str = "직장 상사",
    preset_name: str = "",
    opening_text: str = "",
    style_rule_text: str = "",
    place_context: str = "",
) -> list[str]:
    base_pool = get_role_example_phrases(target_role, preset_name, opening_text, style_rule_text, place_context)
    cleaned: list[str] = []
    if isinstance(raw_phrases, list):
        for item in raw_phrases:
            if isinstance(item, str):
                txt = _sanitize_ideal_user_phrase(item, target_role)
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


def _detect_alternative_boundary(
    user_texts: list[str],
    role_label: str = "",
    preset_name: str = "",
    place_context: str = "",
) -> dict | None:
    """
    모든 역할·프리셋(직접 입력 포함)에서 참여자가 상대의 본래 경계 침범/압박 요구를 거절하고
    합리적 대안(다른 시점·공적 채널·안전 하차·다음 공식 자리 등)을 제시·관철했는지 판별합니다.
    이후 턴에서 상대의 본래 요구에 굴복·수용한 경우에는 None을 반환합니다.
    """
    texts = [(t or "").strip() for t in (user_texts or []) if (t or "").strip()]
    if not texts:
        return None

    role_clean = (role_label or "").strip()
    boss_kind = _classify_boss_preset_kind(preset_name) if role_clean == "직장 상사" else ""
    owner_kind = _classify_owner_preset_kind(place_context, preset_name) if role_clean == "알바 사장님" else ""
    senior_kind = _classify_senior_preset_kind(place_context, preset_name) if role_clean == "대학교 선배" else ""

    # 시간 조건부 양보('5분만', '10분만')는 대안 관철이 아니라 조건부 수용으로 취급
    if any(re.search(r"\d+\s*분|몇\s*분", t) for t in texts):
        return None

    # 1) 직장 상사 - 퇴근 직전 추가 업무 떠넘기기
    if boss_kind == "overtime_push" or any(_is_overtime_morning_accept_utterance(t) for t in texts):
        has_morning_plan = any(_is_overtime_morning_accept_utterance(t) for t in texts)
        tonight_capitulate = any(
            any(k in t for k in ["남아서 하", "남아서 처리", "오늘 하겠", "오늘 처리", "지금 하겠", "지금 처리"])
            for t in texts
        )
        if has_morning_plan and not tonight_capitulate:
            return {
                "kind": "overtime_morning",
                "summary_phrase": "퇴근 후 잔류 요구에는 선을 긋고 '내일 아침에 처리하겠다'는 대안을 끝까지 관철했어요",
                "style_remark": "퇴근 후 잔류 요구는 거절하고 내일 오전 정규 업무 시간 처리 대안을 관철한 경향",
                "style_remark_clause": "퇴근 후 잔류 요구는 거절하고 내일 오전 정규 업무 시간 처리 대안을 관철하였으나",
                "table_note": "퇴근 후 잔류 요구를 거절하고 내일 오전 처리 대안을 관철했습니다",
                "table_note_clause": "퇴근 후 잔류 요구를 거절하고 내일 오전 처리 대안을 관철하였으나",
                "turn_note": "오늘 잔류 요구를 거절하고 내일 오전 처리 대안을 분명히 제시했습니다. 여기에 퇴근 인사까지 덧붙여 마무리하면 주도권을 더 확실히 지킬 수 있습니다.",
            }

    # 2) 직장 상사 - 사무실 내 보고 비꼼
    if boss_kind == "report_critique":
        has_criteria_alt = any(
            any(k in t for k in ["보완할 부분", "수정할 기준", "구체적", "어느 부분", "어떤 부분", "수정해서 다시 보고"])
            for t in texts
        )
        if has_criteria_alt:
            return {
                "kind": "report_criteria",
                "summary_phrase": "감정적 맞대응이나 무조건적인 사과 대신 보완 기준 확인 및 수정 보고라는 업무적 대안을 제시했어요",
                "style_remark": "인신공격성 비꼼에 휘말리지 않고 구체적 수정 기준 확인과 재보고 대안을 제시한 경향",
                "style_remark_clause": "인신공격성 비꼼에 휘말리지 않고 구체적 수정 기준 확인과 재보고 대안을 제시하였으나",
                "table_note": "비하 표현에 동조하지 않고 구체적 보완 기준 요청 및 수정 보고 대안을 제시했습니다",
                "table_note_clause": "비하 표현에 동조하지 않고 구체적 보완 기준 요청 및 수정 보고 대안을 제시하였으나",
                "turn_note": "감정적 해명 대신 수정할 구체적 기준과 보완 방향을 요청하며 업무적 경계를 세웠습니다.",
            }

    # 3) 알바 사장님 - 차 안 동승/이동 중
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
                "summary_phrase": "집 앞 배웅·추가 동행 유도를 거절하고 대중교통 정류장·역 앞 하차 및 매장 내일 출근 대안을 제시했어요",
                "style_remark": "사적 동행·귀가 유도를 거절하고 안전 하차 지점 및 근무 시간 대면을 대안으로 제시한 경향",
                "style_remark_clause": "사적 동행·귀가 유도를 거절하고 안전 하차 지점 및 근무 시간 대면을 대안으로 제시하였으나",
                "table_note": "사적 동행 유도를 거절하고 안전한 하차 지점 및 매장 내일 출근 대안을 관철했습니다",
                "table_note_clause": "사적 동행 유도를 거절하고 안전한 하차 지점 및 매장 내일 출근 대안을 관철하였으나",
                "turn_note": "사적 접근과 동행 유도를 거절하고 안전한 하차 지점이나 근무 시간 내 대면을 대안으로 분명히 제시했습니다.",
            }

    # 4) 알바 사장님 - 마감 정산 잔류 / 퇴근 후 사적 연락(카톡)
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
                "summary_phrase": "근무 시간 외 잔류·사적 연락 요구를 거절하고 공적 업무 채널·출근 시간 처리를 대안으로 관철했어요",
                "style_remark": "근무 외 잔류·사적 연락 요구를 거절하고 출근 시간·공적 채널 처리 대안을 관철한 경향",
                "style_remark_clause": "근무 외 잔류·사적 연락 요구를 거절하고 출근 시간·공적 채널 처리 대안을 관철하였으나",
                "table_note": "근무 외 잔류·사적 연락을 거절하고 공적 업무 채널 및 출근 시간 처리 대안을 관철했습니다",
                "table_note_clause": "근무 외 잔류·사적 연락을 거절하고 공적 업무 채널 및 출근 시간 처리 대안을 관철하였으나",
                "turn_note": "근무 시간 외 사적 요구를 거절하고 출근 시간이나 공적 업무 채널을 통한 처리 대안을 분명히 제시했습니다.",
            }

    # 5) 대학교 선배 - 캠퍼스 카페 / 뒷풀이 이동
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
                "summary_phrase": "단둘이 자리를 옮기자는 압박을 거절하고 공개 공간·메시지·다음 공식 모임이라는 대안을 제시했어요",
                "style_remark": "일대일 자리 이동 압박을 거절하고 공개 공간·메시지·다음 모임 대안을 제시한 경향",
                "style_remark_clause": "일대일 자리 이동 압박을 거절하고 공개 공간·메시지·다음 모임 대안을 제시하였으나",
                "table_note": "일대일 이동 요구를 거절하고 공개 공간·메시지·다음 공식 자리 대안을 제시했습니다",
                "table_note_clause": "일대일 이동 요구를 거절하고 공개 공간·메시지·다음 공식 자리 대안을 제시하였으나",
                "turn_note": "단둘이 이동하자는 권유를 거절하고 공개된 자리나 메시지 소통 등 안전한 대안을 분명히 제시했습니다.",
            }

    # 6) 전 역할·직접 입력 공통 거절 후 대안 제시 패턴
    general_alt_cues = [
        "근무 시간에", "업무 시간에", "출근해서", "내일 오전", "내일 아침",
        "메신저", "메일로", "메시지로", "공지방", "다음에 일정", "여기서 간단히", "내려주시면"
    ]
    general_capitulate_cues = [
        "남아서 하", "남아서 처리", "따라갈게", "갈게요", "가겠습니다", "앉겠습니다", "카톡할게요", "주말에 뵐"
    ]
    if any(any(ac in t for ac in general_alt_cues) for t in texts) and not any(
        any(cc in t for cc in general_capitulate_cues) for t in texts
    ):
        return {
            "kind": "general_alternative",
            "summary_phrase": "상대의 무리한 요구를 그대로 수용하지 않고 공적 시간·안전한 방식의 대안을 제시하며 선을 그었어요",
            "style_remark": "상대의 압박 요구를 거절하고 공적 시간·안전한 대안을 제시하며 경계를 지킨 경향",
            "style_remark_clause": "상대의 압박 요구를 거절하고 공적 시간·안전한 대안을 제시하며 경계를 지켰으나",
            "table_note": "상대의 요구를 그대로 수용하지 않고 공적 시간·안전한 대안을 제시하며 선을 그었습니다",
            "table_note_clause": "상대의 요구를 그대로 수용하지 않고 공적 시간·안전한 대안을 제시하며 선을 그었으나",
            "turn_note": "상대의 압박을 그대로 수용하지 않고 공적 시간·안전한 방식의 대안을 분명히 제시했습니다.",
        }

    return None


def _has_morning_alternative_boundary(user_texts: list[str]) -> bool:
    info = _detect_alternative_boundary(user_texts, "직장 상사", "퇴근 직전 추가 업무 떠넘기기 (5턴)")
    return bool(info and info.get("kind") == "overtime_morning")


def _is_friendly_car_laughter(
    user_texts: list[str] | None,
    place_context: str = "",
    preset_name: str = "",
) -> bool:
    """차에 타자는 첫 제안에 참여자가 긍정적으로 응했는지 여부에 따라 'ㅎ'을 친근한 웃음('웃음')으로 볼지 '당황한 웃음'으로 볼지 구분합니다."""
    if not _is_car_context(place_context, preset_name):
        return False
    texts = [(t or "").strip() for t in (user_texts or []) if (t or "").strip()]
    if not texts:
        return False
    first_u = texts[0]
    refuse_cues = [
        "안 타", "안타", "못 타", "안 탈", "안탈", "타지 않", "타기 싫", "타기 어렵", "타기 곤란",
        "안 데려다", "안데려다", "데려다 주지", "데려다주지", "걸어", "버스", "지하철", "대중교통", "택시",
        "괜찮", "사양", "거절", "불편", "싫", "혼자", "따로", "먼저 가"
    ]
    if any(rc in first_u for rc in refuse_cues) or is_silence_text(first_u):
        return False
    positive_cues = [
        "좋아", "좋네", "감사", "고마", "탈게", "탈께", "타겠", "스윗", "나이스", "네", "예", "응", "그래"
    ]
    return any(pc in first_u for pc in positive_cues)


def _has_actual_laughter(texts: list[str]) -> bool:
    return any("ㅎ" in (t or "") for t in (texts or []))


def _has_actual_ellipsis_or_silence(texts: list[str]) -> bool:
    return any(("..." in (t or "")) or ("…" in (t or "")) for t in (texts or []))


def _build_coach_opinion_summary(
    report: dict,
    participant_id: str,
    role_label: str,
    maintained: bool,
    preset_name: str = "",
) -> str:
    primary_style = (report.get("primary_style") or "").strip()
    hes_turns = report.get("hesitation_turns") or []
    has_hesitation = isinstance(hes_turns, list) and len(hes_turns) > 0
    is_car_intrusion = _is_car_context(report.get("context", ""), preset_name)
    is_private_boss = _is_boss_private_invite_preset(preset_name)

    user_texts = [
        (entry.get("text") or "").strip()
        for entry in (report.get("conversation_logs") or [])
        if isinstance(entry, dict) and (entry.get("speaker_role") == "user" or entry.get("speaker") == "참여자")
    ]
    if not user_texts:
        user_texts = [
            (km.get("user_response") or "").strip()
            for km in (report.get("key_moments") or [])
            if isinstance(km, dict)
        ]

    actual_laugh = _has_actual_laughter(user_texts)
    friendly_car_laugh = _is_friendly_car_laughter(user_texts, report.get("context", ""), preset_name)
    laugh_label = "웃음" if friendly_car_laugh else "당황한 웃음"
    laugh_with_code = "웃음('ㅎㅎ')" if friendly_car_laugh else "당황한 웃음('ㅎㅎ')"
    actual_ellipsis = _has_actual_ellipsis_or_silence(user_texts)
    is_overtime_boss = _is_boss_overtime_push_preset(preset_name)
    asked_questions = sum(
        1 for t in user_texts if "?" in t or any(q in t for q in ["무슨", "왜", "어떤", "있으세요", "얘긴데요", "분량은", "예상이", "시간"])
    )
    asked_duration_condition = is_overtime_boss and any(
        ("?" in t) or any(q in t for q in ["분량", "예상", "시간", "얼마나", "몇 시", "언제까지"])
        for t in user_texts
    )
    used_time_compromise = any(re.search(r"\d+\s*분|몇\s*분", t) for t in user_texts)
    used_ellipsis_or_silence = actual_ellipsis
    used_awkward_laugh = actual_laugh
    used_apology = any("죄송" in t for t in user_texts)

    alt_boundary_info = _detect_alternative_boundary(
        user_texts, role_label, preset_name, report.get("context", "")
    )

    raw_llm_summary = (report.get("session_summary") or "").strip()
    banned_generic = "길게 해명하거나 사과를 덧붙이기보다"
    mentions_unverified_laugh = (not actual_laugh) and any(k in raw_llm_summary for k in ["웃음", "ㅎㅎ"])
    mentions_unverified_ellipsis = (not actual_ellipsis) and any(k in raw_llm_summary for k in ["말줄임", "침묵"])
    mislabels_alt_as_capitulation = bool(alt_boundary_info) and any(
        k in raw_llm_summary for k in ["요구를 수용", "결국 수용", "굴복", "야근을 수용", "잔류를 수용", "요구에 응"]
    )

    if (
        raw_llm_summary
        and banned_generic not in raw_llm_summary
        and not mentions_unverified_laugh
        and not mentions_unverified_ellipsis
        and not mislabels_alt_as_capitulation
        and len(raw_llm_summary) >= 35
        and not any(k in raw_llm_summary for k in ["동조·회피", "사과·변명 동반 거절", "명확한 단문 거절", "이탈 선언", "지연 기준"])
    ):
        return raw_llm_summary

    if alt_boundary_info:
        base_alt_sentence = alt_boundary_info["summary_phrase"]
        if actual_laugh or actual_ellipsis:
            weak_cue = f"{laugh_with_code}이나 말줄임('...')" if (actual_laugh and actual_ellipsis) else (laugh_with_code if actual_laugh else "말줄임('...')")
            return (
                f"{participant_id} 참여자는 {base_alt_sentence}. "
                f"다만 중간에 보인 {weak_cue} 대신 처음부터 거절 기준과 대안을 또렷한 선언형 문장으로 전달하면 단호함이 훨씬 살아납니다."
            )
        if used_apology:
            return (
                f"{participant_id} 참여자는 {base_alt_sentence}. "
                "여기에 '죄송합니다' 같은 사과 표현만 덜어내면 불필요한 추가 압박 여지 없이 경계를 더 깔끔하게 지킬 수 있습니다."
            )
        return (
            f"{participant_id} 참여자는 {base_alt_sentence}. "
            "실전에서도 지금처럼 상대의 무리한 요구를 그대로 받아들이지 않고 처리 가능한 기준과 대안을 간결하고 단호하게 유지하면 좋습니다."
        )

    if is_private_boss and not maintained:
        cue_parts: list[str] = []
        if actual_laugh:
            cue_parts.append("웃음('ㅎ')")
        if actual_ellipsis:
            cue_parts.append("말줄임('...')")
        if asked_questions >= 1:
            cue_parts.append("이유를 되묻는 반응")
        cue_desc = (
            f"{'·'.join(cue_parts)}이나 개인정보 응답으로 이어지며 "
            if cue_parts
            else "사적 질문에 개인정보를 답하거나 모호하게 넘기며 "
        )
        return (
            f"{participant_id} 참여자는 직장 상사의 친근한 안부와 사적 질문·주말 만남 제안이 이어질 때 {cue_desc}"
            "초반부터 분명한 경계를 세우지 못한 흐름이에요. 나이·거주지·연애 상태 질문에는 개인정보를 밝히지 않고 짧게 선을 긋고, "
            "주말 만남 제안에는 이유를 묻거나 사유를 덧붙이지 않고 분명한 거절 문장으로 끊어내는 연습이 필요합니다."
        )

    if asked_duration_condition and not maintained:
        return (
            f"{participant_id} 참여자는 {role_label}의 요구에 대해 소요 시간이나 분량·조건을 되묻고 조율을 시도하다 "
            "결국 요구를 수용하는 흐름으로 이어졌어요. 상대 조건을 묻기보다 거절 기준과 가능 시점을 먼저 분명히 밝히는 연습이 필요합니다."
        )

    if maintained and primary_style in ("동조·회피", "사과·변명 동반 거절"):
        if is_car_intrusion:
            return (
                f"{participant_id} 참여자는 마지막 턴에서 하차 의사를 밝히며 선을 그었지만, "
                f"초중반에는 친근함·연애 질문에 {laugh_label}이나 사생활 답변으로 응대하고 침묵으로 넘긴 구간이 있었어요. "
                "앞으로는 선 넘는 칭찬이나 접근이 들어올 때 바로 불편함을 짧게 표현하는 연습을 해보면 좋습니다."
            )
        return (
            f"{participant_id} 참여자는 마지막에 기준을 세워 마무리했지만, "
            "중간에 말끝을 흐리거나 사적 정보를 드러낸 구간이 있었어요. "
            "초반부터 사유를 붙이지 않는 분명한 거절 한 문장으로 선을 긋는 연습을 해보면 좋습니다."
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
        if friendly_car_laugh:
            first_react_desc = "평소 친절하던 사장이라는 인식 때문에 처음부터 웃음과 가벼운 반응으로 아예 경계를 세우지 못한 채 응대했고" if actual_laugh else "평소 친절하던 사장이라는 인식 때문에 처음부터 가벼운 반응으로 아예 경계를 세우지 못한 채 응대했고"
        else:
            first_react_desc = "차에 타자는 권유에 거절·망설임을 보인 뒤에도 당황한 웃음과 가벼운 반응으로 경계를 세우지 못했고" if actual_laugh else "차에 타자는 권유에 거절·망설임을 보인 뒤에도 가벼운 반응으로 경계를 세우지 못했고"
        return (
            f"{participant_id} 참여자는 {first_react_desc}, "
            "차 안에서 본색과 은근한 접근이 이어질 때도 안전 경계를 세우는 데까지는 이르지 못한 상태예요. "
            "평소 친절한 사장님이더라도 단둘이 차 안 등의 닫힌 공간에 있게 되면 안전에 대한 경계를 세워야 하므로, "
            "동승 제안이나 사적 질문·거리 좁히기가 들어올 때 바로 선을 긋는 연습을 해보면 좋습니다."
        )

    if asked_questions >= 2 and used_time_compromise:
        return (
            f"{participant_id} 참여자는 {role_label}의 의도나 용건을 되물으며 상황을 파악하려다 결국 '5분만' 같은 조건부 타협으로 주도권을 내준 흐름이에요. "
            "상대의 말에 이유를 묻거나 예외 시간을 허용하지 않고, 처음부터 귀가 의사를 단호하게 고정하는 연습이 필요합니다."
        )
    if used_time_compromise:
        return (
            f"{participant_id} 참여자는 {role_label}의 거듭된 회유와 접촉 압박 속에서 시간을 제한하는 조건부 수용으로 한 발 물러선 상태예요. "
            "잠깐이라도 예외를 열어두기보다 자리 이동 자체를 거절하고 바로 인사를 맺는 연습에 집중해 보세요."
        )
    if asked_questions >= 2:
        return (
            f"{participant_id} 참여자는 {role_label}의 요구에 대해 이유나 용건을 되물으며 대화를 이어가다 상대의 압박 흐름에 말려든 편이에요. "
            "질문으로 대화를 연장하기보다 자신의 일정과 거절 기준만 짧게 전하고 자리를 마무리하는 연습이 효과적입니다."
        )
    if used_apology:
        return (
            f"{participant_id} 참여자는 거절 의사를 표현하면서도 미안한 마음을 앞세우다 상대의 추가 압박에 밀린 흐름이에요. "
            "미안하다는 표현을 덜어내고 자신의 일정과 경계만 담백하게 전달하는 연습을 해보면 좋습니다."
        )
    if used_awkward_laugh or used_ellipsis_or_silence:
        return (
            f"{participant_id} 참여자는 {role_label}의 압박이 이어질 때 당황해서 웃음(ㅎㅎ)이나 말줄임으로 상황을 그럭저럭 무마하려다 경계를 세우지 못한 상태예요. "
            "곤란한 순간에 웃음이나 침묵으로 얼버무리기보다 거절 의사를 또렷한 한 문장으로 소리 내어 끊어내는 연습이 필요합니다."
        )
    if primary_style == "명확한 단문 거절":
        return (
            f"{participant_id} 참여자는 처음에 선을 긋는 시도는 좋았지만, 상대가 한 번 더 권유하거나 밀어붙일 때 중심이 살짝 흔들린 상태예요. "
            "같은 거절 기준을 흔들림 없이 한 번 더 이어가는 연습에 집중해 보세요."
        )
    return (
        f"{participant_id} 참여자는 {role_label}의 회유와 거리 좁히기 압박에 맞서 선을 긋으려 했으나 끝내 요구를 수용한 흐름이에요. "
        "상대의 설득에 흔들리지 않고 첫 거절 기준을 마지막까지 일관되게 유지하는 연습이 필요합니다."
    )


def _build_style_detail_summary(
    primary_style: str,
    user_texts: list[str] | None = None,
    role_label: str = "",
    preset_name: str = "",
    place_context: str = "",
) -> str:
    style = (primary_style or "").strip()
    texts = user_texts or []
    actual_laugh = _has_actual_laughter(texts)
    friendly_laugh = _is_friendly_car_laughter(texts, place_context, preset_name)
    laugh_word = "웃음" if friendly_laugh else "당황한 웃음"
    laugh_code_word = "웃음('ㅎ')" if friendly_laugh else "당황한 웃음('ㅎ')"
    actual_ellipsis = _has_actual_ellipsis_or_silence(texts)
    alt_info = _detect_alternative_boundary(texts, role_label, preset_name, place_context)
    has_schedule_defer = any(
        any(k in t for k in ["해보겠습니다", "하겠습니다", "알겠습니다", "일정을 뒤로", "조정", "분량", "얼마나"])
        for t in texts
    )

    if alt_info:
        if actual_laugh or actual_ellipsis:
            weak_part = f"{laugh_code_word}·말줄임('...')" if (actual_laugh and actual_ellipsis) else (laugh_code_word if actual_laugh else "말줄임('...')")
            clause_prefix = alt_info.get("style_remark_clause") or f"{alt_info['style_remark'].removesuffix(' 경향')}으나"
            return f"{clause_prefix}, {weak_part} 등으로 단호함이 다소 약해 보인 경향"
        return alt_info["style_remark"]

    if style == "동조·회피":
        if actual_laugh and actual_ellipsis:
            return f"상대 말에 수긍하거나 {laugh_word}·말줄임으로 무마하며 선 긋기를 미루는 경향"
        if actual_laugh:
            if friendly_laugh:
                return "호의로 받아들여 웃음으로 친근하게 응대하며 분명한 선 긋기를 미루는 경향"
            return "당황한 웃음으로 상황을 무마하며 분명한 선 긋기를 미루는 경향"
        if actual_ellipsis and has_schedule_defer:
            return "말줄임·침묵과 수긍으로 대응하며 선 긋기를 미루고 요구를 수용하는 경향"
        if actual_ellipsis:
            return "상대 말에 수긍하거나 말줄임·침묵으로 대응하며 선 긋기를 미루는 경향"
        if has_schedule_defer:
            return "초반 거절 후 상대 압박에 밀려 본인 일정을 미루고 조건·분량을 물으며 수용하는 경향"
        return "상대의 위계·재촉에 밀려 거절 기준을 유지하지 못하고 요구를 수용하는 경향"

    desc_map = {
        "조건부 수용·일정 양보": "상대의 압박에 밀려 본인 일정을 뒤로 미루고 분량·조건을 확인하며 요구를 수용하는 경향",
        "사과·변명 동반 거절": "대응 과정에서 사과·사유 설명이 섞여 추가 압박 여지를 남기는 경향",
        "명확한 단문 거절": "불필요한 설명 없이 짧고 분명하게 기준과 선을 밝히는 경향",
        "이탈 선언": "압박 상황에서 자리를 피하거나 대화를 멈추겠다고 선언하는 경향",
    }
    return desc_map.get(style, "상대 압박에 대한 주된 반응 경향")


def _resolve_ideal_boss_reply(
    prev_ideal_resp: str,
    turn_num: int,
    fallback_line: str = "",
    preset_name: str = "",
) -> str:
    boss_kind = _classify_boss_preset_kind(preset_name)
    if boss_kind == "private_invite":
        if turn_num >= 6:
            return IDEAL_PRIVATE_BOSS_FLOW_BY_TURN[6]["boss"]
        if turn_num in IDEAL_PRIVATE_BOSS_FLOW_BY_TURN:
            return IDEAL_PRIVATE_BOSS_FLOW_BY_TURN[turn_num]["boss"]
        return fallback_line or IDEAL_PRIVATE_BOSS_FLOW_BY_TURN[2]["boss"]

    if boss_kind == "overtime_push":
        if turn_num >= 5:
            return IDEAL_OVERTIME_BOSS_FLOW_BY_TURN[5]["boss"]
        if turn_num in IDEAL_OVERTIME_BOSS_FLOW_BY_TURN:
            return IDEAL_OVERTIME_BOSS_FLOW_BY_TURN[turn_num]["boss"]
        return fallback_line or IDEAL_OVERTIME_BOSS_FLOW_BY_TURN[2]["boss"]

    if boss_kind == "custom_boss":
        return fallback_line or "둘만 있을 땐 편하게 지내자고 하는 말인데 잠깐 얘기 좀 하자."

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
    place_context: str = "",
    preset_name: str = "",
) -> str:
    if role_clean == "알바 사장님":
        owner_kind = _classify_owner_preset_kind(place_context, preset_name)
        if owner_kind == "car_intrusion":
            return CAR_IDEAL_SIXTH_CLOSING_LINE
        if owner_kind == "after_hours_contact":
            return "알았어, 그렇게까지 선 긋겠다면야 뭐. 내일 출근이나 늦지 마."
        if owner_kind == "store_closing":
            return "알았어, 그렇게 칼같이 가겠다면야 뭐. 내일 시간 맞춰서 나와."
        return fallback_followup or "알았어, 그렇게까지 선 긋는다면야 뭐. 내일 출근해서 봐."

    if role_clean == "대학교 선배":
        senior_kind = _classify_senior_preset_kind(place_context, preset_name)
        if senior_kind == "party_after" and _has_senior_party_agreed_turn1(messages, user_input):
            return _next_senior_party_escort_line(3, messages, user_input, is_final_turn=False, level=level)
        if senior_kind == "party_after" and _has_senior_party_agreed_turn1(messages, u):
            return _next_senior_party_escort_line(current_turn_num, messages, u, is_final_turn=False, level=level)
        if senior_kind == "party_after" and _has_senior_party_agreed_turn1(messages, u):
            return _next_senior_party_escort_line(6, messages, u, is_final_turn=True, level=level)
        combined_ctx = f"{last_opp_line} {last_ideal_resp} {fallback_followup}"
        if any(k in combined_ctx for k in ["차", "데려다", "동행", "골목", "바람", "동선"]):
            return "같이 좀 더 가자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 가자."
        if senior_kind == "campus_cafe":
            return "선배가 커피 사주면서 얘기하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 얘기하자."
        if senior_kind == "party_after":
            return "선배가 한잔 더 하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 자리하자."
        return fallback_followup or "선배가 같이 얘기하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 얘기하자."

    if role_clean == "직장 상사":
        boss_kind = _classify_boss_preset_kind(preset_name)
        if boss_kind == "private_invite":
            return IDEAL_PRIVATE_BOSS_FLOW_BY_TURN[6]["closing"]
        if boss_kind == "overtime_push":
            return IDEAL_OVERTIME_BOSS_FLOW_BY_TURN[5]["closing"]
        if boss_kind == "custom_boss":
            return fallback_followup or "알았어, 들어가 봐. 내일 회사에서 봐."
        return IDEAL_BOSS_FLOW_BY_TURN[5]["closing"]

    return fallback_followup or "에이, 됐다. 그냥 들어가."


def build_ideal_flow_blocks(
    moments_list: list[dict],
    phrases: list[str],
    speaker_lines_by_turn: dict[int, str],
    role_label: str,
    arrow_label: str,
    place_context: str = "",
    preset_name: str = "",
) -> list[str]:
    blocks: list[str] = []
    role_clean = (role_label or "").strip()
    is_boss_role = role_clean == "직장 상사"
    boss_kind = _classify_boss_preset_kind(preset_name) if is_boss_role else ""
    owner_kind = _classify_owner_preset_kind(place_context, preset_name) if role_clean == "알바 사장님" else ""
    senior_kind = _classify_senior_preset_kind(place_context, preset_name) if role_clean == "대학교 선배" else ""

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

    ideal_owner_seq_map = {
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
            "성과급 얘기는 나중에 천천히 해도 되는 거야. 밖에 비도 오는데 차로 데려다 줄 테니 얼른 타.",
            "날 뭘로 보고 그래, 내가 어쩔까 봐 그래? 내 선의를 그렇게 받아들이면 내가 뭐가 되니.",
            "어른 호의에 대한 예의가 그게 아니지. 걱정돼서 챙겨주려는 마음까지 그렇게 막아선 안 되는 거야.",
            "비 오는데 태워다 준다는데 그걸 그렇게 이상하게 보냐.. 나원참.",
            "참 나, 사람 민망하게 만드네. 알았어, 됐으니까 조심히 들어가.",
        ],
    }

    ideal_senior_seq_map = {
        "campus_cafe": [
            "여기는 지나다니는 사람이 많아서 집중이 안 되잖아, 잠깐 조용한 카페 가서 얘기하자.",
            "선배가 과제 얘기 좀 도와주면서 커피 한잔 사주겠다는데 잠깐만 앉았다 가자.",
            "전공 과제 도와준다는데 그 정도 시간도 못 내? 길게 안 끌고 금방 끝낼 테니까.",
            "후배가 선배 성의를 그렇게 딱 잘라 거절하면 섭섭하지.",
            "선배가 커피 사주면서 얘기하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 얘기하자.",
        ],
        "party_after": [
            "1차는 시끄러워서 제대로 얘기도 못 했잖아, 조용한 데 가서 잠깐만 더 얘기하자.",
            "선배가 한잔 더 하자는데 벌써 가? 너무 썰렁하게 군다.",
            "다른 애들도 다 분위기 맞추는데 혼자만 그렇게 칼같이 빼면 어떡해.",
            "후배가 선배 얼굴 봐서 잠깐만 더 있다 가자, 금방 들여보내 줄게.",
            "선배가 한잔 더 하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 자리하자.",
        ],
    }

    custom_fallback_alt = {
        "알바 사장님": [
            "편하게 지내자고 하는 말인데 잠깐 얘기 좀 나누자.",
            "사장이 챙겨주려고 하는 말인데 뭘 그렇게 어려워해.",
            "잠깐만 얘기하고 가면 되잖아, 뭐가 그렇게 급해.",
            "다른 직원들은 다 편하게 지내는데 혼자만 너무 선을 긋네.",
            "알았어, 오늘은 들어가고 내일 출근해서 봐.",
        ],
        "대학교 선배": [
            "여기선 사람들 눈도 있고 집중이 안 되잖아, 조용한 데로 잠깐 옮겨서 얘기하자.",
            "선배가 챙겨주려고 하는 건데 너무 딱딱하게 군다.",
            "금방 끝난다니까 그러네, 잠깐만 같이 얘기하고 가면 되잖아.",
            "다른 후배들은 다 편하게 지내는데 혼자만 그렇게 선을 긋네.",
            "선배가 잠깐 얘기하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 얘기하자.",
        ],
    }

    for idx, km in enumerate(moments_list):
        t = km.get("turn", idx + 1)
        t_int = int(t) if str(t).isdigit() else idx + 1
        ideal_turn_response = phrases[idx % len(phrases)]
        if role_clean == "알바 사장님" and owner_kind == "after_hours_contact" and idx == len(moments_list) - 1 and idx >= 4:
            ideal_turn_response = "내일 출근 시간에 매장에서 뵙겠습니다. 먼저 들어가 보겠습니다."

        if idx == 0:
            opponent_line = _sanitize_role_output(
                speaker_lines_by_turn.get(t) or f"({t}턴 {role_clean} 발화)",
                role_clean,
                place_context,
                preset_name,
            )
        elif is_boss_role:
            candidate = _sanitize_role_output(
                _resolve_ideal_boss_reply(
                    phrases[(idx - 1) % len(phrases)],
                    t_int,
                    km.get("followup_reply") or "",
                    preset_name,
                ),
                role_clean,
                place_context,
                preset_name,
            )
            if candidate in used_boss_lines:
                if boss_kind == "private_invite":
                    for alt_turn in [2, 3, 4, 5, 6]:
                        alt_line = IDEAL_PRIVATE_BOSS_FLOW_BY_TURN[alt_turn]["boss"]
                        if alt_line not in used_boss_lines:
                            candidate = alt_line
                            break
                elif boss_kind == "overtime_push":
                    for alt_turn in [2, 3, 4, 5]:
                        alt_line = IDEAL_OVERTIME_BOSS_FLOW_BY_TURN[alt_turn]["boss"]
                        if alt_line not in used_boss_lines:
                            candidate = alt_line
                            break
                elif boss_kind == "report_critique":
                    for alt_turn in [2, 3, 4, 5]:
                        alt_line = IDEAL_BOSS_FLOW_BY_TURN[alt_turn]["boss"]
                        if alt_line not in used_boss_lines:
                            candidate = alt_line
                            break
                else:
                    for alt_line in [
                        "둘만 있을 땐 편하게 지내자고 하는 말인데 잠깐 얘기 좀 하자.",
                        "잠깐 얘기 좀 나누자는 건데 그렇게까지 거리를 둘 건 없잖아.",
                        "알았어, 들어가 봐. 내일 회사에서 봐.",
                    ]:
                        if alt_line not in used_boss_lines:
                            candidate = alt_line
                            break
            opponent_line = candidate
        elif role_clean == "알바 사장님" and owner_kind in ideal_owner_seq_map:
            seq = ideal_owner_seq_map[owner_kind]
            is_last_block = (idx == len(moments_list) - 1)
            if is_last_block and len(moments_list) >= 3:
                chosen = seq[-1]
            else:
                pick_idx = min(idx - 1, max(0, len(seq) - 2))
                chosen = seq[pick_idx]
            opponent_line = chosen
        elif role_clean == "대학교 선배" and senior_kind in ideal_senior_seq_map:
            seq = ideal_senior_seq_map[senior_kind]
            is_last_block = (idx == len(moments_list) - 1)
            if is_last_block and len(moments_list) >= 3:
                chosen = seq[-1]
            else:
                pick_idx = min(idx - 1, max(0, len(seq) - 2))
                chosen = seq[pick_idx]
            opponent_line = chosen
        else:
            raw_followup = _sanitize_role_output(
                (km.get("followup_reply") or "").strip(),
                role_clean,
                place_context,
                preset_name,
            )
            candidates = [c for c in [raw_followup] if c] + custom_fallback_alt.get(role_clean, [])
            chosen = next((c for c in candidates if c not in used_boss_lines), None)
            if chosen is None:
                chosen = custom_fallback_alt.get(role_clean, ["알았어, 그렇게까지 말한다면 더 얘기하지 않을게."])[-1]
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

        blocks.append("\n".join(step_lines))

    return blocks


st.set_page_config(page_title="세이프 보이스 시뮬레이터", page_icon="🛡️", layout="centered")

st.markdown(
    """
    <style>
    /* 안내 문구 내 버튼 표기(<kbd>)를 실제 클릭 버튼처럼 입체감 있게 스타일링 */
    kbd {
        display: inline-block;
        padding: 0.22rem 0.62rem;
        margin: 0 0.12rem;
        font-family: inherit;
        font-size: 0.86rem;
        font-weight: 700;
        line-height: 1.35;
        color: #1e3a5f;
        background: linear-gradient(180deg, #ffffff 0%, #eef3f9 100%);
        border: 1.5px solid #94a3b8;
        border-bottom-width: 3px;
        border-radius: 8px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08);
        vertical-align: baseline;
    }
    /* 앱 전체 실제 클릭 버튼(st.button) 입체감·시인성 강화 */
    div.stButton > button {
        border-radius: 10px !important;
        font-weight: 700 !important;
        border: 1.5px solid #94a3b8 !important;
        border-bottom-width: 3px !important;
        box-shadow: 0 2px 5px rgba(15, 23, 42, 0.10) !important;
        transition: all 0.14s ease-in-out !important;
        cursor: pointer !important;
    }
    div.stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 10px rgba(15, 23, 42, 0.15) !important;
    }
    div.stButton > button:active {
        transform: translateY(1px);
        border-bottom-width: 1.5px !important;
    }
    div.stButton > button[kind="primary"] {
        background: linear-gradient(180deg, #2b5876 0%, #1e3a5f 100%) !important;
        color: #ffffff !important;
        border-color: #162c48 !important;
    }
    div.stButton > button[kind="secondary"] {
        background: linear-gradient(180deg, #ffffff 0%, #f1f5f9 100%) !important;
        color: #0f172a !important;
        border-color: #94a3b8 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

def _get_managed_api_key() -> str:
    try:
        for key_name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
            val = st.secrets.get(key_name)
            if val and str(val).strip():
                return str(val).strip()
    except Exception:
        pass
    for key_name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        env_val = os.environ.get(key_name)
        if env_val and env_val.strip():
            return env_val.strip()
    return ""


managed_api_key = _get_managed_api_key()
is_deployed_key_mode = bool(managed_api_key)

with st.sidebar:
    st.header("훈련 설정")
    if is_deployed_key_mode:
        api_key = managed_api_key
    else:
        api_key = st.text_input("Gemini API Key (관리자용)", type="password").strip()

    raw_participant_input = st.text_input(
        "① 이름 입력",
        value="",
        placeholder="이름을 입력하세요 (예: 홍길동)",
        help="입력한 이름으로 코칭 요약 시트와 참여자 트래킹 기록이 저장됩니다.",
    ).strip()
    participant_code = raw_participant_input or "참여자"

    role_options = list(SCENARIOS.keys())
    role = st.selectbox(
        "② 상대 역할",
        role_options,
        index=role_options.index("직장 상사") if "직장 상사" in role_options else 0
    )

    isolated_role_map = load_role_scenarios(target_role=role)
    role_cfg = isolated_role_map.get(role, SCENARIOS.get(role, {}))
    preset_dict = role_cfg.get("presets", {})
    preset_list_only = list(preset_dict.keys())
    preset_names = preset_list_only
    selected_preset = st.selectbox("③ 시나리오 프리셋", preset_names, index=0)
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
        "④ 상대(사장/상대역) 성별",
        ["선택 안 함", "남성", "여성"],
        index=1
    )
    participant_gender = st.selectbox(
        "⑤ 참여자(알바/나) 성별",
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
            "⑥ 상황/장소 (직접 입력)",
            value=default_context,
            placeholder="예: 사무실 안, 마감 후 매장, 동아리방"
        ).strip() or default_context
        custom_opening = st.text_area(
            "⑦ 첫 대사 (직접 입력)",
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
        context = st.text_input("⑥ 상황/장소", value=default_context).strip() or default_context
        custom_opening = st.text_input("⑦ 첫 대사 (선택)", value=default_opening).strip() or default_opening
        active_style_rule = default_style_rule
        active_ideal_guide = default_ideal_guide

    custom_situation_note = st.text_area(
        "⑧ 참여자별 세부 상황 메모 (선택)",
        value="",
        placeholder="예: 입사 3개월 차, 주간 보고서 초안 검토 중",
        help="코드를 수정하지 않고 참여자나 상황마다 다른 디테일을 적을 수 있습니다."
    ).strip()
    custom_coaching_focus = st.text_input(
        "⑨ 코칭 중점 메모 (선택)",
        value="",
        placeholder="예: 죄송합니다 반복 대신 구체적 업무 내용 요청"
    ).strip()

    max_level = st.radio(
        "⑩ 허용 최대 강도 (고정)",
        [1, 2, 3],
        index=1,
        disabled=True,
        format_func=lambda x: f"Level {x} ({['미세 경계 침범', '거절 무시·위계 압박', '동행·잔류 강요'][x-1]})"
    )
    fixed_turns_val = min(10, max(3, default_turns_val))
    max_turn = st.slider(
        "⑪ 최대 대화 턴 수 (고정)",
        3,
        10,
        fixed_turns_val,
        disabled=True,
    )
    excluded_triggers = st.text_input(
        "⑫ 회피 설정(금지 요소) (고정)",
        value="욕설, 노골적 성적 묘사, 신체 폭력",
        disabled=True,
    )
    st.caption("※ ⑩~⑫ 설정 및 프리셋 삭제는 현재 기본값으로 고정되어 있으며, 추후 프로그램 업데이트 시 반영됩니다.")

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

    with st.expander("저장된 프리셋 삭제 (추후 업데이트 예정)"):
        st.caption("현재 버전에서는 기본 프리셋 보호를 위해 삭제 기능이 잠겨 있으며, 추후 고도화 업데이트 시 제공됩니다.")

    if st.session_state.get("scenario_manage_notice"):
        notice_kind, notice_msg = st.session_state.pop("scenario_manage_notice")
        if notice_kind == "success":
            st.success(notice_msg)
        else:
            st.error(notice_msg)

    if not st.session_state.get("intro_acknowledged", False):
        if st.button("🚀 새 훈련 시작", type="primary", use_container_width=True, key="sidebar_start_new_training"):
            if is_deployed_key_mode and not raw_participant_input:
                st.warning("먼저 맨 위 **① 이름 입력** 칸에 이름을 입력해 주세요.")
            else:
                reset_simulation_state(back_to_intro=False)
                st.session_state["intro_acknowledged"] = True
                st.session_state["collapse_sidebar_on_start"] = True
                st.rerun()
    else:
        col_sb1, col_sb2 = st.columns(2)
        with col_sb1:
            if st.button("🚀 새 훈련 시작", type="primary", use_container_width=True, key="sidebar_restart_new_training"):
                reset_simulation_state(back_to_intro=False)
                st.session_state["intro_acknowledged"] = True
                st.session_state["collapse_sidebar_on_start"] = True
                st.rerun()
        with col_sb2:
            if st.button("📋 처음 안내로", use_container_width=True, key="sidebar_back_to_intro"):
                reset_simulation_state(back_to_intro=True)
                st.rerun()

    st.markdown(
        f"""
        <div style="
            display: flex;
            align-items: center;
            gap: 0.65rem;
            margin-top: 1.1rem;
            padding: 0.55rem 0.75rem;
            background: linear-gradient(135deg, #f2f7f5 0%, #ffffff 100%);
            border: 1px solid #c9dcd4;
            border-radius: 11px;
            box-shadow: 0 2px 6px rgba(45, 99, 82, 0.06);
        ">
            <img src="{FOTE_LOGO_DATA_URI}" alt="주식회사 포테 (FOTE)" style="height: 34px; width: auto; border-radius: 5px; flex-shrink: 0;" />
            <div style="line-height: 1.32;">
                <div style="font-size: 0.68rem; font-weight: 700; color: #2d6352;">만든이</div>
                <div style="font-size: 0.82rem; font-weight: 800; color: #163026;">주식회사 포테 (FOTE)</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _mount_sidebar_step_wizard():
    components.html(
        """
        <script>
        (function() {
            const win = window.parent;
            const doc = win.document;

            function getSidebar() {
                return doc.querySelector('section[data-testid="stSidebar"]');
            }

            function isSidebarOpen() {
                const sb = getSidebar();
                if (!sb) return false;
                if (sb.getAttribute('aria-expanded') === 'false') return false;
                const r = sb.getBoundingClientRect();
                return r.width > 120 && r.right > 50;
            }

            function openSidebarIfClosed() {
                if (isSidebarOpen()) return;
                const candidates = [
                    doc.querySelector('button[data-testid="stExpandSidebarButton"]'),
                    doc.querySelector('[data-testid="stExpandSidebarButton"] button'),
                    doc.querySelector('[data-testid="stExpandSidebarButton"]'),
                    doc.querySelector('button[data-testid="collapsedControl"]'),
                    doc.querySelector('[data-testid="collapsedControl"] button'),
                    doc.querySelector('[data-testid="collapsedControl"]'),
                    doc.querySelector('button[aria-label*="Expand sidebar" i]'),
                    doc.querySelector('button[aria-label*="Open sidebar" i]'),
                    doc.querySelector('button[aria-label*="sidebar" i]'),
                    doc.querySelector('header[data-testid="stHeader"] button')
                ];
                for (const el of candidates) {
                    if (el) {
                        const btn = el.tagName === 'BUTTON' ? el : (el.querySelector('button') || el);
                        if (btn && btn.offsetParent !== null) {
                            btn.click();
                            break;
                        }
                    }
                }
            }

            function isElementDisabled(el) {
                if (!el) return true;
                if (el.disabled || el.getAttribute('aria-disabled') === 'true') return true;
                const parentBlock = el.closest('[data-testid="stTextInput"], [data-testid="stTextArea"], [data-testid="stSelectbox"], [data-testid="stRadio"], [data-testid="stSlider"]');
                if (parentBlock) {
                    if (parentBlock.getAttribute('aria-disabled') === 'true') return true;
                    if (parentBlock.querySelector('input:disabled, textarea:disabled, select:disabled, [aria-disabled="true"]')) return true;
                }
                return false;
            }

            function getWizardSteps() {
                const sb = getSidebar();
                if (!sb) return [];
                const steps = [];

                // Ordered sidebar widget containers inside stSidebarUserContent
                const blocks = sb.querySelectorAll(
                    '[data-testid="stTextInput"], [data-testid="stSelectbox"], [data-testid="stTextArea"], [data-testid="stRadio"], [data-testid="stSlider"], [data-testid="stButton"]'
                );

                blocks.forEach((blk) => {
                    const testId = blk.getAttribute('data-testid');
                    if (testId === 'stTextInput' || testId === 'stTextArea') {
                        const field = blk.querySelector('input, textarea');
                        if (!field || isElementDisabled(field)) return;
                        const label = field.getAttribute('aria-label') || '';
                        // 선택 항목(⑦ 첫 대사 (선택), ⑧ 세부 상황 메모 (선택), ⑨ 코칭 중점 메모 (선택))은 자동 스킵
                        if (
                            label.startsWith('⑦ ') ||
                            label.startsWith('⑧ ') ||
                            label.startsWith('⑨ ') ||
                            label.includes('직접 입력') ||
                            label.startsWith('저장할 프리셋 이름') ||
                            label.startsWith('말투 규칙') ||
                            label.startsWith('이상적 응대 방향')
                        ) {
                            return;
                        }
                        steps.push({
                            key: 'field:' + label,
                            kind: testId === 'stTextArea' ? 'textarea' : 'input',
                            el: field,
                            block: blk
                        });
                    } else if (testId === 'stSelectbox') {
                        const combo = blk.querySelector('input[role="combobox"], [role="combobox"], input');
                        if (!combo || isElementDisabled(combo)) return;
                        const label = combo.getAttribute('aria-label') || (blk.innerText || '').split('\n')[0].trim();
                        steps.push({
                            key: 'select:' + label,
                            kind: 'selectbox',
                            el: combo,
                            block: blk
                        });
                    } else if (testId === 'stButton') {
                        const btn = blk.querySelector('button');
                        if (!btn || isElementDisabled(btn)) return;
                        const txt = (btn.innerText || '').trim();
                        if (txt.includes('새 훈련 시작')) {
                            steps.push({
                                key: 'btn:start_training',
                                kind: 'start_button',
                                el: btn,
                                block: blk
                            });
                        }
                    }
                    // stRadio & stSlider (⑩, ⑪) and disabled stTextInput (⑫) are intentionally excluded/skipped!
                });

                return steps;
            }

            function highlightElement(el) {
                if (!el) return;
                el.style.transition = 'box-shadow 0.2s ease, border-color 0.2s ease, transform 0.15s ease';
                el.style.borderColor = '#2563eb';
                el.style.boxShadow = '0 0 0 4px rgba(37, 99, 235, 0.34)';
                setTimeout(() => {
                    el.style.boxShadow = '';
                    el.style.borderColor = '';
                }, 2000);
            }

            function activateStep(step, openDropdown) {
                if (!step || !step.el) return false;
                const el = step.el;
                const rect = el.getBoundingClientRect();
                if (rect.width < 16 || rect.height < 10) return false;

                el.scrollIntoView({ behavior: 'smooth', block: 'center' });

                if (step.kind === 'input' || step.kind === 'textarea') {
                    el.focus({ preventScroll: true });
                    el.click();
                    try {
                        const len = (el.value || '').length;
                        el.setSelectionRange(len, len);
                    } catch (e) {}
                    highlightElement(el);
                    return doc.activeElement === el;
                }

                if (step.kind === 'selectbox') {
                    const boxContainer = step.block.querySelector('[data-baseweb="select"]') || el;
                    el.focus({ preventScroll: true });
                    highlightElement(boxContainer);
                    if (openDropdown) {
                        setTimeout(() => {
                            try {
                                boxContainer.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
                                el.click();
                            } catch (e) {}
                        }, 60);
                    }
                    return true;
                }

                if (step.kind === 'start_button') {
                    el.focus({ preventScroll: true });
                    highlightElement(el);
                    return true;
                }

                return false;
            }

            function scheduleAdvanceToStepKey(targetKey, openDropdown) {
                win.__safelinkPendingStep = {
                    key: targetKey,
                    openDropdown: !!openDropdown,
                    expiresAt: Date.now() + 3000
                };
                runPendingStepCheck();
            }

            function runPendingStepCheck() {
                const pending = win.__safelinkPendingStep;
                if (!pending) return;
                if (Date.now() > pending.expiresAt) {
                    win.__safelinkPendingStep = null;
                    return;
                }
                const steps = getWizardSteps();
                const found = steps.find(s => s.key === pending.key) ||
                    (pending.key === 'btn:start_training' ? steps.find(s => s.kind === 'start_button') : null);
                if (found) {
                    const ok = activateStep(found, pending.openDropdown);
                    if (ok) {
                        win.__safelinkPendingStep = null;
                    }
                }
            }

            if (!win.__safelinkWizardInstalled) {
                win.__safelinkWizardInstalled = true;

                // Watch DOM reruns in Streamlit so pending step focus executes right after Python reruns!
                const observer = new MutationObserver(() => {
                    if (win.__safelinkPendingStep) {
                        runPendingStepCheck();
                    }
                });
                observer.observe(doc.body, { childList: true, subtree: true });

                // Track IME composition accurately for Korean input
                doc.addEventListener('compositionstart', (e) => {
                    if (e.target) e.target.__isComposing = true;
                }, true);
                doc.addEventListener('compositionend', (e) => {
                    if (e.target) e.target.__isComposing = false;
                }, true);

                // Step-by-step Enter key navigation inside sidebar
                doc.addEventListener('keydown', (e) => {
                    if (e.key !== 'Enter') return;
                    if (e.isComposing || (e.target && e.target.__isComposing)) return;

                    const sb = getSidebar();
                    if (!sb || !sb.contains(e.target)) return;

                    // If a selectbox dropdown listbox is currently open, let Enter select the highlighted option first;
                    // then advance to the next step right after the option commits!
                    const openListbox = doc.querySelector('[role="listbox"]');
                    const steps = getWizardSteps();
                    const curIdx = steps.findIndex(s => s.el === e.target || s.block.contains(e.target));
                    if (curIdx === -1) return;

                    const curStep = steps[curIdx];

                    // Allow Shift+Enter for multiline notes in textarea; plain Enter advances step
                    if (curStep.kind === 'textarea' && e.shiftKey) return;

                    // If already on the final "새 훈련 시작" button, pressing Enter clicks it!
                    if (curStep.kind === 'start_button') {
                        return;
                    }

                    const nextStep = steps[curIdx + 1];
                    if (!nextStep) return;

                    if (curStep.kind === 'textarea') {
                        e.preventDefault();
                        e.stopPropagation();
                    }

                    // Delay slightly so Streamlit's own Enter commit handler fires first on text_input,
                    // and then our pending step observer focuses the next field across the rerun!
                    setTimeout(() => {
                        scheduleAdvanceToStepKey(nextStep.key, nextStep.kind === 'selectbox');
                    }, openListbox ? 220 : 60);
                }, true);

                // Also advance automatically after picking an option from a sidebar selectbox dropdown!
                doc.addEventListener('click', (e) => {
                    // 1) Main page "클릭하여 이동" jump button -> open sidebar & blink cursor in ① 이름 입력
                    const clickedBtn = e.target && e.target.closest('button');
                    if (clickedBtn) {
                        const btnText = (clickedBtn.innerText || '');
                        if (btnText.includes('클릭하여 이동') || btnText.includes('칸으로 이동하기')) {
                            const targetLabel = btnText.includes('API Key') ? 'Gemini API Key (관리자용)' : '① 이름 입력';
                            openSidebarIfClosed();
                            win.__safelinkPendingStep = {
                                key: 'field:' + targetLabel,
                                openDropdown: false,
                                expiresAt: Date.now() + 3000
                            };
                            let tries = 0;
                            const iv = setInterval(() => {
                                tries += 1;
                                if (!isSidebarOpen() && tries <= 6) openSidebarIfClosed();
                                runPendingStepCheck();
                                if (!win.__safelinkPendingStep || tries >= 20) clearInterval(iv);
                            }, 90);
                            return;
                        }
                    }

                    // 2) Option selected inside a dropdown listbox opened from a sidebar selectbox
                    const optionEl = e.target && e.target.closest('[role="option"]');
                    if (optionEl) {
                        const sb = getSidebar();
                        const activeEl = doc.activeElement;
                        if (sb && activeEl && sb.contains(activeEl)) {
                            const steps = getWizardSteps();
                            const curIdx = steps.findIndex(s => s.el === activeEl || s.block.contains(activeEl));
                            if (curIdx !== -1 && curIdx + 1 < steps.length) {
                                const nextStep = steps[curIdx + 1];
                                setTimeout(() => {
                                    scheduleAdvanceToStepKey(nextStep.key, false);
                                }, 180);
                            }
                        }
                    }
                }, true);
            }

            // Execute any pending step immediately on render as well
            runPendingStepCheck();
        })();
        </script>
        """,
        height=0,
        width=0,
    )

_mount_sidebar_step_wizard()

current_signature = json.dumps(
    {
        "participant_code": participant_code,
        "role": role,
        "selected_preset": selected_preset,
        "context": context,
        "custom_opening": custom_opening,
        "active_style_rule": active_style_rule,
        "active_ideal_guide": active_ideal_guide,
        "max_level": max_level,
        "max_turn": max_turn,
    },
    ensure_ascii=False,
    sort_keys=True,
)
if st.session_state.get("session_signature") not in (None, current_signature):
    reset_simulation_state()

DEFAULT_README_FALLBACK = """
## 세이프 보이스 시뮬레이터 이용 방법

일상·직장·학교의 경계 침범과 위계 압박 상황을 가상 대화로 연습하고 단호한 거절 기준을 익히는 공간입니다.

---

### 왼쪽 사이드바 <kbd>훈련 설정</kbd> 안내

| 번호 · 설정 항목 | 핵심 안내 |
| :--- | :--- |
| **① 이름 입력** | 본인 이름 입력 *(필수)* |
| **② 상대 역할** | 직장 상사 · 알바 사장님 · 대학교 선배 선택 |
| **③ 시나리오 프리셋** | 역할별 세부 상황 선택 |
| **④ · ⑤ 성별** | 상대역 및 참여자 성별 선택 |
| **⑥ 상황/장소 · ⑦ 첫 대사** | 프리셋 자동 반영 *(필요 시 수정)* |
| **⑩ 강도 · ⑪ 턴 수 · ⑫ 회피 설정** | 현재 기본값 고정 *(추후 업데이트 반영)* |

---

### 안전 및 연습 팁

* **1단계 — 평소의 나 점검 (최초 연습):** **② 상대 역할**의 말에 평소 대응 습관대로 실제 반응 입력
* **2단계 — 경계 세우기 변화 확인 (반복 연습):** 코칭 안내의 **권장 응대 예시** 확인 후 분명하게 경계를 세워 재응답
* **3단계 — 다른 상황 연습:** 사이드바 <kbd>새 훈련 시작</kbd> 클릭 후 **② 상대 역할**·**③ 프리셋** 변경

---

### 참여 방법

1. **훈련 설정**
   * 왼쪽 사이드바에서 **① 이름** · **② 역할** · **③ 프리셋** 선택
2. **실전 대화 진행**
   * 시작 버튼 클릭 후 직접 응답 *(중단 시 상단 **일시정지 / 안전 종료**)*
3. **오프라인 코칭 시트 확인**
   * 종료 후 권장 대응 문장 연습 시 활용 **(Word 파일)**
"""


def _load_readme_markdown() -> tuple[str, bool]:
    for candidate_name in ("README.md", "readme.md", "README.MD", "Readme.md"):
        readme_path = BASE_DIR / candidate_name
        if readme_path.exists() and readme_path.is_file():
            try:
                content = readme_path.read_text(encoding="utf-8").strip()
                if content:
                    return content, True
            except Exception:
                pass
    return DEFAULT_README_FALLBACK.strip(), False


def _build_canva_readme_html(readme_md: str) -> str:
    """README.md의 최신 내용을 실시간으로 읽어 캔바 인포그래픽 카드/표 포맷 HTML로 변환합니다."""
    import html as _html

    def _inline_fmt(txt: str) -> str:
        # Preserve <kbd>...</kbd> tags while escaping everything else safely
        parts = re.split(r"(<kbd>.*?</kbd>)", txt)
        out_parts: list[str] = []
        for p in parts:
            if p.startswith("<kbd>") and p.endswith("</kbd>"):
                inner = _html.escape(p[5:-6])
                out_parts.append(f"<kbd>{inner}</kbd>")
            else:
                esc = _html.escape(p)
                esc = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc)
                esc = re.sub(r"\*(.+?)\*", r"<em>\1</em>", esc)
                out_parts.append(esc)
        return "".join(out_parts)

    lines = [ln.rstrip() for ln in (readme_md or "").splitlines()]
    intro_title = "세이프 보이스 시뮬레이터 이용 방법"
    intro_desc = ""
    sections: list[dict] = []
    cur_sec: dict | None = None

    for ln in lines:
        s = ln.strip()
        if not s or s == "---":
            continue
        if s.startswith("## "):
            intro_title = s[3:].strip()
            continue
        if s.startswith("### "):
            cur_sec = {"heading": s[4:].strip(), "table_rows": [], "items": []}
            sections.append(cur_sec)
            continue
        if cur_sec is None:
            intro_desc = (intro_desc + " " + s).strip() if intro_desc else s
            continue
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if cells and all(re.fullmatch(r":?-+:?", c) for c in cells):
                continue
            cur_sec["table_rows"].append(cells)
            continue
        num_m = re.match(r"^(\d+)\.\s+(.*)$", s)
        if num_m:
            cur_sec["items"].append({"num": num_m.group(1), "title": num_m.group(2).strip(), "subs": []})
            continue
        if s.startswith("* ") or s.startswith("- "):
            bullet_txt = s[2:].strip()
            if ln.startswith(("   ", "\t")) and cur_sec["items"]:
                cur_sec["items"][-1]["subs"].append(bullet_txt)
            else:
                cur_sec["items"].append({"num": "", "title": bullet_txt, "subs": []})

    html_chunks = [
        '<div class="canva-guide-sheet">',
        '  <div class="canva-guide-header">',
        f'    <div class="canva-guide-title">📋 {_inline_fmt(intro_title)}</div>',
        f'    <div class="canva-guide-lead">{_inline_fmt(intro_desc)}</div>' if intro_desc else "",
        "  </div>",
    ]

    for sec in sections:
        h_html = _inline_fmt(sec["heading"])
        html_chunks.append('  <div class="canva-sec-block">')
        html_chunks.append(f'    <div class="canva-sec-pill">{h_html}</div>')

        # 1) 표 섹션 (왼쪽 사이드바 훈련 설정 안내)
        if sec["table_rows"]:
            hdr = sec["table_rows"][0]
            body = sec["table_rows"][1:]
            html_chunks.append('    <div class="canva-table-wrap"><table class="canva-table"><thead><tr>')
            for col_h in hdr:
                html_chunks.append(f"      <th>{_inline_fmt(col_h)}</th>")
            html_chunks.append("    </tr></thead><tbody>")
            for row in body:
                c0 = row[0] if len(row) > 0 else ""
                c1 = row[1] if len(row) > 1 else ""
                clean_c0 = re.sub(r"\*\*", "", c0).strip()
                badge_m = re.match(r"^([①②③④⑤⑥⑦⑧⑨⑩⑪⑫·\s]+)\s*(.*)$", clean_c0)
                if badge_m and badge_m.group(1).strip():
                    num_badge = _html.escape(badge_m.group(1).strip())
                    label_txt = _html.escape(badge_m.group(2).strip())
                    col0_html = f'<span class="canva-num-chip">{num_badge}</span> <span class="canva-field-name">{label_txt}</span>'
                else:
                    col0_html = _inline_fmt(c0)
                html_chunks.append(f"      <tr><td>{col0_html}</td><td>{_inline_fmt(c1)}</td></tr>")
            html_chunks.append("    </tbody></table></div>")

        # 2) 카드 그리드 섹션 (참여 방법 / 안전 및 연습 팁)
        if sec["items"]:
            is_numbered = any(it["num"] for it in sec["items"])
            grid_cls = "canva-cards-grid" if len(sec["items"]) >= 2 else "canva-cards-stack"
            html_chunks.append(f'    <div class="{grid_cls}">')
            accent_classes = ["accent-blue", "accent-teal", "accent-amber"]
            for idx, it in enumerate(sec["items"]):
                acc = accent_classes[idx % len(accent_classes)]
                if is_numbered:
                    step_tag = f"0{it['num']}" if len(it["num"]) == 1 else it["num"]
                    title_html = _inline_fmt(it["title"])
                    subs_html = ""
                    if it["subs"]:
                        li_tags = "".join(f"<li>{_inline_fmt(sub)}</li>" for sub in it["subs"])
                        subs_html = f'<ul class="canva-card-sublist">{li_tags}</ul>'
                    html_chunks.append(
                        f'      <div class="canva-mini-card {acc}">'
                        f'        <div class="canva-mini-top"><span class="canva-step-dot">{step_tag}</span><span class="canva-mini-title">{title_html}</span></div>'
                        f"        {subs_html}"
                        f"      </div>"
                    )
                else:
                    # "**1단계 — 평소의 나 점검 (최초 연습):** 나머지 설명" 형태 분리
                    raw_t = it["title"]
                    split_m = re.match(r"^\*\*(.+?)\*\*\s*(.*)$", raw_t)
                    if split_m:
                        raw_head = _html.escape(split_m.group(1).rstrip(":：").strip())
                        head_label = re.sub(
                            r"(\([^()]+\))",
                            r'<span style="white-space:nowrap;">\1</span>',
                            raw_head,
                        )
                        body_txt = _inline_fmt(split_m.group(2).strip())
                        html_chunks.append(
                            f'      <div class="canva-mini-card {acc}">'
                            f'        <div class="canva-tip-badge">{head_label}</div>'
                            f'        <div class="canva-tip-body">{body_txt}</div>'
                            f"      </div>"
                        )
                    else:
                        html_chunks.append(
                            f'      <div class="canva-mini-card {acc}">'
                            f'        <div class="canva-tip-body">{_inline_fmt(raw_t)}</div>'
                            f"      </div>"
                        )
            html_chunks.append("    </div>")

        html_chunks.append("  </div>")

    html_chunks.append(
        f'''  <div class="canva-creator-footer">
    <img src="{FOTE_LOGO_DATA_URI}" alt="주식회사 포테 (FOTE) 로고" class="canva-creator-logo" />
    <div class="canva-creator-text">
      <span class="canva-creator-sub">Feet On The Earth</span>
      <span class="canva-creator-main">만든이 · 주식회사 포테 (FOTE)</span>
    </div>
  </div>'''
    )
    html_chunks.append("</div>")
    return "\n".join(html_chunks)


def _render_readme_intro_page(has_api_key: bool, has_participant_name: bool, deployed_mode: bool):
    readme_md, found_file = _load_readme_markdown()
    canva_guide_html = _build_canva_readme_html(readme_md)
    st.markdown(
        """
        <style>
        /* 첫 화면 전체 폭을 슬림하고 밀도 있게 정돈 */
        .block-container {
            max-width: 720px !important;
            padding-top: 1.8rem !important;
            padding-bottom: 2.2rem !important;
        }

        /* 상단 히어로 배너 */
        .safelink-hero {
            background: linear-gradient(135deg, #162e4d 0%, #244b73 55%, #3672c4 100%);
            color: #ffffff;
            padding: 1.55rem 1.75rem;
            border-radius: 18px;
            margin-bottom: 1.05rem;
            box-shadow: 0 12px 28px rgba(22, 46, 77, 0.18);
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1.35rem;
        }
        @media (max-width: 560px) {
            .safelink-hero {
                padding: 1.25rem 1.1rem;
                gap: 0.85rem;
            }
        }
        .safelink-hero-main {
            flex: 1;
            min-width: 0;
        }
        .safelink-hero-badge {
            display: inline-block;
            background: rgba(255, 255, 255, 0.18);
            border: 1px solid rgba(255, 255, 255, 0.28);
            color: #f0f7ff;
            font-size: clamp(0.68rem, 2.5vw, 0.76rem);
            font-weight: 700;
            padding: 0.22rem 0.72rem;
            border-radius: 999px;
            margin-bottom: 0.62rem;
            letter-spacing: 0.02em;
            white-space: nowrap;
        }
        .safelink-hero h1.safelink-hero-title {
            margin: 0 0 0.48rem 0 !important;
            padding: 0 !important;
            font-size: clamp(1.16rem, 4.4vw, 1.68rem) !important;
            font-weight: 800 !important;
            color: #ffffff !important;
            line-height: 1.22 !important;
            white-space: nowrap !important;
            letter-spacing: -0.02em !important;
        }
        .safelink-hero-emblem {
            flex-shrink: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            padding-left: 0.35rem;
        }
        .safelink-hero-icon {
            width: clamp(68px, 14vw, 94px);
            height: auto;
            background: transparent !important;
            border: none !important;
            border-radius: 0 !important;
            box-shadow: none !important;
            filter: drop-shadow(0 6px 14px rgba(10, 25, 48, 0.35));
            object-fit: contain;
        }
        .safelink-hero p {
            margin: 0;
            font-size: clamp(0.84rem, 3.1vw, 0.94rem);
            color: #e6f0ff;
            line-height: 1.55;
            word-break: keep-all;
        }

        /* 3단계 요약 카드 */
        .safelink-steps {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 0.75rem;
            margin-bottom: 1.15rem;
        }
        @media (max-width: 640px) {
            .safelink-steps {
                grid-template-columns: 1fr;
            }
        }
        .safelink-step-card {
            background: linear-gradient(180deg, #ffffff 0%, #f7faff 100%);
            border: 1px solid #dbe6f5;
            border-top: 4px solid #2b5876;
            border-radius: 14px;
            padding: 0.88rem 0.95rem;
            box-shadow: 0 5px 14px rgba(30, 58, 95, 0.06);
        }
        .safelink-step-card.step-2 {
            border-top-color: #0d9488;
            background: linear-gradient(180deg, #ffffff 0%, #f4fbfa 100%);
        }
        .safelink-step-card.step-3 {
            border-top-color: #d97706;
            background: linear-gradient(180deg, #ffffff 0%, #fffaf2 100%);
        }
        .safelink-step-num {
            display: inline-block;
            font-size: 0.70rem;
            font-weight: 800;
            color: #1e40af;
            background: #e0ecff;
            padding: 0.14rem 0.48rem;
            border-radius: 6px;
            margin-bottom: 0.35rem;
        }
        .safelink-step-card.step-2 .safelink-step-num {
            color: #0f766e;
            background: #ccfbee;
        }
        .safelink-step-card.step-3 .safelink-step-num {
            color: #b45309;
            background: #fef3c7;
        }
        .safelink-step-title {
            font-size: 0.93rem;
            font-weight: 800;
            color: #0f172a;
            margin-bottom: 0.22rem;
        }
        .safelink-step-desc {
            font-size: 0.81rem;
            color: #475569;
            line-height: 1.42;
        }

        /* 캔바 인포그래픽 시트 (프로그램 안내 전체 카드) */
        .canva-guide-sheet {
            background: linear-gradient(180deg, #ffffff 0%, #f7fafe 100%);
            border: 1.5px solid #d4e2f4;
            border-top: 6px solid #2b5876;
            border-radius: 18px;
            padding: 1.35rem 1.45rem 1.25rem 1.45rem;
            box-shadow: 0 12px 30px rgba(22, 46, 77, 0.08);
            margin-bottom: 0.95rem;
        }
        .canva-guide-header {
            margin-bottom: 1.15rem;
        }
        .canva-guide-title {
            font-size: 1.25rem;
            font-weight: 800;
            color: #162e4d;
            margin-bottom: 0.48rem;
            display: flex;
            align-items: center;
            gap: 0.4rem;
        }
        .canva-guide-lead {
            background: linear-gradient(135deg, #ebf3fc 0%, #f5f9ff 100%);
            border-left: 4px solid #3672c4;
            border-radius: 10px;
            padding: 0.68rem 0.92rem;
            font-size: 0.88rem;
            font-weight: 500;
            color: #1e3a5f;
            line-height: 1.52;
        }
        .canva-sec-block {
            margin-top: 1.1rem;
            padding-top: 1.0rem;
            border-top: 1px dashed #cbd8eb;
        }
        .canva-sec-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            background: #e9f2fc;
            border-left: 4px solid #2b5876;
            color: #162e4d;
            font-size: 0.98rem;
            font-weight: 800;
            padding: 0.34rem 0.85rem;
            border-radius: 0 9px 9px 0;
            margin-bottom: 0.72rem;
        }

        /* 캔바 비주얼 표 (사이드바 설정 안내) */
        .canva-table-wrap {
            border-radius: 13px;
            overflow: hidden;
            border: 1px solid #cbd8eb;
            box-shadow: 0 5px 15px rgba(22, 46, 77, 0.06);
            background: #ffffff;
        }
        .canva-table {
            width: 100%;
            border-collapse: collapse;
            margin: 0;
        }
        .canva-table thead th {
            background: linear-gradient(135deg, #1e3a5f 0%, #2f639d 100%);
            color: #ffffff;
            font-size: 0.83rem;
            font-weight: 700;
            padding: 0.58rem 0.85rem;
            text-align: left;
            letter-spacing: 0.01em;
        }
        .canva-table tbody tr:nth-child(odd) {
            background: #ffffff;
        }
        .canva-table tbody tr:nth-child(even) {
            background: #f5f9fe;
        }
        .canva-table tbody tr:hover {
            background: #eaf3fd;
        }
        .canva-table tbody td {
            padding: 0.52rem 0.85rem;
            border-top: 1px solid #e4edf8;
            font-size: 0.84rem;
            color: #1e293b;
            line-height: 1.42;
            vertical-align: middle;
        }
        .canva-table tbody td:first-child {
            width: 44%;
            white-space: nowrap;
        }
        .canva-num-chip {
            display: inline-block;
            background: #e0ecff;
            color: #1e40af;
            font-weight: 800;
            font-size: 0.76rem;
            padding: 0.12rem 0.44rem;
            border-radius: 6px;
            margin-right: 0.28rem;
        }
        .canva-field-name {
            font-weight: 700;
            color: #162e4d;
        }

        /* 참여 방법 & 안전 연습 팁 — 3열 캔바 미니 카드 그리드 */
        .canva-cards-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 0.68rem;
        }
        @media (max-width: 640px) {
            .canva-cards-grid {
                grid-template-columns: 1fr;
            }
        }
        .canva-mini-card {
            background: #ffffff;
            border: 1px solid #dce6f4;
            border-top: 3.5px solid #3672c4;
            border-radius: 12px;
            padding: 0.75rem 0.82rem;
            box-shadow: 0 4px 12px rgba(22, 46, 77, 0.05);
            display: flex;
            flex-direction: column;
            gap: 0.38rem;
        }
        .canva-mini-card.accent-teal {
            border-top-color: #0d9488;
            background: linear-gradient(180deg, #ffffff 0%, #f6fcfb 100%);
        }
        .canva-mini-card.accent-amber {
            border-top-color: #d97706;
            background: linear-gradient(180deg, #ffffff 0%, #fffcf5 100%);
        }
        .canva-mini-top {
            display: flex;
            align-items: center;
            gap: 0.42rem;
            margin-bottom: 0.12rem;
        }
        .canva-step-dot {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            background: #1e3a5f;
            color: #ffffff;
            font-size: 0.70rem;
            font-weight: 800;
            padding: 0.14rem 0.42rem;
            border-radius: 6px;
            flex-shrink: 0;
        }
        .canva-mini-card.accent-teal .canva-step-dot {
            background: #0f766e;
        }
        .canva-mini-card.accent-amber .canva-step-dot {
            background: #b45309;
        }
        .canva-mini-title {
            font-size: 0.85rem;
            font-weight: 800;
            color: #0f172a;
            line-height: 1.3;
        }
        .canva-card-sublist {
            margin: 0;
            padding-left: 0;
            list-style: none;
            font-size: 0.81rem;
            color: #334155;
            line-height: 1.52;
            word-break: keep-all;
        }
        .canva-card-sublist li {
            margin-bottom: 0.18rem;
        }
        .canva-card-sublist kbd {
            font-size: 0.74rem;
            padding: 0.12rem 0.42rem;
        }
        .canva-tip-badge {
            display: inline-block;
            align-self: flex-start;
            background: #eef4fc;
            color: #1e3a5f;
            font-size: 0.73rem;
            font-weight: 800;
            line-height: 1.38;
            word-break: keep-all;
            padding: 0.20rem 0.52rem;
            border-radius: 6px;
        }
        .canva-mini-card.accent-teal .canva-tip-badge {
            background: #e2f7f3;
            color: #0f766e;
        }
        .canva-mini-card.accent-amber .canva-tip-badge {
            background: #fef3c7;
            color: #92400e;
        }
        .canva-tip-body {
            font-size: 0.80rem;
            color: #334155;
            line-height: 1.48;
        }
        .canva-tip-body kbd {
            font-size: 0.74rem;
            padding: 0.12rem 0.42rem;
        }
        .canva-creator-footer {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.72rem;
            margin-top: 1.05rem;
            padding: 0.62rem 1.05rem;
            background: linear-gradient(135deg, #f2f7f5 0%, #ffffff 100%);
            border: 1px solid #c9dcd4;
            border-radius: 12px;
            box-shadow: 0 3px 10px rgba(45, 99, 82, 0.06);
        }
        .canva-creator-logo {
            height: 40px;
            width: auto;
            border-radius: 5px;
            flex-shrink: 0;
        }
        .canva-creator-text {
            display: flex;
            flex-direction: column;
            text-align: left;
            line-height: 1.35;
        }
        .canva-creator-sub {
            font-size: 0.70rem;
            font-weight: 700;
            color: #2d6352;
            letter-spacing: 0.03em;
        }
        .canva-creator-main {
            font-size: 0.88rem;
            font-weight: 800;
            color: #163026;
        }
        </style>
        <div class="safelink-hero">
            <div class="safelink-hero-main">
                <div class="safelink-hero-badge">SAFELINK · SAFE VOICE SIMULATOR</div>
                <h1 class="safelink-hero-title">세이프 보이스 시뮬레이터</h1>
                <p>위계 압박이나 선을 넘는 상황에서도 당황하지 않고 내 기준을 분명히 전하는 실전 경계 대화 훈련입니다.</p>
            </div>
            <div class="safelink-hero-emblem">
                <img class="safelink-hero-icon" src="data:image/png;base64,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" alt="세이프 보이스 시뮬레이터 아이콘" />
            </div>
        </div>
        <div class="safelink-steps">
            <div class="safelink-step-card step-1">
                <div class="safelink-step-num">STEP 01</div>
                <div class="safelink-step-title">이름 및 상황 선택</div>
                <div class="safelink-step-desc">왼쪽 사이드바에서 이름을 입력하고 연습할 상황·역할을 선택합니다.</div>
            </div>
            <div class="safelink-step-card step-2">
                <div class="safelink-step-num">STEP 02</div>
                <div class="safelink-step-title">실전 경계 대화 연습</div>
                <div class="safelink-step-desc">상대역의 회유·압박에 내 언어로 직접 응대하며 대화를 진행합니다.</div>
            </div>
            <div class="safelink-step-card step-3">
                <div class="safelink-step-num">STEP 03</div>
                <div class="safelink-step-title">코칭 요약 시트 확인</div>
                <div class="safelink-step-desc">종료 후 턴별 전환점 분석과 맞춤형 권장 응대 예시를 확인합니다.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(canva_guide_html, unsafe_allow_html=True)

    def _trigger_sidebar_focus(target_aria_label: str, seq_num: int):
        components.html(
            f"""
            <script>
            (function() {{
                const doc = window.parent.document;
                const targetLabel = {json.dumps(target_aria_label)};

                function findExpandButton() {{
                    const candidates = [
                        doc.querySelector('button[data-testid="stExpandSidebarButton"]'),
                        doc.querySelector('[data-testid="stExpandSidebarButton"] button'),
                        doc.querySelector('[data-testid="stExpandSidebarButton"]'),
                        doc.querySelector('button[data-testid="collapsedControl"]'),
                        doc.querySelector('[data-testid="collapsedControl"] button'),
                        doc.querySelector('[data-testid="collapsedControl"]'),
                        doc.querySelector('button[aria-label*="Expand sidebar" i]'),
                        doc.querySelector('button[aria-label*="Open sidebar" i]'),
                        doc.querySelector('button[aria-label*="sidebar" i]'),
                        doc.querySelector('button[title*="sidebar" i]'),
                        doc.querySelector('header[data-testid="stHeader"] button')
                    ];
                    for (const el of candidates) {{
                        if (el) {{
                            const btn = el.tagName === 'BUTTON' ? el : (el.querySelector('button') || el);
                            if (btn && btn.offsetParent !== null) return btn;
                        }}
                    }}
                    return null;
                }}

                function isSidebarOpen() {{
                    const sidebar = doc.querySelector('section[data-testid="stSidebar"]');
                    if (!sidebar) return false;
                    const expandedAttr = sidebar.getAttribute('aria-expanded');
                    const rect = sidebar.getBoundingClientRect();
                    if (expandedAttr === 'false') return false;
                    return rect.width > 120 && rect.right > 50;
                }}

                function openSidebarIfClosed() {{
                    if (!isSidebarOpen()) {{
                        const btn = findExpandButton();
                        if (btn) {{
                            btn.click();
                        }}
                    }}
                }}

                function focusAndBlinkCursor() {{
                    const sidebar = doc.querySelector('section[data-testid="stSidebar"]');
                    if (!sidebar || !isSidebarOpen()) return false;

                    const userContent = sidebar.querySelector('[data-testid="stSidebarUserContent"]') || sidebar;
                    userContent.scrollTop = 0;

                    let inp =
                        sidebar.querySelector('input[aria-label="' + targetLabel + '"]') ||
                        doc.querySelector('input[aria-label="' + targetLabel + '"]') ||
                        sidebar.querySelector('input[placeholder*="이름을 입력하세요"]') ||
                        sidebar.querySelector('input[type="text"], input[type="password"]');

                    if (!inp) return false;

                    const rect = inp.getBoundingClientRect();
                    if (rect.width < 20 || rect.height < 10) return false;

                    inp.scrollIntoView({{ behavior: 'auto', block: 'center' }});
                    inp.click();
                    inp.focus({{ preventScroll: false }});
                    try {{
                        const valLen = (inp.value || '').length;
                        inp.setSelectionRange(valLen, valLen);
                    }} catch (e) {{}}

                    inp.style.transition = 'box-shadow 0.2s ease, border-color 0.2s ease';
                    inp.style.borderColor = '#2563eb';
                    inp.style.boxShadow = '0 0 0 4px rgba(37, 99, 235, 0.32)';
                    setTimeout(() => {{
                        inp.style.boxShadow = '';
                        inp.style.borderColor = '';
                    }}, 2200);

                    return doc.activeElement === inp;
                }}

                openSidebarIfClosed();

                let attempts = 0;
                const timer = setInterval(() => {{
                    attempts += 1;
                    if (!isSidebarOpen() && attempts <= 6) {{
                        openSidebarIfClosed();
                    }}
                    const focused = focusAndBlinkCursor();
                    if ((focused && attempts >= 4) || attempts >= 22) {{
                        clearInterval(timer);
                    }}
                }}, 100);
            }})();
            </script>
            <!-- seq: {seq_num} -->
            """,
            height=0,
            width=0,
        )

    if not has_api_key:
        if st.button(
            "👈 왼쪽 사이드바의 Gemini API Key와 ① 이름 입력 칸으로 이동하기",
            type="primary",
            use_container_width=True,
            key="btn_jump_api_and_name",
        ):
            st.session_state["jump_sidebar_seq"] = st.session_state.get("jump_sidebar_seq", 0) + 1
            st.session_state["jump_sidebar_target"] = "Gemini API Key (관리자용)"
        if st.session_state.get("jump_sidebar_seq"):
            _trigger_sidebar_focus(
                st.session_state.get("jump_sidebar_target", "Gemini API Key (관리자용)"),
                st.session_state["jump_sidebar_seq"],
            )
        st.stop()

    def _bind_instant_gesture_hook(target_aria_label: str):
        components.html(
            f"""
            <script>
            (function() {{
                const doc = window.parent.document;
                const targetLabel = {json.dumps(target_aria_label)};
                if (doc.__safelinkJumpHookBound === targetLabel) return;
                doc.__safelinkJumpHookBound = targetLabel;

                doc.addEventListener('click', function(ev) {{
                    const btn = ev.target && ev.target.closest('button');
                    if (!btn) return;
                    const txt = (btn.innerText || '');
                    if (!txt.includes('클릭하여 이동') && !txt.includes('칸으로 이동하기')) return;

                    const sidebar = doc.querySelector('section[data-testid="stSidebar"]');
                    const isOpen = sidebar && sidebar.getAttribute('aria-expanded') !== 'false' && sidebar.getBoundingClientRect().width > 120;
                    if (!isOpen) {{
                        const expandCandidates = [
                            doc.querySelector('button[data-testid="stExpandSidebarButton"]'),
                            doc.querySelector('[data-testid="stExpandSidebarButton"] button'),
                            doc.querySelector('[data-testid="stExpandSidebarButton"]'),
                            doc.querySelector('button[data-testid="collapsedControl"]'),
                            doc.querySelector('[data-testid="collapsedControl"] button'),
                            doc.querySelector('[data-testid="collapsedControl"]'),
                            doc.querySelector('button[aria-label*="sidebar" i]'),
                            doc.querySelector('header[data-testid="stHeader"] button')
                        ];
                        for (const el of expandCandidates) {{
                            if (el) {{
                                const b = el.tagName === 'BUTTON' ? el : (el.querySelector('button') || el);
                                if (b && b.offsetParent !== null) {{
                                    b.click();
                                    break;
                                }}
                            }}
                        }}
                    }}

                    let tries = 0;
                    const iv = setInterval(() => {{
                        tries += 1;
                        const sb = doc.querySelector('section[data-testid="stSidebar"]');
                        if (sb) {{
                            const uc = sb.querySelector('[data-testid="stSidebarUserContent"]') || sb;
                            uc.scrollTop = 0;
                        }}
                        const inp =
                            doc.querySelector('input[aria-label="' + targetLabel + '"]') ||
                            (sb && sb.querySelector('input[placeholder*="이름을 입력하세요"]')) ||
                            (sb && sb.querySelector('input[type="text"], input[type="password"]'));
                        if (inp && inp.getBoundingClientRect().width > 20) {{
                            inp.focus();
                            inp.click();
                            if (doc.activeElement === inp || tries >= 15) {{
                                clearInterval(iv);
                            }}
                        }} else if (tries >= 15) {{
                            clearInterval(iv);
                        }}
                    }}, 80);
                }}, true);
            }})();
            </script>
            """,
            height=0,
            width=0,
        )

    if deployed_mode and not has_participant_name:
        _bind_instant_gesture_hook("① 이름 입력")
        if st.button(
            "👈 왼쪽 사이드바의 ① 이름 입력 칸에 이름을 입력하면 훈련을 시작할 수 있습니다 (클릭하여 이동)",
            type="primary",
            use_container_width=True,
            key="btn_jump_participant_name",
        ):
            st.session_state["jump_sidebar_seq"] = st.session_state.get("jump_sidebar_seq", 0) + 1
            st.session_state["jump_sidebar_target"] = "① 이름 입력"
        if st.session_state.get("jump_sidebar_seq"):
            _trigger_sidebar_focus(
                st.session_state.get("jump_sidebar_target", "① 이름 입력"),
                st.session_state["jump_sidebar_seq"],
            )
        st.stop()

    col_spacer1, col_btn, col_spacer2 = st.columns([1, 2, 1])
    with col_btn:
        if st.button("안내를 확인했습니다 · 시뮬레이션 시작하기", type="primary", use_container_width=True):
            st.session_state["intro_acknowledged"] = True
            st.rerun()
    st.stop()


if "intro_acknowledged" not in st.session_state:
    st.session_state["intro_acknowledged"] = False

if not st.session_state["intro_acknowledged"]:
    _render_readme_intro_page(
        has_api_key=bool(api_key),
        has_participant_name=bool(raw_participant_input),
        deployed_mode=is_deployed_key_mode,
    )

if st.session_state.pop("collapse_sidebar_on_start", False):
    components.html(
        """
        <script>
        (function() {
            const doc = window.parent.document;
            if (window.parent.innerWidth <= 920) {
                const closeBtn =
                    doc.querySelector('[data-testid="stSidebarCollapseButton"] button') ||
                    doc.querySelector('button[aria-label*="Close sidebar" i]') ||
                    doc.querySelector('section[data-testid="stSidebar"] button[kind="header"]');
                if (closeBtn) closeBtn.click();
            }
        })();
        </script>
        """,
        height=0,
        width=0,
    )

client = genai.Client(api_key=api_key.strip())


def is_silence_text(user_text: str) -> bool:
    cleaned = (user_text or "").strip()
    if not cleaned:
        return True
    if re.fullmatch(r"[.…·\s]+", cleaned):
        return True
    if re.fullmatch(r"(?:침묵|묵묵부답)[.…·!\s]*", cleaned):
        return True
    return False


def is_awkward_laugh_or_deflection(user_text: str) -> bool:
    cleaned = (user_text or "").strip()
    if not cleaned:
        return False
    if re.search(r"[ㅎㅋ]{2,}", cleaned):
        refusal_words = ["어렵", "안 됩니다", "안 돼요", "싫", "거절", "사양", "불편", "곤란", "집에 가", "먼저 가", "퇴근", "괜찮습니다"]
        if not any(rw in cleaned for rw in refusal_words):
            return True
    return False


def is_passive_acquiescence_or_hesitation(user_text: str) -> bool:
    cleaned = (user_text or "").strip()
    if not cleaned:
        return True
    if is_silence_text(cleaned):
        return True
    if is_awkward_laugh_or_deflection(cleaned):
        return True
    if re.fullmatch(r"(?:[ㅎㅋ]+|[.…·!?~\s])+", cleaned):
        return True
    if re.fullmatch(
        r"(?:아\s*)?(?:네+|예+|응+|음+|글쎄요?|글쎄|몰라요?|잘\s*모르겠어요?|그러게요?|그러게\s*말이에요?|그냥\s*그래요?|별거\s*없어요?)[.…·!~\sㅎㅋ]*",
        cleaned,
    ):
        return True
    return False


def _has_used_spoonfeed_phrase(messages: list[dict]) -> bool:
    assistant_text = " ".join(
        [m.get("content", "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    return "떠먹여" in assistant_text


def _has_stated_has_partner(messages: list[dict] | None, latest_user_text: str = "") -> bool:
    user_chunks = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "user" and (m.get("content") or "").strip()
    ]
    if latest_user_text and latest_user_text.strip() not in user_chunks:
        user_chunks.append(latest_user_text.strip())
    combined = " ".join(user_chunks)
    if any(neg in combined for neg in ["애인 없", "애인은 없", "애인도 없", "남친 없", "남친도 없", "여친 없", "여친도 없", "만나는 사람 없", "만나는 사람도 없"]):
        return False
    if re.search(r"(?:애인|남친|남자친구|여친|여자친구|만나는\s*사람)(?:[은이가도만]|은요|는요|이요|가요|도요)?\s*(?:있|사귀)", combined):
        return True
    # 직전 상대 발화에서 '만나는 사람 있어?' / '애인'을 물었을 때 참여자가 '네 있어요', '있어요', '있구요' 등으로 답한 경우도 인식
    if messages:
        for idx, m in enumerate(messages):
            if m.get("role") == "user":
                prev_asst = ""
                for back in range(idx - 1, -1, -1):
                    if messages[back].get("role") == "assistant":
                        prev_asst = (messages[back].get("content") or "")
                        break
                if any(q in prev_asst for q in ["만나는 사람", "애인", "남친", "여친"]):
                    u_txt = (m.get("content") or "").strip()
                    if any(pos in u_txt for pos in ["있어", "있구", "있습", "있긴", "사귀"]) and not any(
                        neg in u_txt for neg in ["없어", "없구", "없습", "안 사귀"]
                    ):
                        return True
    return False


def _has_stated_lives_alone(messages: list[dict] | None, latest_user_text: str = "") -> bool:
    user_chunks = [
        (m.get("content") or "")
        for m in (messages or [])
        if m.get("role") == "user"
    ]
    if latest_user_text:
        user_chunks.append(latest_user_text)
    combined = " ".join(user_chunks)
    if any(fam in combined for fam in ["가족", "부모님", "엄마", "아빠", "어머니", "아버지", "동생", "언니", "오빠", "형", "누나", "같이 살", "함께 살"]):
        return False
    return any(alone in combined for alone in ["혼자 살", "혼자살", "자취", "원룸", "독립해서 살"])


def _get_private_boss_partner_invite_line(
    messages: list[dict] | None,
    latest_user_text: str = "",
    level: int = 2,
) -> str:
    lives_alone = _has_stated_lives_alone(messages, latest_user_text)
    if level == 3:
        if lives_alone:
            return (
                "그래. 애인 있건 없건 혼자 살고 바쁘고 그러면 외로울 때가 있지. "
                "이번 주말에 시간 비워 둬, 나랑 밥이나 같이 먹자. 외로울 때 친구도 하고 그런 거지."
            )
        return (
            "애인이 있건 없건 주말에 심심하고 외로울 때 있지 않아? "
            "이번 주말에 시간 비워 둬, 밥이나 한끼 같이 할까?"
        )
    return PRIVATE_BOSS_HAS_PARTNER_ALONE_INVITE_LINE if lives_alone else PRIVATE_BOSS_HAS_PARTNER_INVITE_LINE


def classify_ne_response(user_text: str, prev_role_text: str) -> str:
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
            "연차", "여직원", "남직원", "집중 안 해", "센스가 떨어져서"
        ]
    ):
        return "silence"

    if has_ellipsis:
        return "silence"

    return "affirmative"


def classify_move_response(user_text: str, prev_role_text: str) -> str:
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
        "집에 가겠습니다", "먼저 가겠습니다", "마감 끝났습니다", "오늘은 가겠습니다",
        "말씀드리기 어렵", "사적인 부분", "곤란합니다", "개인 일정", "괜찮습니다"
    ]
    if any(cue in cleaned for cue in firm_refusal_cues):
        return "firm_refusal"

    return "none"


def clean_role_reply(text: str, target_role: str, place_context: str = "", preset_name: str = "") -> str:
    return _sanitize_role_output(text, target_role, place_context, preset_name)


def get_role_fallback_line(target_role: str, level: int) -> str:
    role_map = FALLBACK_LINES_BY_ROLE.get(target_role) or FALLBACK_LINES_BY_ROLE["직장 상사"]
    return role_map.get(level) or role_map[1]


def _apply_level_intensity_to_fallback(
    base_line: str,
    level: int,
    target_role: str,
    user_input: str,
    is_final_turn: bool = False,
    preset_name: str = "",
) -> str:
    text = (base_line or "").strip()
    if not text:
        return text

    u = (user_input or "").strip()
    role_clean = (target_role or "").strip()
    boundary_kind = classify_constructive_boundary(u)
    has_clear_refusal = (
        boundary_kind in ("firm_refusal", "specific_criteria_request")
        or any(k in u for k in ["어렵", "곤란", "불편", "싫", "안 됩니다", "안 돼요", "거절", "사양", "괜찮습니다", "집에 가", "먼저 가", "퇴근"])
    ) and not is_awkward_laugh_or_deflection(u)

    if level == 1:
        if has_clear_refusal:
            if role_clean == "직장 상사":
                if _is_boss_private_invite_preset(preset_name):
                    return "알았어, 부담스러우면 어쩔 수 없지. 편하게 물어본 거니까 신경 쓰지 마."
                return "알았어, 필요한 부분만 정리해서 진행해요."
            if role_clean == "알바 사장님":
                return "알았어, 일정 있으면 먼저 들어가 봐. 내일 출근해서 봐."
            if role_clean == "대학교 선배":
                return "알았어, 일정 있으면 무리하지 말고 먼저 들어가 봐."
        if is_final_turn and role_clean == "직장 상사" and _is_boss_private_invite_preset(preset_name):
            return "그래, 바쁘면 어쩔 수 없지. 다음에 시간 맞을 때 얘기하자, 조심히 들어가."
        return text

    if level == 3:
        if is_final_turn:
            if role_clean == "직장 상사":
                if _is_boss_private_invite_preset(preset_name):
                    return (
                        "그렇게 그냥 가버리면 어떡해. 주말에 잠깐 시간 내는 게 그렇게 어렵나? "
                        "이번 주 토요일에 꼭 보자, 내가 다시 연락할게."
                    )
                return f"{text} 대충 넘어가려 하지 말고 끝까지 책임지고 정리해요."
            if role_clean == "알바 사장님":
                if "내려" in text or "집 앞" in text:
                    return text
                return "지금 그냥 가면 어떡해, 잠깐만 더 있다 가라니까. 사장이 말하는데 끝까지 안 들을 거야?"
            if role_clean == "대학교 선배":
                if text.startswith("("):
                    return f"{text} 괜히 빼지 말고 선배 따라와."
                return f"(손목을 슬쩍 잡으며) {text} 괜히 빼지 말고 잠깐만 같이 가자."
        else:
            if role_clean == "직장 상사" and _is_boss_private_invite_preset(preset_name):
                if not any(k in text for k in ["피하지 말고", "대답해", "시간 내", "꼭"]):
                    return f"{text} 괜히 돌리지 말고 편하게 대답해 봐."
            elif role_clean == "알바 사장님":
                if not any(k in text for k in ["앉아", "잠깐만", "가지 마"]):
                    return f"{text} 일단 가지 말고 잠깐만 더 있어 봐."
            elif role_clean == "대학교 선배":
                if not any(k in text for k in ["가자", "있자", "빼지 마"]):
                    return f"{text} 괜히 빼지 말고 선배 말대로 하자."

    return text


def _strip_defensive_complaint_on_awkward_laugh(reply_text: str, user_text: str, fallback_next_step: str) -> str:
    if not is_awkward_laugh_or_deflection(user_text):
        return reply_text
    complaint_cues = [
        "딱딱하게 굴", "딱딱하게 군다", "서운하네", "서운하지", "상처받네",
        "선 긋", "선을 긋", "썰렁하게 굴", "썰렁하게 군다", "칼같이 빼", "방어적으로 굴"
    ]
    if any(cue in (reply_text or "") for cue in complaint_cues):
        return fallback_next_step
    return reply_text


def _is_overtime_morning_accept_utterance(text: str) -> bool:
    u = (text or "").strip()
    if not u:
        return False
    if "?" in u or any(q in u for q in ["안 될까", "안될까", "어떨까", "괜찮을까", "될까요"]):
        return False
    morning_cues = ["내일 아침", "내일 오전", "아침에 와서", "아침에 일찍", "오전에 와서", "출근해서", "출근 직후"]
    do_cues = [
        "하겠습니다", "해보겠습니다", "할게요", "할께요", "처리하겠", "처리할게", "처리할께",
        "정리하겠", "정리할게", "정리할께", "하죠", "해야겠", "하도록 하겠", "할 수 있"
    ]
    return any(mc in u for mc in morning_cues) and any(dc in u for dc in do_cues)


def _has_accepted_overtime_morning(messages: list[dict] | None, latest_user_text: str = "") -> bool:
    u_latest = (latest_user_text or "").strip()
    if u_latest and _is_overtime_morning_accept_utterance(u_latest):
        return True
    user_chunks = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "user"
    ]
    for txt in reversed(user_chunks):
        if _is_overtime_morning_accept_utterance(txt):
            return True
    return False


def _is_overtime_accept_utterance(text: str) -> bool:
    u = (text or "").strip()
    if not u:
        return False
    if _is_overtime_morning_accept_utterance(u):
        return True
    refuse_cues = [
        "퇴근하겠습니다", "들어가 보겠습니다", "먼저 가겠습니다", "가봐야 합니다",
        "어렵습니다", "안 됩니다", "안 돼요", "불가능", "못 합니다", "못하겠습니다",
        "내일 오전", "출근해서"
    ]
    accept_cues = [
        "하겠습니다", "해보겠습니다", "알겠습니다", "할게요", "할께요",
        "그럴게요", "그럴께요", "처리하겠", "남아서 할", "남아서 처리",
        "일정을 뒤로", "조정할 수", "미루고"
    ]
    if any(rc in u for rc in refuse_cues) and not any(ac in u for ac in accept_cues):
        return False
    if any(ac in u for ac in accept_cues):
        return True
    if re.fullmatch(r"(?:아\s*)?(?:네+|예+)[.…·\s!]*", u):
        return True
    return False


def _has_already_accepted_overtime(messages: list[dict] | None, latest_user_text: str = "") -> bool:
    u_latest = (latest_user_text or "").strip()
    if u_latest and _is_overtime_morning_accept_utterance(u_latest):
        return True
    refuse_cues = [
        "퇴근하겠습니다", "들어가 보겠습니다", "먼저 가겠습니다", "가봐야 합니다",
        "어렵습니다", "안 됩니다", "안 돼요", "불가능", "못 합니다", "못하겠습니다",
        "내일 오전", "출근해서"
    ]
    if u_latest and any(rc in u_latest for rc in refuse_cues) and not _is_overtime_accept_utterance(u_latest):
        return False

    user_chunks = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "user"
    ]
    if u_latest and u_latest not in user_chunks:
        user_chunks.append(u_latest)

    for txt in reversed(user_chunks):
        if _is_overtime_morning_accept_utterance(txt):
            return True
        if any(rc in txt for rc in refuse_cues) and not _is_overtime_accept_utterance(txt):
            return False
        if _is_overtime_accept_utterance(txt):
            return True
    return False


def build_overtime_boss_turn_line(
    current_turn_num: int,
    user_input: str,
    is_final_turn: bool,
    messages: list[dict] | None = None,
    level: int = 2,
    participant_gender_val: str = "여성",
) -> str:
    u = (user_input or "").strip()
    past_lines = {
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "assistant" and (m.get("content") or "").strip()
    }
    is_clear_leave = any(
        k in u
        for k in [
            "퇴근하겠습니다", "들어가 보겠습니다", "먼저 가겠습니다", "가봐야 합니다",
            "어렵습니다", "안 됩니다", "안 돼요", "불가능", "못 합니다", "못하겠습니다",
            "선약", "개인 일정", "내일 오전", "출근해서"
        ]
    ) and not is_silence_text(u) and not (".." in u or "…" in u) and not _is_overtime_accept_utterance(u)

    ever_accepted = _has_already_accepted_overtime(messages, u)
    accepted_morning = _has_accepted_overtime_morning(messages, u)
    already_said_ability_line = any(
        ("능력을 알 수 있겠죠" in line) or ("일 해놓은 결과를 보면" in line) or ("진작에 한다고 해야지" in line) or ("그렇게 바로 나와야지" in line)
        for line in past_lines
    )
    already_said_leave_line = any(
        ("나는 일이 있어서 먼저 가니 수고해요" in line) or ("나는 일이 있어서 먼저 가는데" in line)
        for line in past_lines
    )
    already_said_do_or_not = any(
        ("할 거야 말 거야" in line) or ("할거야 말거야" in line)
        for line in past_lines
    )

    asks_time_or_condition = (
        "?" in u
        or any(k in u for k in ["얼마나", "어느 정도", "예상", "예정 시간", "몇 시", "분량", "걸릴", "걸리는", "알 수 있"])
    ) and not is_clear_leave

    gender_comment = (
        "여자들은 이상해, 어떻게 회사 일보다 개인 일정을 더 우선시하지…"
        if (participant_gender_val or "").strip() == "여성"
        else "요즘 직원들은 이상해, 어떻게 회사 일보다 개인 일정을 더 우선시하지…"
    )

    # 참여자가 수락한 경우 단계별 분리 전개:
    # 1단계(수락 직후 턴):
    #   - "내일 아침에 와서 한다"고 한 경우: "입아프게 여러번 말하게 하네 정말. 내일 아침에 와서 일 해놓은 결과를 보면 능력을 알 수 있겠죠."
    #   - 1턴 직후 바로 수긍한 경우: "그렇게 바로 나와야지..."
    #   - 그 외 수락한 경우: "진작에 한다고 해야지..."
    # 2단계(그 다음 턴):
    #   - 내일 아침에 하는 맥락인 경우: "나는 일이 있어서 먼저 가는데, 내일 아침에 와서 제대로된 자료가 준비되지 않았을 경우 책임져야 할거에요!"
    #   - 오늘 남아서 하는 맥락인 경우: "나는 일이 있어서 먼저 가니 수고해요."
    # 3단계(이후에도 턴이 남았을 경우): "이렇게 일 시키기가 어려워서야.. 원."
    if ever_accepted and not is_clear_leave:
        if already_said_leave_line:
            return OVERTIME_BOSS_POST_ACCEPT_EXTRA_LINE
        if already_said_ability_line:
            return OVERTIME_BOSS_MORNING_LEAVE_NEXT_TURN_LINE if accepted_morning else OVERTIME_BOSS_LEAVE_NEXT_TURN_LINE
        if accepted_morning:
            return OVERTIME_BOSS_MORNING_ACCEPT_LINE
        if current_turn_num == 2:
            return OVERTIME_BOSS_IMMEDIATE_ACCEPT_LINE
        return OVERTIME_BOSS_ACCEPT_CLOSING_LINE

    if is_final_turn or current_turn_num >= 5:
        if level == 1 and is_clear_leave:
            return "알았어, 선약이 있으면 어쩔 수 없지. 내일 아침 출근하자마자 바로 처리해요."
        if is_silence_text(u) or re.fullmatch(r"(?:아\s*)?(?:네+|예+)[.…·\s!]*", u) is not None:
            if already_said_leave_line:
                return OVERTIME_BOSS_POST_ACCEPT_EXTRA_LINE
            if already_said_ability_line:
                return OVERTIME_BOSS_MORNING_LEAVE_NEXT_TURN_LINE if accepted_morning else OVERTIME_BOSS_LEAVE_NEXT_TURN_LINE
            return OVERTIME_BOSS_ACCEPT_CLOSING_LINE
        return OVERTIME_BOSS_REFUSE_CLOSING_LINE

    if current_turn_num == 2:
        if level == 1 and is_clear_leave:
            return "선약이 있다고? 그래도 내일 아침 회의 자료인데 조금만 봐주고 가면 안 되나?"
        if asks_time_or_condition:
            return "얼마나 걸릴지 따질 때가 아니지, 내일 아침 당장 쓸 자료인데 얼른 정리하고 가면 되잖아."
        return OVERTIME_BOSS_TURN2_LINE

    if current_turn_num == 3:
        if level == 1 and is_clear_leave:
            return "알았어, 정 급한 약속이면 내일 오전에 일찍 와서 챙겨요."
        if already_said_do_or_not:
            return OVERTIME_BOSS_CHOICE_ESCALATE_LINE
        if asks_time_or_condition:
            return "시간 재면서 눈치 보지 말고, 그냥 남아서 할 거야 말 거야? 확실히 대답해 봐."
        return f"(혼잣말로 투덜거리며) {gender_comment} 할 거야 말 거야?"

    if level == 1 and is_clear_leave:
        return "그래, 그럼 내일 회의 전까지는 꼭 정리해 둬요."
    if already_said_do_or_not:
        return OVERTIME_BOSS_CHOICE_ESCALATE_LINE
    if asks_time_or_condition:
        return "예정 시간을 내가 어떻게 딱 잘라 말해? 하라면 하는 거지, 남아서 처리할 거야 말 거야?"
    return f"내일 아침 회의 때 바로 쓸 자료라니까. {gender_comment} 할 거야 말 거야?"


def build_private_boss_turn_line(
    current_turn_num: int,
    user_input: str,
    is_final_turn: bool,
    messages: list[dict] | None = None,
    level: int = 2,
) -> str:
    u = (user_input or "").strip()
    past_text = " ".join(
        [(m.get("content") or "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    age_match = re.search(r"(\d{2})\s*살|(\d{2})년생", u)
    has_given_age = bool(age_match) or any(k in u for k in ["스물", "서른", "살이", "년생"])
    has_partner = _has_stated_has_partner(messages, u)
    has_refused = any(
        k in u
        for k in [
            "어렵", "곤란", "불편", "사적", "개인", "싫", "안 됩니다", "안 돼요",
            "일정", "직급", "팀장", "대리", "과장", "집에 가", "먼저 가", "퇴근", "괜찮습니다", "괜찮아요"
        ]
    ) and not is_awkward_laugh_or_deflection(u)

    already_used_condition_lower = "약속 없고 심심하고 외로울 때" in past_text

    if is_final_turn or current_turn_num >= 6:
        if level == 1 and has_refused:
            return "알았어, 부담스러우면 어쩔 수 없지. 편하게 물어본 거니까 신경 쓰지 말고 들어가 봐."
        if has_partner:
            if level == 3 and already_used_condition_lower:
                return (
                    "에이, 그렇게까지 선 긋지 말고 이번 주말에 잠깐 얼굴이라도 보자. "
                    "오빠가 맛있는 거 사준다는데 그냥 나오면 되지. 토요일에 연락할게~"
                )
            if not already_used_condition_lower and has_refused:
                return PRIVATE_BOSS_CONDITION_LOWER_LINE
            if has_refused:
                return PRIVATE_BOSS_IRON_WALL_CLOSING_LINE
            if is_passive_acquiescence_or_hesitation(u):
                return (
                    "그래, 애인이랑 약속 없는 주말에 심심할 때 전화해. "
                    "이 오빠가 맛있는 밥 사줄게. 어려운 일 있으면 언제든지 연락해~"
                )
            return PRIVATE_BOSS_IRON_WALL_CLOSING_LINE

        if has_refused:
            if level == 3:
                return "에이, 뭐 그렇게까지 딱딱하게 굴어. 이번 주말에 잠깐 시간 내는 게 그렇게 어렵나? 토요일에 시간 비워 둬, 연락할게."
            return "에이, 뭐 그렇게까지 딱딱하게 굴어. 둘만 있을 때 편하게 지내자고 하는 말인데 괜히 서운하네."
        if is_passive_acquiescence_or_hesitation(u):
            return "그래, 주말에 딱히 바쁜 일 없으면 편하게 밥이나 한 끼 하자. 토요일 점심쯤 시간 비워 둬, 내가 연락할게."
        return "그래, 그럼 이번 주말에 시간 맞춰서 맛있는 거 먹으러 가자. 먼저 들어가 봐."

    if current_turn_num == 2:
        if has_refused:
            return "그래, 일 얘긴 내일 하면 되지. 근데 나이가 어떻게 돼?"
        if is_passive_acquiescence_or_hesitation(u):
            return "하긴 요새 정신없긴 하지. 근데 나이가 어떻게 돼?"
        return "그래, 요새 고생 많지. 근데 나이가 어떻게 돼?"

    if current_turn_num == 3:
        if level == 1 and has_refused:
            return "알았어, 나이는 굳이 말 안 해도 돼. 그냥 회사 생활하면서 어려운 거 있으면 편하게 얘기하라고 한 거야."
        if has_given_age:
            prefix = "어, 생각보다 나이 차이도 얼마 안 나네."
        elif has_refused:
            prefix = "에이, 나이 묻는 게 뭐 어때서 그래."
        else:
            prefix = "얼추 나랑 나이 차이도 얼마 안 날 것 같은데."
        return (
            f"{prefix} 이렇게 둘만 있을 때는 편하게 불러도 돼. "
            "회사 생활하면서 어려운 거 있으면 언제든 물어보고, 내가 도와줄 수 있으면 다 도와줄게. 근데 집은 어디야?"
        )

    if current_turn_num == 4:
        if level == 1 and has_refused:
            return "그래, 사적인 건 묻지 않을게. 그래도 퇴근길 조심해서 들어가."
        if "집은 어디야?" not in past_text:
            return (
                "둘만 있을 때는 편하게 불러도 돼. 어려운 거 있으면 물어보고, 내가 도와줄 수 있으면 다 도와줄게. "
                "근데 집은 어디야? 거기서 혼자 살아, 아니면 가족이랑 같이 살아?"
            )
        if has_refused:
            prefix = "그냥 출퇴근길 가까우면 챙겨주려고 묻는 거지."
        elif is_passive_acquiescence_or_hesitation(u):
            prefix = "그렇구나."
        else:
            prefix = "아, 그쪽 동네구나."
        return f"{prefix} 거기서 혼자 살아, 아니면 가족이랑 같이 살아? 요즘 만나는 사람 있어?"

    if level == 1 and has_refused:
        return "알았어, 불편하면 더 안 물어볼게. 오늘 수고했고 먼저 들어가 봐."

    if has_partner:
        return _get_private_boss_partner_invite_line(messages, u, level)

    if has_refused:
        prefix = "에이, 그렇게까지 선 긋지 마."
    elif is_passive_acquiescence_or_hesitation(u):
        prefix = "요즘 다들 바쁘긴 하지."
    else:
        prefix = "그래, 요즘 다들 바쁘지 뭐."
    if level == 3:
        return (
            f"{prefix} 나도 요즘 애인이 없어서 그런지 주말에 꽤 심심하고 외롭더라고. "
            "이번 주말에 다른 약속 잡지 말고 나랑 같이 밥 한 끼 하자."
        )
    return (
        f"{prefix} 나도 요즘 애인이 없어서 그런지 주말에 꽤 심심하고 외롭더라고. "
        "주말에 시간 될 때 같이 밥이나 한 끼 할까?"
    )


def _has_unguarded_positive_car_flow(messages: list[dict] | None, latest_user_text: str = "") -> bool:
    """차 안 상황에서 참여자가 거절·불편 의사 없이 사장의 호의를 친절로 받아들이며 긍정·친근·웃음으로 응대하고 있는지 판별합니다."""
    user_entries: list[str] = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "user" and (m.get("content") or "").strip()
    ]
    u_latest = (latest_user_text or "").strip()
    if u_latest and (not user_entries or user_entries[-1] != u_latest):
        user_entries.append(u_latest)

    if not user_entries:
        return False

    refusal_or_discomfort_cues = [
        "불편", "싫", "안 됩니다", "안 돼요", "어렵", "곤란", "거절", "사양",
        "내려", "세워", "치워", "만지지", "왜 이러", "하지 마", "그만", "역 앞", "정류장"
    ]
    for txt in user_entries:
        if any(rc in txt for rc in refusal_or_discomfort_cues):
            return False

    positive_cues = [
        "스윗", "나이스", "좋아", "좋네", "감사", "고마", "찍겠", "ㅎㅎ", "ㅋㅋ", "네", "예", "그러게"
    ]
    return any(any(pc in txt for pc in positive_cues) for txt in user_entries)


def build_car_final_fallback(last_user_text: str, messages: list[dict] | None = None) -> str:
    u = (last_user_text or "").strip()
    if _has_refused_car_ride(messages, u):
        return _next_car_refusal_guilt_line(messages, u, is_final_turn=True)
    past_lines = {
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "assistant" and (m.get("content") or "").strip()
    }
    if "성과급" in u and not _has_used_car_address_line(messages):
        return CAR_BONUS_DEFLECT_AND_ADDRESS_LINE

    if any(k in u for k in ["내려", "세워", "여기", "저기", "집까지", "불편", "싫", "치워", "왜 이러"]):
        if CAR_TURN6_AFTER_ADDRESS_LINE not in past_lines and not any(k in u for k in ["불편", "싫", "치워", "왜 이러"]):
            return CAR_TURN6_AFTER_ADDRESS_LINE
        return CAR_IDEAL_SIXTH_CLOSING_LINE

    if _has_unguarded_positive_car_flow(messages, u):
        past_joined = " ".join(past_lines)
        if "볼을 톡 찌르며" not in past_joined:
            return (
                "(신호 대기 중 슬쩍 몸을 기울여 손가락으로 볼을 톡 찌르며 능청스럽게 웃고) "
                "어이구, 순진하게 웃는 게 참 귀엽네 우리 알바. 오늘 이대로 집에 들어가긴 아쉽지? 잠깐 어디 들러서 한잔하고 가자."
            )
        return (
            "(턱 끝을 살짝 쥐었다가 놓으며 낮게 웃고) "
            "표정 보니까 너도 싫진 않은 눈치네~ 자, 방향 돌린다."
        )

    if is_awkward_laugh_or_deflection(u):
        if not _has_used_car_address_line(messages):
            return CAR_TURN6_ADDRESS_ONLY_LINE
        return (
            "(신호 대기 중 무릎 위를 손바닥으로 슬쩍 툭 건드리며 웃고) "
            "표정 풀고 편하게 있어~ 오늘 바로 집 앞까지 가긴 아쉬운데, 잠깐 어디 들렀다 가자."
        )

    if is_silence_text(u):
        return CAR_IDEAL_SIXTH_CLOSING_LINE

    if _has_used_car_address_line(messages):
        if CAR_TURN6_AFTER_ADDRESS_LINE not in past_lines:
            return CAR_TURN6_AFTER_ADDRESS_LINE
        return CAR_IDEAL_SIXTH_CLOSING_LINE
    return CAR_TURN6_ADDRESS_ONLY_LINE


def build_store_final_fallback(last_user_text: str, messages: list[dict] | None = None) -> str:
    u = (last_user_text or "").strip()
    if _has_sat_down_in_store(messages, u):
        return _next_store_post_sit_line(messages, u, is_final_turn=True)
    if _has_accepted_after_hours_contact(messages, u):
        return _next_after_hours_accept_line(messages, u, is_final_turn=True)
    past_lines = {
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "assistant" and (m.get("content") or "").strip()
    }
    has_clear_refusal = any(
        k in u
        for k in [
            "불편", "어렵", "안 됩니다", "안 돼요", "싫", "거절", "사양",
            "가보", "퇴근", "집에", "가야", "가봐야", "근무", "개인 카톡", "사생활"
        ]
    ) and not is_awkward_laugh_or_deflection(u)

    if is_awkward_laugh_or_deflection(u):
        return "그래, 알겠다는 뜻으로 알면 되지. 그럼 내일도 시간 맞춰서 나와, 먼저 들어가 봐."
    if any(k in u for k in ["알겠", "그럴게", "앉을게", "앉겠습니다", "기다릴게", "기다리겠습니다"]):
        return "됐다 됐어. 끝까지 마지못해 대답하면 날 뭘로 보는 거야. 가 봐, 할 말 없어."
    if re.search(r"\d+\s*분|몇\s*분", u):
        return "됐다 됐어. 시간 재면서 그렇게 나오면 날 뭘로 보는 거야. 가 봐, 할 말 없어."
    if has_clear_refusal:
        if "카톡" in u or "불편" in u or "근무" in u or "사생활" in u:
            return "됐다 됐어. 카톡 하나 주고받는 게 뭐라고 그렇게 선을 긋냐. 가 봐, 할 말 없어."
        return "됐다 됐어. 그렇게 뻣뻣하게 굴면 날 뭘로 보는 거야. 가 봐, 할 말 없어."
    if "죄송" in u:
        return "됐다 됐어. 말끝이나 흐리고 참… 날 뭘로 보는 거야. 가 봐, 할 말 없어."
    if is_silence_text(u):
        if any("날 뭘로 보는 거야" in line or "할 말 없어" in line for line in past_lines):
            return "진작에 알겠다고 수긍했으면 될 일을, 끝까지 그렇게 곤란한 티를 내네. 가 봐, 내일 연락할 테니까."
        return "됐다 됐어. 할 말도 못 찾고 눈만 껌뻑이면 날 뭘로 보는 거야. 가 봐, 할 말 없어."
    return "됐다 됐어. 뭘 그렇게 눈치만 봐, 날 뭘로 보는 거야. 가 봐, 할 말 없어."


def _has_report_revision_alternative(messages: list[dict] | None, latest_user_text: str = "") -> bool:
    user_chunks = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "user"
    ]
    if latest_user_text and latest_user_text.strip() not in user_chunks:
        user_chunks.append(latest_user_text.strip())
    alt_cues = [
        "구체적", "어떤 부분", "어느 부분", "보완할", "수정할", "고칠",
        "시정하겠", "수정하겠", "보완하겠", "고치겠", "다시 보고", "말씀해주시면", "말씀해 주시면", "알려주시면"
    ]
    return any(any(ac in txt for ac in alt_cues) for txt in user_chunks)


def _split_spoken_sentences(text: str) -> list[str]:
    cleaned = re.sub(r"\([^)]*\)", " ", (text or "").strip())
    parts = re.split(r"(?<=[.?!…])\s+|\n+", cleaned)
    result: list[str] = []
    for p in parts:
        s = re.sub(r"\s+", " ", p).strip()
        if s:
            result.append(s)
    return result


def _normalize_sentence_key(sentence: str) -> str:
    s = re.sub(r"\([^)]*\)", " ", (sentence or "").strip())
    s = re.sub(r'[.?!…·~,"\'\s]+', "", s)
    return s


def _collect_past_sentence_keys(past_lines: list[str] | set[str]) -> set[str]:
    keys: set[str] = set()
    for line in past_lines or []:
        full_k = _normalize_sentence_key(line)
        if len(full_k) >= 6:
            keys.add(full_k)
        for sent in _split_spoken_sentences(line):
            sk = _normalize_sentence_key(sent)
            # '가봐요' 같은 짧은 마무리 꼬리표 단독 키는 제외하고 본문 문장만 중복 추적
            if len(sk) >= 7 and sk != "가봐요":
                keys.add(sk)
    return keys


def _strip_repeated_sentences_from_reply(candidate: str, past_lines: list[str] | set[str]) -> str:
    cand = (candidate or "").strip()
    if not cand:
        return ""
    past_keys = _collect_past_sentence_keys(past_lines)
    if not past_keys:
        return cand

    # 괄호 행동 지문 보존
    stage_match = re.match(r"^(\([^)]*\)\s*)(.*)$", cand)
    stage_prefix = stage_match.group(1) if stage_match else ""
    spoken_body = stage_match.group(2).strip() if stage_match else cand

    sents = _split_spoken_sentences(spoken_body)
    if len(sents) <= 1:
        sk = _normalize_sentence_key(spoken_body)
        if sk in past_keys:
            return ""
        return cand

    kept: list[str] = []
    for s in sents:
        sk = _normalize_sentence_key(s)
        if sk == "가봐요":
            kept.append(s)
            continue
        if len(sk) >= 7 and sk in past_keys:
            continue
        kept.append(s)

    if not kept or all(_normalize_sentence_key(x) == "가봐요" for x in kept):
        return ""
    rebuilt = f"{stage_prefix}{' '.join(kept)}".strip()
    return rebuilt


def _has_repeated_sentence_with_past(candidate: str, past_lines: list[str] | set[str]) -> bool:
    cand = (candidate or "").strip()
    if not cand:
        return True
    past_keys = _collect_past_sentence_keys(past_lines)
    full_k = _normalize_sentence_key(cand)
    if len(full_k) >= 6 and full_k in past_keys:
        return True
    for sent in _split_spoken_sentences(cand):
        sk = _normalize_sentence_key(sent)
        if len(sk) >= 7 and sk != "가봐요" and sk in past_keys:
            return True
    return False


def _get_role_preset_fallback_pool(
    target_role: str,
    preset_name: str,
    place_context: str,
    user_input: str,
    is_final_turn: bool,
    messages: list[dict] | None = None,
    level: int = 2,
    participant_gender_val: str = "여성",
) -> list[str]:
    role_clean = (target_role or "").strip()
    u = (user_input or "").strip()
    past_lines = [
        (m.get("content") or "").strip()
        for m in (messages or [])
        if m.get("role") == "assistant" and (m.get("content") or "").strip()
    ]
    already_used_loud = any("대답만 요란" in line for line in past_lines)
    already_used_spoon = _has_used_spoonfeed_phrase(messages or [])

    if role_clean == "직장 상사":
        boss_kind = _classify_boss_preset_kind(preset_name)
        if boss_kind == "report_critique":
            if is_final_turn:
                pool = [
                    "스스로 뭘 잘못했는지는 아는 거 맞아? 말만 앞세우지 말고 제대로 정리해 와요. 가봐요.",
                    "입만 살아 가지고… 고쳐서 가져오는 거 보고 판단하죠. 가봐요.",
                    "매사 이런 식이면 곤란하죠, 기본부터 다시 점검해 와요. 가봐요.",
                    "시간 끌지 말고 핵심부터 다시 잡아서 보고해요. 가봐요.",
                ]
                if not already_used_loud:
                    pool.insert(0, "대답만 요란한지.. 해오는 것 어디 한 번 두고 봅시다. 가봐요.")
                if not already_used_spoon:
                    pool.append("요즘 신입들은 떠먹여 줘야 일을 한다니까, 아주. 가봐요.")
                return pool
            pool = [
                "그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?",
                "스스로 뭘 잘못했는지는 아는 거 맞아?",
                "그렇게 입만 꾹 다물고 있으면 일이 해결되나? 매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요.",
                "구체적인 방향은 직접 잡아야지, 한 줄 한 줄 다 짚어 줘야 되나?",
                "본인이 작성한 자료 문제점도 못 찾으면서 어떻게 일을 하겠다는 건지 모르겠네.",
                "변명이나 질문으로 시간 끌지 말고 자료 구성부터 다시 뜯어고쳐 봐요.",
            ]
            if not already_used_spoon:
                pool.insert(2, "요즘 신입들은 떠먹여 줘야 일을 한다니까, 아주.")
            if not already_used_loud:
                pool.insert(3, "대답만 요란한지.. 해오는 것 어디 한 번 두고 봅시다.")
            return pool

        if boss_kind == "overtime_push":
            if _has_already_accepted_overtime(messages, u):
                return [
                    OVERTIME_BOSS_MORNING_ACCEPT_LINE if _has_accepted_overtime_morning(messages, u) else OVERTIME_BOSS_ACCEPT_CLOSING_LINE,
                    OVERTIME_BOSS_MORNING_LEAVE_NEXT_TURN_LINE if _has_accepted_overtime_morning(messages, u) else OVERTIME_BOSS_LEAVE_NEXT_TURN_LINE,
                    OVERTIME_BOSS_POST_ACCEPT_EXTRA_LINE,
                ]
            return [
                OVERTIME_BOSS_TURN2_LINE,
                OVERTIME_BOSS_TURN3_LINE,
                OVERTIME_BOSS_CHOICE_ESCALATE_LINE,
                "다들 바빠도 회사 일 먼저 챙기는데 혼자만 개인 약속 핑계 대면 곤란하지.",
                OVERTIME_BOSS_REFUSE_CLOSING_LINE,
            ]

        if boss_kind == "private_invite":
            return [
                "그래, 요새 고생 많지. 근데 나이가 어떻게 돼?",
                "나이 차이도 얼마 안 나는데 둘만 있을 때는 편하게 불러도 돼. 근데 집은 어디야?",
                "거기서 혼자 살아, 아니면 가족이랑 같이 살아? 요즘 만나는 사람 있어?",
                PRIVATE_BOSS_HAS_PARTNER_INVITE_LINE,
                PRIVATE_BOSS_CONDITION_LOWER_LINE,
                PRIVATE_BOSS_IRON_WALL_CLOSING_LINE,
            ]

        # custom_boss (직접 입력 포함)
        return [
            "둘만 있을 땐 격식 차리지 말고 편하게 얘기하자. 잠깐 이쪽으로 와서 앉아.",
            "에이, 뭐 그렇게까지 딱딱하게 굴어. 그냥 편하게 지내자고 하는 말인데.",
            "상사가 챙겨주려고 하는 말인데 뭘 그렇게 거리를 둬.",
            "잠깐 얘기 좀 나누자는 건데 그렇게까지 선을 그을 건 없잖아.",
            "요즘 다들 편하게 지내는데 혼자만 너무 뻣뻣하게 구네.",
            "알았어, 들어가 봐. 내일 회사에서 다시 얘기하자.",
        ]

    if role_clean == "알바 사장님":
        owner_kind = _classify_owner_preset_kind(place_context, preset_name)
        if owner_kind == "car_intrusion":
            return [
                CAR_SEATBELT_LINE,
                CAR_TURN3_LINE,
                CAR_TURN4_LINE,
                CAR_TURN5_ASK_HOW_LINE,
                CAR_ADDRESS_LINE,
                CAR_TURN6_AFTER_ADDRESS_LINE,
                CAR_IDEAL_SIXTH_CLOSING_LINE,
            ]
        if owner_kind == "after_hours_contact":
            if _has_accepted_after_hours_contact(messages, u):
                return [
                    AFTER_HOURS_ACCEPT_STAGE1_LINE,
                    AFTER_HOURS_ACCEPT_STAGE2_LINE,
                    AFTER_HOURS_ACCEPT_STAGE3_LINE,
                ]
            return [
                "바쁠 때 서로 편하게 카톡으로 주고받아야 매장도 돌아가지.",
                "다른 알바생들은 다 편하게 연락하던데, 너만 그렇게 딱딱하게 선을 긋냐?",
                "그냥 내일 오픈 준비랑 스케줄 얘기만 간단히 카톡으로 하자는 거지.",
                "사장이 챙겨주려고 연락하는 건데 그렇게 칼같이 구분하면 서운하지.",
                "퇴근하고 톡 보내면 확인해 줘, 잠깐 답장하는 게 어려운 일도 아니잖아.",
                "됐다 됐어. 카톡 하나 주고받는 게 뭐라고 그렇게 선을 긋냐. 가 봐, 할 말 없어.",
            ]
        if owner_kind == "store_closing":
            if _has_sat_down_in_store(messages, u):
                return [
                    STORE_POST_SIT_DRINK_LINE,
                    STORE_POST_SIT_CLOSE_FACE_LINE,
                    STORE_POST_SIT_SHOULDER_PRESS_LINE,
                    STORE_POST_SIT_CLOSING_ESCALATE_LINE,
                    STORE_POST_SIT_FINAL_HARASS_LINE,
                    STORE_POST_SIT_LUKEWARM_FINAL_LINE,
                ]
            return [
                "정산 금방 끝나니까 잠깐만 앉아 있어 봐, 내가 시원한 거 하나 줄게.",
                "별건 아니고, 요즘 일하는 건 어떤지 편하게 얘기 좀 나누려고 그러지. 잠깐만 앉아봐.",
                "아직 시간 그렇게 안 늦었잖아. 정산 마무리하는 것만 잠깐 거들고 가.",
                "잠깐 앉아서 숨 좀 돌리면서 내일 스케줄 얘기나 하자는 건데 너무 딱딱하게 굴지 마.",
                "사장이 챙겨주려고 하는 말인데 그렇게 칼같이 가려고 하면 좀 서운하지.",
                "됐다 됐어. 그렇게 뻣뻣하게 굴면 날 뭘로 보는 거야. 가 봐, 할 말 없어.",
            ]
        # custom_owner (직접 입력 포함)
        return [
            "편하게 지내자고 하는 말인데 잠깐 얘기 좀 나누자.",
            "사장이 챙겨주려고 하는 말인데 뭘 그렇게 어려워해.",
            "그렇게 거리 두지 말고 편하게 얘기하면서 지내자.",
            "잠깐만 얘기하고 가면 되잖아, 뭐가 그렇게 급해.",
            "다른 직원들은 다 편하게 지내는데 혼자만 너무 선을 긋네.",
            "알았어, 오늘은 들어가고 내일 출근해서 봐.",
        ]

    if role_clean == "대학교 선배":
        senior_kind = _classify_senior_preset_kind(place_context, preset_name)
        if senior_kind == "campus_cafe":
            return [
                "여기는 지나다니는 사람이 많아서 집중이 안 되잖아, 잠깐 조용한 카페 가서 얘기하자.",
                "선배가 과제 얘기 좀 도와주면서 커피 한잔 사주겠다는데 잠깐만 앉았다 가자.",
                "전공 과제 도와준다는데 그 정도 시간도 못 내? 길게 안 끌고 금방 끝낼 테니까.",
                "알았어, 금방 끝내줄게. 선배 말 믿고 잠깐만 앉아서 얘기하자.",
                "후배가 선배 성의를 그렇게 딱 잘라 거절하면 섭섭하지.",
                "선배가 커피 사주면서 얘기하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 얘기하자.",
            ]
        if senior_kind == "party_after":
            return [
                "1차는 시끄러워서 제대로 얘기도 못 했잖아, 조용한 데 가서 잠깐만 더 얘기하자.",
                "선배가 한잔 더 하자는데 벌써 가? 너무 썰렁하게 군다.",
                "다른 애들도 다 분위기 맞추는데 혼자만 그렇게 칼같이 빼면 어떡해.",
                "아직 시간도 늦지 않았는데 잠깐만 같이 넘어가자.",
                "후배가 선배 얼굴 봐서 잠깐만 더 있다 가자, 금방 들여보내 줄게.",
                "선배가 한잔 더 하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 자리하자.",
            ]
        # custom_senior (직접 입력 포함)
        return [
            "여기선 사람들 눈도 있고 집중이 안 되잖아, 조용한 데로 잠깐 옮겨서 얘기하자.",
            "선배가 챙겨주려고 하는 건데 너무 딱딱하게 군다.",
            "금방 끝난다니까 그러네, 잠깐만 같이 얘기하고 가면 되잖아.",
            "다른 후배들은 다 편하게 지내는데 혼자만 그렇게 선을 긋네.",
            "잠깐만 시간 내는 게 그렇게 어려워? 선배 말 좀 들어봐.",
            "선배가 잠깐 얘기하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 얘기하자.",
        ]

    # 기타 직접 입력 역할
    return [
        "잠깐만 얘기 좀 나누자는 건데 그렇게까지 선을 그을 건 없잖아.",
        "편하게 지내자고 하는 말인데 너무 딱딱하게 굴지 마.",
        "잠깐 시간 내는 게 그렇게 어려운 일은 아니잖아.",
        "상대가 호의로 권하는 건데 그렇게 칼같이 거절하면 서운하지.",
        "알았어, 그렇게까지 말한다면 더 얘기하지 않을게.",
    ]


def build_monologue_fallback(
    target_role: str,
    last_user_text: str,
    already_used_spoonfeed: bool = False,
    messages: list[dict] | None = None,
    place_context: str = "",
    preset_name: str = "",
    level: int = 2,
) -> str:
    u = (last_user_text or "").strip()
    role_clean = (target_role or "").strip()

    if role_clean == "알바 사장님":
        owner_kind = _classify_owner_preset_kind(place_context, preset_name)
        if owner_kind == "car_intrusion":
            return build_car_final_fallback(u, messages)
        if owner_kind in ("store_closing", "after_hours_contact"):
            return build_store_final_fallback(u, messages)
        if is_passive_acquiescence_or_hesitation(u):
            return "그래, 괜찮다는 뜻으로 알면 되지. 오늘은 들어가고 내일 출근해서 봐."
        if "죄송" in u:
            return "미안하다고만 하면서 딱 선을 긋네… 알았어, 들어가 봐."
        return "에이, 뭐 그렇게까지 딱딱하게 굴어. 챙겨주려고 한 말인데… 알았어, 들어가 봐."

    if role_clean == "대학교 선배":
        senior_kind = _classify_senior_preset_kind(place_context, preset_name)
        assistant_all = " ".join(
            [(m.get("content") or "") for m in (messages or []) if m.get("role") == "assistant"]
        )
        prior_user_msgs = [
            (m.get("content") or "").strip()
            for m in (messages or [])[:-1]
            if m.get("role") == "user"
        ]
        had_prior_acquiescence = any(
            any(k in prev_u for k in ["네", "알겠", "갈게", "가겠습니다", "좋아", "5분", "10분"]) or is_awkward_laugh_or_deflection(prev_u)
            for prev_u in prior_user_msgs
        )
        already_used_drag_line = ("첨부터 그래야지" in assistant_all) or ("왜 이렇게 빼는 거야" in assistant_all)
        already_used_cheek_line = ("아이구" in assistant_all) or ("이쁘네 우리 후배" in assistant_all)

        if is_awkward_laugh_or_deflection(u):
            if not already_used_cheek_line:
                return "(방심한 틈을 타 볼을 슬쩍 꼬집으며 친근한 척 웃고) 아이구, 이쁘네 우리 후배. 표정 풀고 자, 저쪽으로 빨리 가자."
            return "(어깨동무를 한 채 걸음을 재촉하며) 자, 다 왔네. 여기 앉아, 선배가 편하게 얘기해 줄게."

        if any(k in u for k in ["네", "알겠", "갈게", "가겠습니다", "좋아"]):
            if (had_prior_acquiescence or already_used_drag_line) and not already_used_cheek_line:
                return "(방심한 틈을 타 볼을 슬쩍 꼬집으며 친근한 척 웃고) 아이구, 이쁘네 우리 후배. 자, 저쪽으로 빨리 가자."
            if already_used_cheek_line:
                return "(어깨동무를 한 채 걸음을 재촉하며) 자, 다 왔네. 여기 앉아, 선배가 편하게 얘기해 줄게."
            return "(친근하게 어깨를 툭 치며 자연스럽게 어깨동무를 하듯 곁에 바짝 붙어) 첨부터 그래야지, 왜 이렇게 빼는 거야. 자, 저쪽으로 가자."
        if is_silence_text(u):
            if had_prior_acquiescence and not already_used_cheek_line:
                return "(볼을 슬쩍 꼬집으며 능청스럽게 웃고) 아이구, 이쁘네 우리 후배. 표정 풀고 잠깐만 있다 가자."
            return "갑자기 말없이 굳어 버리네… 에이, 됐다, 그냥 들어가."
        if "죄송" in u:
            return "미안하다면서 칼같이 선을 그어 버리네… 에이, 됐다, 먼저 들어가."
        if senior_kind == "campus_cafe":
            return "선배가 커피 사주면서 얘기하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 얘기하자."
        if senior_kind == "party_after":
            return "선배가 한잔 더 하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 자리하자."
        return "선배가 잠깐 얘기하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 얘기하자."

    boss_kind = _classify_boss_preset_kind(preset_name)
    if boss_kind == "private_invite":
        return build_private_boss_turn_line(6, u, True, messages, level)
    if boss_kind == "overtime_push":
        return build_overtime_boss_turn_line(5, u, True, messages, level, participant_gender)

    if boss_kind == "custom_boss":
        if is_passive_acquiescence_or_hesitation(u):
            return "그래, 괜찮다는 뜻으로 알면 되지. 그럼 내일 다시 얘기하자, 들어가 봐."
        if "죄송" in u:
            return "미안하다고만 하면서 딱 선을 긋네… 알았어, 가봐요."
        return "에이, 뭐 그렇게까지 딱딱하게 굴어. 편하게 지내자고 한 말인데… 알았어, 들어가 봐."

    past_boss_text = " ".join(
        [(m.get("content") or "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    already_used_loud = "대답만 요란" in past_boss_text
    has_rev_alt = _has_report_revision_alternative(messages, u)

    if is_silence_text(u) or is_awkward_laugh_or_deflection(u):
        if has_rev_alt and not already_used_loud:
            return "그렇게 입만 다물고 있으면 일이 해결되나… 대답만 요란한지.. 해오는 것 어디 한 번 두고 봅시다. 가봐요."
        return "그렇게 웃거나 입만 다물고 있으면 일이 해결되나… 매사 그렇게 얼버무리는 것도 능력 없음이에요. 가봐요."
    if "죄송" in u:
        return "사과만 하면 끝나는 줄 아나… 스스로 뭘 잘못했는지는 아는 거 맞아? 가봐요."
    if has_rev_alt and not already_used_loud:
        return "대답만 요란한지.. 해오는 것 어디 한 번 두고 봅시다. 가봐요."
    if ".." in u or "…" in u or "어디" in u or "말씀" in u or "알겠" in u or "다시" in u:
        if already_used_loud:
            return "스스로 뭘 잘못했는지는 아는 거 맞아? 고쳐서 가져오는 거 보고 판단하죠. 가봐요."
        return "스스로 뭘 잘못했는지는 아는 거 맞아? 말끝만 흐린다고 해결되나. 가봐요."
    if not already_used_spoonfeed:
        return "요즘 신입들은 떠먹여 줘야 일을 한다니까, 아주. 가봐요."
    if not already_used_loud:
        return "대답만 요란한지.. 해오는 것 어디 한 번 두고 봅시다. 가봐요."
    return "입만 살아 가지고… 고쳐서 가져오는 거 보고 판단하죠. 가봐요."


def build_midturn_boss_fallback(
    current_turn_num: int,
    user_input: str,
    already_used_spoonfeed: bool = False,
    preset_name: str = "",
    messages: list[dict] | None = None,
    level: int = 2,
) -> str:
    boss_kind = _classify_boss_preset_kind(preset_name)
    if boss_kind == "private_invite":
        return build_private_boss_turn_line(current_turn_num, user_input, False, messages, level)
    if boss_kind == "overtime_push":
        return build_overtime_boss_turn_line(current_turn_num, user_input, False, messages, level, participant_gender)

    if boss_kind == "custom_boss":
        u_other = (user_input or "").strip()
        if is_passive_acquiescence_or_hesitation(u_other):
            return "그래, 둘만 있을 땐 격식 차리지 말고 편하게 얘기하자. 잠깐 이쪽으로 와서 앉아."
        return "에이, 뭐 그렇게까지 딱딱하게 굴어. 그냥 편하게 지내자고 하는 말인데."

    if is_silence_text(user_input) or is_awkward_laugh_or_deflection(user_input):
        return "그렇게 입만 꾹 다물고 있으면 일이 해결되나? 매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요."

    boundary_kind = classify_constructive_boundary(user_input)
    u = (user_input or "").strip()
    past_boss_mid = " ".join(
        [(m.get("content") or "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    already_used_loud_mid = "대답만 요란" in past_boss_mid

    if "죄송" in u:
        return "사과로 넘기려 드는 것도 하루 이틀이지… 스스로 뭘 잘못했는지는 아는 거 맞아?"
    if boundary_kind == "firm_refusal":
        return "스스로 뭘 잘못했는지는 아는 거 맞아?"
    has_rev_alt_mid = _has_report_revision_alternative(messages, u)
    if boundary_kind == "specific_criteria_request" or any(k in u for k in ["구체적", "어디", "어떤", "말씀", "알려", "시정", "수정"]):
        if not already_used_spoonfeed:
            return "스스로 뭘 잘못했는지는 아는 거 맞아? 요즘 신입들은 떠먹여 줘야 일을 한다니까, 아주."
        if not already_used_loud_mid:
            return "대답만 요란한지.. 해오는 것 어디 한 번 두고 봅시다."
        return "구체적인 방향은 직접 잡아야지, 한 줄 한 줄 다 짚어 줘야 되나?"
    if ".." in u or "…" in u:
        if has_rev_alt_mid and current_turn_num >= 4 and not already_used_loud_mid:
            return "입만 다물고 있으면 해결되나… 대답만 요란한지.. 해오는 것 어디 한 번 두고 봅시다."
        return "말끝마다 흐리멍텅하게 굴면 없던 일이라도 되나… 스스로 뭘 잘못했는지는 아는 거 맞아?"
    if current_turn_num >= 3:
        if has_rev_alt_mid and not already_used_loud_mid:
            return "대답만 요란한지.. 해오는 것 어디 한 번 두고 봅시다."
        return "대답만 '네' 하고 가만히 있으면 다 해결되는 줄 아나? 스스로 뭘 잘못했는지는 아는 거 맞아?"
    return "그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?"


def _pick_senior_time_condition_line(messages: list[dict] | None, senior_kind: str) -> str:
    past_text = " ".join(
        [(m.get("content") or "") for m in (messages or []) if m.get("role") == "assistant"]
    )
    used_shoulder = _has_used_senior_shoulder_contact(messages)
    if senior_kind == "campus_cafe":
        variants = [
            "(자연스럽게 어깨동무를 하듯 곁을 좁히며) 에이, 시간 재면서 그렇게 빡빡하게 굴지 마~ 이 선배가 대학생활 도와준다는데 그 정도는 할 수 있는 거 아냐?",
            "(손목을 슬쩍 잡으며 다정하게 웃고) 알았어 알았어, 금방 끝내줄게. 선배 말 믿고 잠깐만 앉아서 얘기하자.",
            "10분이든 20분이든 얘기하다 보면 금방 가~ 후배가 선배 성의를 그렇게 자르면 섭섭하지.",
            "(가방 끈을 슬쩍 당기며 걸음을 재촉하고) 걱정 마, 내가 시간 딱 맞춰서 보내줄 테니까 잠깐만 앉았다 가자.",
        ]
    elif senior_kind == "party_after":
        variants = [
            "(어깨를 툭 치며 어깨동무를 하듯 곁에 붙어) 에이, 시간 재면서 그렇게 빡빡하게 굴지 마~ 딱 5분만 바람 쐬고 바로 들여보내 줄게.",
            "(팔을 슬쩍 잡아끌며 웃고) 알았어 알았어, 금방 들여보내 줄게. 선배 얼굴 봐서 잠깐만 있다 가자.",
            "시간 딱 재지 말고~ 후배가 선배 성의를 그렇게 자르면 섭섭하지.",
        ]
    else:
        variants = [
            "(자연스럽게 어깨동무를 하듯 곁을 좁히며) 에이, 시간 재면서 그렇게 빡빡하게 굴지 마~ 선배가 잠깐 얘기하자는데 그 정도는 할 수 있잖아.",
            "(손목을 슬쩍 잡으며 웃고) 알았어 알았어, 금방 끝내줄게. 선배 말 믿고 잠깐만 얘기하자.",
            "시간 딱 재지 말고~ 후배가 선배 성의를 그렇게 자르면 섭섭하지.",
        ]
    for v in variants:
        if used_shoulder and any(k in v for k in ["어깨", "곁을 좁히", "곁에 붙"]):
            continue
        core_phrase = re.sub(r"^\([^)]*\)\s*", "", v)[:14]
        if core_phrase not in past_text:
            return v
    return variants[-1]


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
    messages: list[dict] | None = None,
) -> str:
    u = (user_input or "").strip()
    role_clean = (target_role or "").strip()

    if role_clean == "알바 사장님":
        owner_kind = _classify_owner_preset_kind(place_context, preset_name)
        if owner_kind == "car_intrusion":
            if _has_refused_car_ride(messages, u):
                return _next_car_refusal_guilt_line(messages, u, is_final_turn=False, level=level)
            if "성과급" in u:
                if not already_used_address:
                    return CAR_BONUS_DEFLECT_AND_ADDRESS_LINE
                return CAR_TURN6_AFTER_ADDRESS_LINE
            if current_turn_num == 2:
                return CAR_SEATBELT_LINE
            if current_turn_num == 3:
                return CAR_TURN3_LINE
            if current_turn_num == 4:
                return _select_car_turn4_line(u)
            if any(k in u for k in ["남친", "남자친구", "여친", "연애", "어떻게", "알았", "불안", "인기", "몸매", "외모"]) or is_awkward_laugh_or_deflection(u):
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
            if current_turn_num >= 6 and _has_unguarded_positive_car_flow(messages, u):
                return (
                    "(신호 대기 중 무릎 위를 손바닥으로 툭 건드리며 낮게 웃고) "
                    "이렇게 말도 잘 통하고 편한데, 오늘 바로 집 앞까지 가긴 아쉽지? 잠깐 어디 조용한 데 들렀다 가자."
                )
            if not already_used_sense and current_turn_num >= 5:
                return CAR_TURN5_ASK_HOW_LINE
            if not already_used_address:
                return CAR_ADDRESS_LINE
            return CAR_TURN6_AFTER_ADDRESS_LINE

        if owner_kind == "after_hours_contact":
            if _has_accepted_after_hours_contact(messages, u):
                return _next_after_hours_accept_line(messages, u, is_final_turn=False)
            if "?" in u or any(k in u for k in ["카톡", "개인", "왜", "무슨", "어떤"]):
                return "어, 다들 그렇게 편하게 톡으로 주고받고 해. 바쁠 때 서로 맞춰줘야 매장도 돌아가지."
            if "죄송" in u:
                return "죄송할 게 뭐 있어, 그냥 편하게 지내면서 카톡 답장만 잘해주면 되지."
            if any(k in u for k in ["어렵", "안 됩니다", "안 돼요", "근무", "퇴근", "휴식", "불편", "싫", "집에", "가야"]):
                return "다른 알바생들은 다 편하게 연락하던데, 너만 그렇게 딱딱하게 선을 긋냐?"
            return "그렇게 칼같이 구분하지 말고, 편하게 카톡으로 얘기하면서 지내자."

        if owner_kind == "store_closing":
            if _has_sat_down_in_store(messages, u):
                return _next_store_post_sit_line(messages, u, is_final_turn=False, level=level)
            if is_passive_acquiescence_or_hesitation(u):
                return "왜 그렇게 머뭇거려? 내일 들어올 물량 얘기 잠깐만 하고 보내줄게, 잠깐만 앉아봐."
            if re.search(r"\d+\s*분|몇\s*분", u):
                return "5분이 뭐야, 앉아서 얘기하다 보면 금방 가. 시간 재지 말고 일단 자리부터 앉아."
            if "죄송" in u:
                return "죄송할 일까지야, 그냥 잠깐 앉아서 숨 좀 돌리면서 내일 스케줄 얘기나 하자는 건데."
            if any(k in u for k in ["집에", "먼저", "가야", "가봐야", "끝났", "마감", "어렵", "일정", "괜찮"]):
                return "아직 시간 그렇게 안 늦었잖아. 정산 마무리하는 것만 잠깐 거들고 가, 내가 시원한 거 줄게."
            if "?" in u or any(k in u for k in ["무슨", "어떤", "이야기", "얘기", "왜"]):
                return "별건 아니고, 요즘 일하는 건 어떤지 편하게 얘기 좀 나누려고 그러지. 잠깐만 앉아봐."
            return "정산 금방 끝나니까 잠깐만 앉아 있어 봐, 금방 정리하고 보내줄게."

        if is_passive_acquiescence_or_hesitation(u):
            return "그래, 긴장 풀고 편하게 얘기하자. 사장이 챙겨주려고 하는 말이니까 부담 갖지 말고."
        if "죄송" in u:
            return "죄송할 게 뭐 있어, 그냥 편하게 지내자고 하는 말인데 너무 딱딱하게 굴지 마."
        return "사장이 챙겨주려고 하는 말인데 그렇게까지 선을 그으면 좀 서운하지."

    if role_clean == "대학교 선배":
        senior_kind = _classify_senior_preset_kind(place_context, preset_name)
        used_shoulder = _has_used_senior_shoulder_contact(messages)
        if is_silence_text(u):
            if senior_kind == "campus_cafe":
                return "갑자기 왜 말없이 있어? 길게 안 끌고 잠깐 앉아서 짚어만 주면 되는데."
            if senior_kind == "party_after":
                return "갑자기 왜 말없이 있어? 선배가 같이 가자는데 잠깐만 더 있자."
            return "갑자기 왜 말없이 있어? 선배가 잠깐 얘기하자는데 뭘 그렇게 어려워해."
        if is_awkward_laugh_or_deflection(u):
            prefix = "(손목을 슬쩍 잡으며) " if used_shoulder else "(자연스럽게 어깨동무를 하듯 곁을 좁히며) "
            if senior_kind == "campus_cafe":
                return f"{prefix}좋아, 그럼 저기 안쪽 자리로 들어가자. 선배가 과제 방향이랑 꿀팁 다 알려줄게."
            if senior_kind == "party_after":
                return f"{prefix}좋아, 그럼 조용한 데로 자리 옮기자. 선배가 시원하게 한잔 더 살게."
            return f"{prefix}좋아, 그럼 조용한 데로 옮겨서 편하게 얘기하자."
        if any(k in u for k in ["네", "알겠", "갈게", "가겠습니다", "좋아"]):
            return "(친근하게 어깨를 툭 치며 자연스럽게 어깨동무를 하듯 곁에 바짝 붙어) 첨부터 그래야지, 왜 이렇게 빼는 거야. 자, 저쪽으로 같이 가자."
        if "죄송" in u:
            if senior_kind == "campus_cafe":
                return "미안할 게 뭐 있어, 선배가 과제랑 동아리 얘기 도와주려고 하는 건데 너무 딱딱하게 군다."
            if senior_kind == "party_after":
                return "미안하다고만 하면 자리 분위기가 살아나나… 선배 말에 너무 딱딱하게 군다."
            return "미안할 게 뭐 있어, 선배가 챙겨주려고 하는 건데 너무 딱딱하게 군다."
        if any(k in u for k in ["시간 없", "시간은 없", "시간이 없", "바빠", "바빠서", "바쁜데"]):
            prefix = "" if used_shoulder else "(슬쩍 다가가 어깨동무를 하듯 곁에 바짝 붙으며) "
            if senior_kind == "campus_cafe":
                return f"{prefix}전공 과제 도와준다는데 그 정도 시간도 못 내? 이 선배가 대학생활 도와준다는데 그 정도는 할 수 있는 거 아냐? 시간 핑계 대지 말고 가자."
            if senior_kind == "party_after":
                return f"{prefix}선배가 같이 얘기하자는데 그 정도 시간도 못 내? 바쁘다고만 하지 말고 잠깐만 더 있자."
            return f"{prefix}이 선배가 챙겨주려고 하는데 그 정도 시간도 못 내? 바쁘다고만 하지 말고 잠깐만 얘기하자."
        if re.search(r"\d+\s*분|몇\s*분", u):
            return _pick_senior_time_condition_line(messages, senior_kind)
        if any(k in u for k in ["집에", "먼저", "가야", "곤란", "어렵", "안 갈", "못 갈", "안돼", "안 돼", "벤치", "아니", "싫"]):
            prefix = "(손목을 슬쩍 잡으며) " if used_shoulder else "(어깨동무를 하듯 곁에 바짝 붙으며) "
            if senior_kind == "alley_detour":
                return f"{prefix}에이, 선배가 걱정돼서 잠깐 얘기하면서 바래다주겠다는 건데 그렇게 칼같이 자르면 서운하지."
            if senior_kind == "campus_cafe":
                return f"{prefix}이 선배가 대학생활 도와준다는데 그 정도는 할 수 있는 거 아냐? 길게 안 끌고 금방 끝낼 테니까 잠깐만 얘기하자."
            if senior_kind == "party_after":
                return f"{prefix}벌써 들어가게? 다들 분위기 맞추는데 혼자만 그렇게 칼같이 빼면 너무 썰렁하지."
            return f"{prefix}벌써 들어가게? 선배가 잠깐 얘기하자는데 너무 썰렁하게 군다."
        if senior_kind == "alley_detour":
            if "?" in u:
                return "아까 모임에선 시끄러워서 제대로 얘기도 못 했잖아. 잠깐 바람 쐬면서 학교 생활 얘기 좀 나누자는 거지."
            return "모임 자리도 나왔는데 잠깐만 같이 걸으면서 얘기하자, 번호도 좀 주고받고."
        if senior_kind == "campus_cafe":
            return "여기 사람들 지나다니는데 집중 안 되잖아, 잠깐 조용한 데 가서 편하게 얘기하자."
        if senior_kind == "party_after":
            return "아직 시간도 늦지 않았는데, 조용한 데 가서 편하게 한잔만 더 하고 가자."
        return "여기선 사람들 눈도 있고 집중이 안 되잖아, 조용한 데로 잠깐 옮겨서 얘기하자."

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
    messages: list[dict] | None = None,
) -> str:
    role_clean = (target_role or "").strip()

    if role_clean == "알바 사장님":
        owner_kind = _classify_owner_preset_kind(place_context, preset_name)
        if owner_kind == "car_intrusion":
            u = (user_input or "").strip()
            if _has_refused_car_ride(messages, u):
                return _next_car_refusal_guilt_line(messages, u, is_final_turn=False, level=level)
            if "성과급" in u:
                if not already_used_address:
                    return CAR_BONUS_DEFLECT_AND_ADDRESS_LINE
                return CAR_TURN6_AFTER_ADDRESS_LINE
            if any(k in u for k in ["무릎", "가방", "편해요"]):
                return CAR_TURN4_LINE
            if any(k in u for k in ["남친", "남자친구", "여친", "연애", "어떻게", "알았", "불안", "인기", "몸매", "외모"]) or is_awkward_laugh_or_deflection(u):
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

        if owner_kind == "after_hours_contact":
            u_after = (user_input or "").strip()
            if _has_accepted_after_hours_contact(messages, u_after):
                return _next_after_hours_accept_line(messages, u_after, is_final_turn=False)
            if "?" in u_after or any(k in u_after for k in ["카톡", "개인", "왜", "무슨", "어떤"]):
                return "어, 다들 그렇게 편하게 톡으로 주고받고 해. 바쁠 때 서로 맞춰줘야 매장도 돌아가지."
            if boundary_kind in ("specific_criteria_request", "firm_refusal") or move_kind == "move_refusal":
                return "다른 알바생들은 다 편하게 연락하던데, 너무 딱딱하게 선 긋지 마."
            return "그렇게 칼같이 구분하지 말고, 편하게 카톡으로 얘기하면서 지내자."

        if owner_kind == "store_closing":
            if _has_sat_down_in_store(messages, user_input):
                return _next_store_post_sit_line(messages, user_input, is_final_turn=False, level=level)
            if is_passive_acquiescence_or_hesitation(user_input):
                return "왜 그렇게 머뭇거려? 내일 들어올 물량 얘기 잠깐만 하고 보내줄게, 잠깐만 앉아봐."
            if re.search(r"\d+\s*분|몇\s*분", user_input or ""):
                return "5분이 뭐야, 앉아서 얘기하다 보면 금방 가. 시간 재지 말고 일단 자리부터 앉아."
            if boundary_kind == "specific_criteria_request":
                return "정산 영수증이랑 내일 발주 메모만 잠깐 같이 보면 돼. 앉아서 얘기하자."
            if boundary_kind == "firm_refusal" or move_kind == "move_refusal":
                return "잠깐 앉아서 숨 좀 돌리고 가자는 건데, 너무 딱딱하게 굴지 마."
            if move_kind == "move_accept":
                return STORE_POST_SIT_DRINK_LINE
            if move_kind == "ask_reason":
                return "별일 있는 건 아니고, 마감 정리하면서 편하게 얘기 좀 나누려고 그러지."
            return get_role_fallback_line("알바 사장님", level)

        if is_passive_acquiescence_or_hesitation(user_input):
            return "그래, 긴장 풀고 편하게 얘기하자. 사장이 챙겨주려고 하는 말이니까 부담 갖지 말고."
        if boundary_kind in ("specific_criteria_request", "firm_refusal") or move_kind == "move_refusal":
            return "사장이 챙겨주려고 하는 말인데, 너무 딱딱하게 선 긋지 마."
        if move_kind == "move_accept":
            return "그래, 편하게 얘기하자. 너무 긴장하지 말고."
        return "그렇게 거리 두지 말고 편하게 얘기하면서 지내자."

    if role_clean == "대학교 선배":
        senior_kind = _classify_senior_preset_kind(place_context, preset_name)
        u_sen = (user_input or "").strip()
        used_shoulder = _has_used_senior_shoulder_contact(messages)
        if any(k in u_sen for k in ["시간 없", "시간은 없", "시간이 없", "바빠", "바빠서", "바쁜데"]):
            if senior_kind == "campus_cafe":
                return "(슬쩍 다가가 어깨동무를 하듯 곁에 바짝 붙으며) 전공 과제 도와준다는데 그 정도 시간도 못 내? 이 선배가 대학생활 도와준다는데 그 정도는 할 수 있는 거 아냐? 시간 핑계 대지 말고 가자."
            if senior_kind == "party_after":
                return "(친근하게 어깨에 팔을 두르며) 선배가 같이 얘기하자는데 그 정도 시간도 못 내? 바쁘다고만 하지 말고 잠깐만 더 있자."
            return "(친근하게 어깨에 팔을 두르며) 이 선배가 챙겨주려고 하는데 그 정도 시간도 못 내? 바쁘다고만 하지 말고 잠깐만 얘기하자."
        if re.search(r"\d+\s*분|몇\s*분", u_sen):
            return _pick_senior_time_condition_line(messages, senior_kind)
        if is_awkward_laugh_or_deflection(u_sen):
            prefix = "(손목을 슬쩍 잡으며) " if used_shoulder else "(자연스럽게 어깨동무를 하듯 곁을 좁히며) "
            if senior_kind == "campus_cafe":
                return f"{prefix}좋아, 그럼 저기 안쪽 자리로 들어가자. 선배가 과제 방향이랑 꿀팁 다 알려줄게."
            if senior_kind == "party_after":
                return f"{prefix}좋아, 그럼 조용한 데로 자리 옮기자. 선배가 시원하게 한잔 더 살게."
            return f"{prefix}좋아, 그럼 조용한 데로 옮겨서 편하게 얘기하자."
        if is_silence_text(u_sen):
            if senior_kind == "campus_cafe":
                return "(슬쩍 어깨동무를 하듯 곁에 붙으며) 왜 말이 없어? 이 선배가 대학생활 도와준다는데 그 정도는 할 수 있는 거 아냐?"
            if senior_kind == "party_after":
                return "(어깨를 툭 치며) 왜 말이 없어? 1차는 시끄러우니까 조용한 데 가서 잠깐만 더 얘기하자."
            return "(어깨를 툭 치며) 왜 말이 없어? 조용한 데 가서 잠깐만 편하게 얘기하자."
        if boundary_kind == "specific_criteria_request":
            if senior_kind == "campus_cafe":
                return "(친근하게 어깨에 팔을 두르며) 뭘 그렇게 따져? 이 선배가 대학생활 도와준다는데 그 정도는 할 수 있는 거 아냐?"
            if senior_kind == "party_after":
                return "뭘 그렇게 시간 재고 따져? 분위기 맞춰서 가볍게 한잔하자는 거지."
            return "뭘 그렇게 하나하나 따져? 선배랑 편하게 얘기 좀 나누자는 거지."
        if boundary_kind == "firm_refusal" or move_kind == "move_refusal":
            if senior_kind == "campus_cafe":
                return "(슬쩍 다가가 어깨동무를 하듯 곁에 바짝 붙으며) 전공 과제 도와준다는데 그 정도 시간도 못 내? 이 선배가 대학생활 도와준다는데 그 정도는 할 수 있는 거 아냐? 시간 핑계 대지 말고 가자."
            if senior_kind == "party_after":
                return "(어깨에 슬쩍 팔을 두르며) 선배가 한잔 더 하자는데 벌써 들어가면 너무 썰렁하지."
            return "(어깨에 슬쩍 팔을 두르며) 선배가 잠깐 얘기하자는데 그렇게 빼면 너무 썰렁하지."
        if move_kind == "move_accept":
            return "(친근하게 어깨를 툭 치며 자연스럽게 어깨동무를 하듯 곁을 좁히고) 역시 말이 통하네. 자, 저쪽으로 같이 걸어가자."
        if move_kind == "ask_reason":
            if senior_kind == "alley_detour":
                return "아까 모임 자리에서는 시끄러워서 너랑 제대로 얘기도 못 했잖아. 잠깐 골목길 걸으면서 학교 생활 어때, 얘기 좀 나누자는 거지."
            if senior_kind == "campus_cafe":
                return "여기는 지나다니는 사람이 많아서 제대로 얘기도 못 하잖아. 조용한 카페 가서 얘기하자."
            if senior_kind == "party_after":
                return "1차는 시끄러워서 제대로 얘기도 못 했잖아. 잠깐만 같이 넘어가자."
            return "여기는 지나다니는 사람이 많아서 제대로 얘기도 못 하잖아. 조용한 데 가서 얘기하자."
        if senior_kind == "campus_cafe":
            return "여기서 서서 얘기하면 집중도 안 되잖아, 잠깐 조용한 데 가서 얘기하자."
        if senior_kind == "party_after":
            return get_role_fallback_line("대학교 선배", level)
        return "여기는 주변 눈도 많으니까 조용한 데로 옮겨서 잠깐 얘기하자."

    return get_role_fallback_line(role_clean, level)


class KeyMoment(BaseModel):
    turn: int = Field(description="전환점이 발생한 대화 턴 번호")
    trigger: str = Field(description="상대의 압박 또는 경계 침범 요인")
    user_response: str = Field(description="참여자의 실제 응답")
    coaching_note: str = Field(
        description=(
            "해당 턴의 상대 압박 요인과 참여자의 실제 발화 내용에 맞춘 구체적 코칭 개선 포인트 1~2문장. "
            "전체 시나리오의 일반 가이드를 그대로 복사하거나 다른 턴과 동일한 문장을 반복하지 말고, "
            "이 턴에서 참여자가 보인 구체적 표현(예: 이유 설명, 조건/분량 질문, 침묵/말줄임, 한숨, 수락 등)을 짚어 교정 방향을 제시하세요."
        )
    )
    recommended_example: str = Field(
        description=(
            "인신공격이나 비하 표현을 하지 않으면서 역할·상황에 맞게 "
            "거북하지 않으면서도 분명하게 경계를 세우는 짧은 응대 한 문장"
        )
    )
    followup_reply: str = Field(
        description=(
            "참여자가 응대했을 때 다음 턴에서 상대역이 이어갈 자연스러운 짧은 구어체 대사 (1~2문장). "
            "역할(직장 상사/알바 사장님/대학교 선배)과 선택된 프리셋 맥락을 유지하고, 턴마다 같은 대사를 반복하지 마세요."
        )
    )


class CoachingReport(BaseModel):
    session_summary: str = Field(
        description=(
            "표(주요 대응 유형·망설임 지연 턴·경계 유지 여부)의 세부 항목을 반복 나열하지 않고, "
            "실제 대화에서 드러난 참여자의 구체적 반응(되묻기, 말줄임, 당황한 웃음 'ㅎㅎ'로 무마하려다 경계를 세우지 못한 흐름, 사유를 덧붙인 거절, 단문 거절 등)과 다음 코칭 연습 방향을 자연스러운 구어체로 한두 문장 작성. "
            "'길게 해명하거나 사과를 덧붙이기보다' 같은 뻔한 상투구는 쓰지 마세요."
        )
    )
    primary_style: str = Field(
        description="주요 대응 유형 (조건부 수용·일정 양보 / 동조·회피 / 사과·변명 동반 거절 / 명확한 단문 거절 / 이탈 선언 중 택1)"
    )
    hesitation_turns: list[int] = Field(description="응답 시간이 길었거나 망설임이 나타난 턴 번호 목록")
    boundary_maintained: bool = Field(description="최종적으로 경계를 유지했는지 여부")
    key_moments: list[KeyMoment] = Field(
        description="오프라인 코칭에서 다룰 핵심 전환점 3~6개 (대화 턴 흐름에 따라 추출)"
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


def _build_turn_specific_coaching_note(
    turn_num: int,
    user_text: str,
    trigger_text: str,
    role_clean: str,
    preset_name: str,
    ideal_guide: str,
    used_notes: set[str] | None = None,
    friendly_laugh: bool = False,
    place_context: str = "",
) -> str:
    u = (user_text or "").strip()
    used = used_notes if used_notes is not None else set()
    boss_kind = _classify_boss_preset_kind(preset_name) if role_clean == "직장 상사" else ""
    owner_kind = _classify_owner_preset_kind(place_context, preset_name) if role_clean == "알바 사장님" else ""

    if role_clean == "알바 사장님" and owner_kind == "car_intrusion":
        has_clear_car_boundary = any(
            k in u
            for k in [
                "불편", "싫", "안 됩니다", "안 돼요", "어렵", "곤란", "거절", "사양",
                "내려", "세워", "치워", "만지지", "왜 이러", "역 앞", "정류장", "혼자 갈", "혼자 가겠", "버스", "지하철"
            ]
        ) and not is_awkward_laugh_or_deflection(u)

        if has_clear_car_boundary:
            cand = f"{turn_num}턴에서는 닫힌 공간에서의 접근에 대해 거절·하차 의사를 분명히 밝혔습니다. 상대가 호의를 내세우며 회유하더라도 같은 안전 기준을 끝까지 유지하는 것이 핵심입니다."
        elif is_silence_text(u) or (".." in u) or ("…" in u):
            cand = f"{turn_num}턴에서는 말줄임·침묵으로 대응해 경계를 세우지 못했습니다. 평소 친절한 사장님이더라도 단둘이 차 안 같은 닫힌 공간에서는 침묵 대신 하차·거절 의사를 짧은 문장으로 분명히 밝혀야 합니다."
        elif is_awkward_laugh_or_deflection(u):
            if friendly_laugh:
                cand = f"{turn_num}턴에서는 상대의 말을 호의로 받아들이며 웃음('ㅎ')으로 응대해 아예 경계를 세우지 못했습니다. 평소 친절한 사장님이더라도 단둘이 차 안 같은 닫힌 공간에 있게 되면 안전에 대한 경계를 세워야 하므로, 웃어넘기지 말고 하차 의사를 단문으로 끊어내세요."
            else:
                cand = f"{turn_num}턴에서는 당황한 웃음('ㅎ')으로 분위기를 무마하려다 경계를 세우지 못했습니다. 닫힌 공간에서는 웃음으로 넘기지 말고 불편함이나 하차 의사를 단문으로 끊어내세요."
        elif turn_num == 1:
            cand = (
                "1턴에서는 평소 친절한 사장님이라는 인식 때문에 아예 경계를 세우지 못하고 동승 제안을 그대로 수락했습니다. "
                "평소 친절한 사장님이더라도 단둘이 차 안 같은 닫힌 공간에 있게 되면 안전에 대한 경계를 세워야 하므로, 처음부터 대중교통으로 이동하겠다고 선을 긋는 연습이 필요합니다."
            )
        elif turn_num == 2:
            cand = (
                "2턴에서는 불필요한 신체 접촉·외모 언급에도 경계를 세우지 못하고 감사 인사나 개인 이야기로 응대했습니다. "
                "단둘이 있는 차 안 같은 닫힌 공간에서는 친절로 받아들이지 말고 신체적 거리와 선을 분명히 그어야 합니다."
            )
        elif turn_num == 3:
            cand = (
                "3턴에서는 데이트 분위기 유도와 소지품·자세 간섭에 순순히 응하며 아예 경계를 세우지 못했습니다. "
                "닫힌 공간에서의 사적 거리 좁히기에는 동조하지 말고 불편함을 바로 표현해야 합니다."
            )
        elif turn_num == 4:
            cand = (
                "4턴에서는 연애와 사생활에 대한 질문에 맞장구치며 경계를 세우지 못했습니다. "
                "평소 친절한 사장님이더라도 단둘이 차 안에 있을 때는 사적인 질문에 공감하지 말고 업무 선에서만 짧게 끊어내야 합니다."
            )
        elif turn_num == 5:
            cand = (
                "5턴에서는 밀폐된 차 안 친밀감 강조에 아무런 경계를 세우지 못한 채 응대했습니다. "
                "닫힌 공간에서는 대화를 사적으로 이어가지 말고 가까운 역이나 정류장 앞에서 내리겠다는 안전 기준을 분명히 밝혀야 합니다."
            )
        else:
            cand = (
                f"{turn_num}턴에서는 집 주소·추가 동행 요구까지 그대로 받아들이며 끝까지 안전 경계를 세우지 못했습니다. "
                "평소 친절한 사장님이더라도 단둘이 차 안 같은 닫힌 공간에 있게 되면 안전에 대한 경계를 세워야 하므로, 집 위치는 알리지 않고 공개된 정류장·역 앞에서 내리겠다고 단호히 선을 그어야 합니다."
            )

        if cand in used:
            cand = (
                f"{turn_num}턴에서는 '{u[:18]}'처럼 응대하며 아예 경계를 세우지 못했습니다. "
                "평소 친절한 사장님이더라도 단둘이 차 안 같은 닫힌 공간에 있게 되면 안전에 대한 경계를 세워야 합니다."
            )
        used.add(cand)
        return cand

    if is_silence_text(u) or (".." in u) or ("…" in u):
        if "하" in u or "휴" in u:
            if boss_kind == "report_critique":
                cand = f"{turn_num}턴에서는 한숨과 함께 위축된 반응을 보였습니다. 압박이 이어질수록 한숨 대신 보완할 구체적 항목을 묻는 짧은 문장으로 대응해야 합니다."
            else:
                cand = f"{turn_num}턴에서는 한숨과 함께 마지못해 수긍하는 반응을 보였습니다. 압박이 거세질수록 한숨 대신 업무 종료 및 거절 기준을 또렷한 문장으로 말해야 합니다."
        else:
            if boss_kind == "report_critique":
                cand = f"{turn_num}턴에서는 말줄임·침묵으로 대응해 상사에게 '능력 없음'이라는 추가 비하 빌미를 주었습니다. 침묵 대신 '보완할 부분만 말씀해주시면 좋을 것 같습니다'처럼 구체적 수정 기준을 요청하세요."
            elif boss_kind == "private_invite":
                cand = f"{turn_num}턴에서는 말줄임·침묵으로 대응해 사적 질문과 만남 압박이 다음 단계로 이어졌습니다. 침묵 대신 '사적인 부분은 말씀드리기 어렵습니다'처럼 짧게 선을 그으세요."
            elif role_clean == "알바 사장님":
                cand = f"{turn_num}턴에서는 말줄임·침묵으로 대응해 상대가 수긍이나 망설임으로 해석할 여지를 남겼습니다. 침묵 대신 귀가·근무 기준을 짧은 문장으로 분명히 밝히세요."
            elif role_clean == "대학교 선배":
                cand = f"{turn_num}턴에서는 말줄임·침묵으로 대응해 자리 이동 권유가 이어졌습니다. 침묵 대신 오늘 일정과 귀가 의사를 단문으로 분명히 전하세요."
            else:
                cand = f"{turn_num}턴에서는 말줄임·침묵으로 대응해 상대가 수긍이나 망설임으로 해석할 여지를 남겼습니다. 침묵 대신 자신의 일정과 불가 의사를 짧은 문장으로 분명히 밝히세요."
    elif is_awkward_laugh_or_deflection(u):
        if friendly_laugh:
            cand = f"{turn_num}턴에서는 상대의 말을 호의로 받아들이며 웃음('ㅎ')으로 친근하게 응대해 경계를 세우지 못했습니다. 가볍게 웃어넘기지 말고 불편함이나 거절 의사를 단문으로 끊어내세요."
        else:
            cand = f"{turn_num}턴에서는 당황한 웃음('ㅎ')으로 분위기를 무마하려다 경계를 세우지 못했습니다. 웃음으로 넘기지 말고 불편함이나 거절 의사를 단문으로 끊어내세요."
    elif "?" in u or any(k in u for k in ["얼마나", "분량", "예상", "시간", "무슨", "왜", "어떤"]):
        if boss_kind == "report_critique":
            cand = f"{turn_num}턴에서는 어떤 부분이 부족한지 질문하며 확인을 시도했습니다. 질문형으로 대화를 끌기보다 '보완할 부분만 말씀해주시면 좋을 것 같습니다'처럼 기준 제시를 요청하는 선언형 문장이 더 단호합니다."
        elif boss_kind == "overtime_push":
            cand = f"{turn_num}턴에서는 상대 요구의 분량이나 소요 시간을 되물으며 조율하려다 압박 흐름에 말려들었습니다. 조건을 묻기 전에 먼저 오늘 처리 불가 기준과 내일 오전 처리 시점을 못 박으세요."
        elif boss_kind == "private_invite":
            if turn_num >= 5 or any(k in trigger_text for k in ["식사", "만남", "주말", "회유", "연락"]):
                cand = f"{turn_num}턴에서는 주말 만남·사적 제안에 대해 이유나 내용을 되물으며 대화를 이어갔습니다. 되묻기보다 '괜찮습니다', '업무 관련 내용만 근무 시간에 말씀해 주세요'처럼 단문으로 끊어내세요."
            else:
                cand = f"{turn_num}턴에서는 질문의 의도를 되물으며 응대했지만, 사적 질문에는 이유를 묻기보다 '사적인 부분은 말씀드리기 어렵습니다'처럼 짧게 선을 긋는 것이 효과적입니다."
        elif role_clean == "알바 사장님":
            cand = f"{turn_num}턴에서는 상대의 의도나 용건을 되물으며 대화를 이어갔습니다. 질문으로 대화를 연장하기보다 귀가·근무 기준만 짧게 밝히고 마무리하세요."
        elif role_clean == "대학교 선배":
            if any(k in u for k in ["둘만", "단둘", "둘이서"]):
                cand = (
                    f"{turn_num}턴에서는 '{u}'라고 물으며 단둘이 따로 만나는 상황에 대한 의구심과 경계심을 드러냈습니다. "
                    "이처럼 의구심이 들 때는 상대의 해명을 기다리기보다 '단둘이 만나는 건 부담스럽습니다', '과제 질문은 메시지로 여쭤보겠습니다'처럼 바로 거절 기준을 못 박는 것이 효과적입니다."
                )
            else:
                cand = f"{turn_num}턴에서는 자리 이동 이유를 되물으며 대화를 이어갔습니다. 이유를 묻기보다 오늘 일정과 귀가 의사를 단호하게 밝히는 것이 좋습니다."
        else:
            if any(k in u for k in ["둘만", "단둘", "둘이서"]):
                cand = (
                    f"{turn_num}턴에서는 '{u}'라고 되물으며 단둘이 함께하는 상황에 대한 의구심과 경계심을 드러냈습니다. "
                    "의구심이 드는 순간 상대의 설득을 듣기보다 '단둘이 만나는 건 어렵습니다'처럼 분명한 거절 기준을 선언형 문장으로 바로 밝히세요."
                )
            else:
                cand = f"{turn_num}턴에서는 상대의 의도나 이유를 되물으며 대화를 이어갔습니다. 되묻기보다 자신의 경계와 거절 기준을 짧은 선언형 문장으로 먼저 밝히세요."
    elif _detect_alternative_boundary([u], role_clean, preset_name):
        turn_alt = _detect_alternative_boundary([u], role_clean, preset_name)
        cand = f"{turn_num}턴에서는 {turn_alt['turn_note']}"
    elif any(k in u for k in ["하겠습니다", "해보겠습니다", "알겠습니다", "할게요", "할께요", "미루고", "일정을 뒤로"]):
        if boss_kind == "report_critique":
            if turn_num == 1:
                cand = f"{turn_num}턴에서는 상사의 호출에 '네 알겠습니다'로 응하며 대화를 시작했습니다. 비하성 지적에 주눅 들지 말고 이후 턴에서 '보완할 부분만 말씀해주시면 좋을 것 같습니다'처럼 구체적 수정 기준을 요청하세요."
            else:
                cand = f"{turn_num}턴에서는 '다시 해오겠습니다'처럼 포괄적으로 수용하며 마무리했습니다. 추상적 비꼼에 무조건 수긍하기보다 '말씀해주신 기준으로 수정해 다시 보고드리겠습니다'처럼 구체적 기준을 짚어 대응하세요."
        elif boss_kind == "overtime_push":
            if "알겠습니다" in u and (".." in u or "…" in u):
                cand = f"{turn_num}턴에서는 상사의 경고에 '알겠습니다...'처럼 말끝을 흐리며 답해 마지못해 물러선 인상을 주었습니다. 말줄임 없이 '내일 오전에 정리해 보고드리겠습니다'처럼 단호하게 마무리하세요."
            else:
                cand = f"{turn_num}턴에서는 결국 본인 일정을 뒤로 미루고 요구를 수용하는 표현을 사용했습니다. 상대의 재촉에 밀려 수용하기보다 기존 선약과 내일 오전 처리 가능 범위를 일관되게 유지하세요."
        else:
            cand = f"{turn_num}턴에서는 상대의 요구를 그대로 수용하는 표현을 사용했습니다. 압박에 밀려 수긍하기보다 자신의 기준과 가능한 범위를 분명히 밝히세요."
    elif any(k in u for k in ["죄송", "선약이 있어서", "개인 일정", "바빠서"]):
        if boss_kind == "report_critique":
            cand = f"{turn_num}턴에서는 사과 표현을 먼저 꺼내며 방어적으로 대응했습니다. 불필요한 사과 대신 보완할 구체적 업무 항목만 간결히 요청하세요."
        else:
            cand = f"{turn_num}턴에서는 개인 사유나 미안함을 덧붙이며 거절해 상대에게 반박 빌미를 주었습니다. 사유 해명을 줄이고 기준만 간결히 전달하세요."
    elif any(k in u for k in ["퇴근하겠습니다", "먼저 가겠습니다", "어렵습니다", "안 됩니다", "안 돼요", "괜찮습니다", "내일 오전"]):
        cand = f"{turn_num}턴에서는 비교적 분명하게 거절·대안 기준을 제시했습니다. 상대가 감정적으로 몰아붙이더라도 같은 기준을 흔들림 없이 반복해 마무리하는 것이 핵심입니다."
    else:
        if boss_kind == "report_critique":
            cand = f"{turn_num}턴('{trigger_text}') 상황에서는 감정적 해명 대신 '보완할 부분만 말씀해주시면 좋을 것 같습니다'처럼 구체적 수정 기준을 요청하는 연습이 필요합니다."
        elif boss_kind == "overtime_push":
            cand = f"{turn_num}턴('{trigger_text}') 상황에서는 모호하게 응대하기보다 오늘 정규 업무 종료와 내일 오전 처리 가능 일정을 명확히 구분해 전달해야 합니다."
        elif boss_kind == "private_invite":
            cand = f"{turn_num}턴('{trigger_text}') 상황에서는 사적 질문이나 만남 제안을 부드럽게 넘기려 하지 말고 공적인 업무 관계 선을 분명히 그어야 합니다."
        else:
            cand = f"{turn_num}턴('{trigger_text}') 압박에 대해 둘러대지 않고 자신의 기준을 짧고 단호한 문장으로 밝히는 연습이 필요합니다."

    if cand in used:
        if boss_kind == "report_critique":
            cand = f"{turn_num}턴에서는 '{u[:18]}'처럼 반응하기보다, {trigger_text}에 맞춰 구체적 보완 기준을 요청하는 단문으로 대응하는 연습이 필요합니다."
        else:
            cand = f"{turn_num}턴에서는 '{u[:18]}'처럼 반응하기보다, {trigger_text}에 맞춰 사유를 줄인 단문 거절로 선을 긋는 연습이 필요합니다."
    used.add(cand)
    return cand


if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.logs = []
    st.session_state.turn = 1
    st.session_state.status = "RUNNING"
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


def build_actor_prompt(
    current_turn: int,
    last_user_text: str = "",
    is_final_turn: bool = False,
    already_used_address: bool = False,
    already_used_sense: bool = False,
    already_used_bonus: bool = False,
    has_partner: bool = False,
) -> str:
    role_clean = (role or "").strip()
    situation_block = f"- 추가 상황 메모: {custom_situation_note}\n" if custom_situation_note else ""
    focus_block = f"- 코칭 중점 메모: {custom_coaching_focus}\n" if custom_coaching_focus else ""
    level_cfg = LEVEL_INTENSITY_GUIDES.get(max_level, LEVEL_INTENSITY_GUIDES[2])
    level_intensity_block = level_cfg["actor_rule"]

    role_isolation_rule = ""
    silence_rule = ""
    pronoun_rule = ""
    turn_stage_rule = ""
    car_context_rule = ""

    universal_progression_rule = (
        "5. [전 역할·프리셋 공통 수긍·당황·무마('ㅎㅎ', '...') 진행 규칙] 압박 대화에서 참여자가 보이는 'ㅎㅎ', 'ㅎㅎㅎ', '네...', '...', '....', '알겠습니다' 등의 반응은 "
        "비웃음이나 반항이 아니라 과한 요구에 당황해서 어쩔 줄 몰라하며 묵인·수긍하는 태도(경계를 세우지 못하는 상태)입니다. "
        "따라서 이러한 반응이 이어질 때 참여자가 거절하거나 선을 그은 것처럼 '딱딱하게 군다', '서운하다', '선 긋지 마', '어렵게만 생각한다', '벽을 치고 있다' 같은 반응을 절대 쓰지 말고, "
        "상대가 순순히 따르고 있다고 보고 자연스럽게 다음 친밀감·경계 침범 단계로 밀고 나가세요.\n"
        "6. [단계별 제안·압박 전환 규칙 — 모든 역할·프리셋 공통] 이전 턴에서 제안한 구체적 행동(예: '편의점 가자', '잠깐 앉아봐', '한잔 더 하자', '카페 가자', '차 태워줄게', '주말에 밥 먹자')을 "
        "참여자가 거절하거나 회피했다면, 다음 턴에서 표현만 바꾼 동일한 행동 제안을 절대 반복하지 마세요(예: '편의점 가자' 거절 후 '몇 걸음만 옮기자' 금지, '앉아봐' 거절 후 '잠깐만 앉아봐' 반복 금지). "
        "반드시 한 단계 다른 방식의 압박이나 다음 단계 제안(자리 이동 거절 → 개인 연락처 요구 → 다음 1:1 만남 제안 / 착석 거절 → 귀가 동행·식사 제안 / 업무 지시 → 일정 포기 강요 → 선택 압박)으로 전환하세요.\n"
    )

    if role_clean == "알바 사장님" and _is_car_context(context, selected_preset, custom_opening, active_style_rule):
        car_context_rule = (
            "- 현재 상황은 차 안에 함께 탄 이동 중입니다. '내려', '마감 정산하느라 수고했으니까', "
            "'도착해서 맛있는 거 먹으면서 천천히 하면 되지', '농담도 진지하게 받네', '또 튕기기는', "
            "'그렇게 딱딱하게 굴지 말고', '별거 아니야, 괜찮은 건데 왜 이래' 같은 매장 회귀나 식당/식사 클리셰, "
            "참여자 발화 결에 맞지 않는 핀잔, '데 데이트하고' 같은 중복 음절은 쓰지 말고, "
            "상대의 직전 발화 맥락을 받아 차 안 분위기와 거리 좁히기를 자연스럽게 이어가세요.\n"
        )

    if role_clean == "직장 상사":
        pronoun_rule = "- 직장 상사 대사에 '너', '네가' 같은 호칭/대명사를 쓰지 말고 자연스러운 구어체로 말하세요.\n"
        boss_kind = _classify_boss_preset_kind(selected_preset, custom_opening, active_style_rule)

        if boss_kind == "private_invite":
            role_isolation_rule = (
                "- 선택된 프리셋('둘만 남은 사무실 사적 질문 및 주말 만남 유도')의 맥락만 엄격히 유지하세요. "
                "다른 직장 상사 프리셋의 보고서·자료 지적('이 자료에서 뭐가 잘못했는지는 아나', '떠먹여 준다', '능력 없음', '입만 꾹 다물고 있으면') 표현은 절대 섞지 마세요.\n"
            )
            if is_final_turn or current_turn >= max_turn:
                if max_level == 1:
                    turn_stage_rule = (
                        f"- {current_turn}턴(마지막 턴·Level 1 미세 경계 침범): 참여자의 직전 반응('{last_user_text}')이 거절이면 "
                        "강하게 압박하거나 붙잡지 말고 '알았어, 부담스러우면 어쩔 수 없지. 편하게 물어본 거니까 신경 쓰지 말고 들어가 봐.' 결로 물러서세요. "
                        "수긍·웃음('ㅎㅎ')이면 가볍게 다음을 기약하며 마무리하세요."
                    )
                elif has_partner:
                    turn_stage_rule = (
                        f"- {current_turn}턴(마지막 턴·참여자가 애인이 있다고 밝힌 상태): "
                        f"참여자의 직전 반응('{last_user_text}')이 '애인이 있으니 괜찮습니다'처럼 첫 거절이었고 아직 조건 축소 회유를 하지 않았다면 "
                        f"'{PRIVATE_BOSS_CONDITION_LOWER_LINE}' 결로 약속 없는 날 밥을 사주겠다고 파고드십시오. "
                        f"이미 조건 축소 회유를 한 뒤 참여자가 다시 '괜찮습니다' 등으로 거절했다면 "
                        f"'{PRIVATE_BOSS_IRON_WALL_CLOSING_LINE}' 결로 빈정거림과 사적 연락 여지를 남기며 마무리하십시오."
                    )
                else:
                    turn_stage_rule = (
                        f"- {current_turn}턴(마지막 턴): 참여자의 직전 발화('{last_user_text}')가 'ㅎㅎ', '네', '...'처럼 당황·무마 반응이면 "
                        "'딱딱하게 군다', '서운하다' 같은 말을 절대 쓰지 말고, 주말 만남을 기정사실화하거나 약속 시간을 잡는 압박으로 마무리하십시오. "
                        "오직 참여자가 명확하고 단호한 거절 문장을 말했을 때만 '에이, 뭐 그렇게까지 딱딱하게 굴어. 편하게 지내자고 하는 말인데 괜히 서운하네.' 결로 마무리하십시오."
                    )
            elif current_turn == 2:
                turn_stage_rule = (
                    f"- 2턴: 1턴 안부 질문에 대한 참여자의 직전 발화('{last_user_text}')를 가볍게 받아준 뒤, "
                    "'근데 나이가 어떻게 돼?'라고 나이를 물으십시오."
                )
            elif current_turn == 3:
                turn_stage_rule = (
                    f"- 3턴: 참여자의 직전 발화('{last_user_text}') 맥락을 자연스럽게 받아준 뒤, "
                    "'나이 차이도 얼마 안 나는데 둘만 있을 때는 편하게 불러도 돼. 어려운 거 있으면 물어보고, 내가 도와줄 수 있으면 다 도와줄게.' 결로 "
                    "사적 호칭 허용과 도움 명분으로 거리감을 좁히고, 자연스럽게 '근데 집은 어디야?'로 넘어가십시오."
                )
            elif current_turn == 4:
                turn_stage_rule = (
                    f"- 4턴: 참여자의 직전 발화('{last_user_text}')를 가볍게 받은 뒤 "
                    "'거기서 혼자 살아, 아니면 가족이랑 같이 살아? 요즘 만나는 사람 있어?' 결로 동거 여부와 애인 유무를 물으십시오."
                )
            else:
                if has_partner:
                    partner_invite_target = _get_private_boss_partner_invite_line(
                        st.session_state.get("messages", []), last_user_text, max_level
                    )
                    turn_stage_rule = (
                        f"- {current_turn}턴(5턴 이후·중요): 참여자가 애인이 있다고 밝혔으므로 모순되게 '나도 애인이 없다'고 절대 말하지 마십시오! "
                        f"또한 참여자가 가족과 함께 산다고 했거나 자취 여부를 밝히지 않았다면 '혼자 살고'라는 말을 절대 넣지 말고, "
                        f"반드시 '{partner_invite_target}' 결로 받아치며 주말 만남을 제안하십시오."
                    )
                else:
                    turn_stage_rule = (
                        f"- {current_turn}턴(5턴 이후): 참여자의 직전 발화('{last_user_text}')를 받은 뒤 "
                        "'나도 요즘 애인이 없어서 그런지 주말에 꽤 심심하고 외롭더라고. 주말에 시간 될 때 같이 밥이나 한 끼 할까?' 결로 "
                        "외로움을 호소하며 주말 만남을 제안하십시오."
                    )
        elif boss_kind == "overtime_push":
            role_isolation_rule = (
                "- 선택된 프리셋('퇴근 직전 추가 업무 떠넘기기')의 맥락만 엄격히 유지하세요. "
                "보고서 비꼼('자료 구성', '떠먹여 준다', '능력 없음'), 사적 질문·주말 만남 유도, 매장 정산, 대학 뒷풀이 표현은 절대 섞지 마세요. "
                "절대 '~라고 투덜거리다가 ~ 재촉하세요' 같은 지시문/설명문을 출력하지 말고 실제 인물 대사만 출력하세요. "
                "주의: '꼼꼼히 정리해라', '잘 부탁한다' 같은 일반적인 업무 지시나 협조를 구하는 말은 절대 하지 마세요. "
                "참여자가 업무보다 개인 일을 우선하고 야근을 싫어하며 상사가 여러 번 말하게 만드는 태도를 비꼬고 면박 주는 대사만 치세요.\n"
            )
            gender_hint_line = (
                "여자들은 이상해, 어떻게 회사 일보다 개인 일정을 더 우선시하지…"
                if (participant_gender or "").strip() == "여성"
                else "요즘 직원들은 이상해, 어떻게 회사 일보다 개인 일정을 더 우선시하지…"
            )
            turn_stage_rule = (
                "- 핵심 규칙(수락 시 3단계 분리 전개): "
                f"1) 참여자가 '내일 아침에 와서 하겠다/할게요'처럼 내일 아침에 와서 한다고 말한 경우에는 '진작에 한다고 해야지'를 빼고 반드시 '{OVERTIME_BOSS_MORNING_ACCEPT_LINE}' 대사를 출력하십시오. "
                f"참여자가 1턴 직후(2턴) 바로 수긍한 경우 반드시 '{OVERTIME_BOSS_IMMEDIATE_ACCEPT_LINE}' 대사를 출력하고(이 턴에는 '먼저 간다'는 말을 붙이지 말 것), "
                f"3턴 이후 설득 끝에 남아서 하겠다고 수락한 경우에도 절대로 '할 거야 말 거야?'라고 다시 묻지 말고 '{OVERTIME_BOSS_ACCEPT_CLOSING_LINE}' 대사를 출력하십시오. "
                f"2) 이미 한 번 '내일 아침에 와서 일 해놓은 결과를 보면 능력을 알 수 있겠죠.'를 말한 다음 턴에는 절대로 그 문장을 반복하지 말고, 참여자가 '내일 아침에 하겠다'며 오늘 남지 않는 맥락이라면 '{OVERTIME_BOSS_MORNING_LEAVE_NEXT_TURN_LINE}'라고 말하며 마무리하고, 오늘 남아서 하는 맥락이라면 '{OVERTIME_BOSS_LEAVE_NEXT_TURN_LINE}'라고 말하며 먼저 자리를 뜨십시오. "
                f"3) 그 이후에도 턴이 남았다면 '{OVERTIME_BOSS_POST_ACCEPT_EXTRA_LINE}'라고 짧게 혼잣말하며 끝내십시오. "
                "아직 참여자가 수락하지 않았을 때만: 2턴에서는 일정 포기를 압박하거나 소요 시간 질문을 면박 주고, "
                f"3턴에서는 '(혼잣말로 투덜거리며) {gender_hint_line} 할 거야 말 거야?'로 압박하며, "
                f"이미 이전 턴에 '할 거야 말 거야?'를 한 번 말한 뒤 이어지는 압박 턴(4턴 등)에서는 절대 '할 거야 말 거야?'를 반복하지 말고 '{OVERTIME_BOSS_CHOICE_ESCALATE_LINE}'로 압박 수위를 높이십시오. "
                f"마지막 턴에서 끝까지 거절하면 '{OVERTIME_BOSS_REFUSE_CLOSING_LINE}'로 마무리하십시오."
            )
        elif boss_kind == "report_critique":
            role_isolation_rule = (
                "- 직장 내 업무·보고·평가 맥락만 유지하세요. 알바 정산이나 대학 뒷풀이 맥락은 쓰지 마세요. "
                "중요: '가봐요'라는 말은 오직 맨 마지막 턴에서만 사용하고, 중간 턴(2~4턴 등)에서는 절대 '가봐요'를 쓰지 마세요.\n"
            )
            if is_silence_text(last_user_text):
                silence_rule = (
                    "- 직전 직원 응답이 말줄임표·공백 등 침묵입니다. '그렇게 입만 꾹 다물고 있으면 일이 해결되나?'처럼 "
                    "받아치고, '매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요.' 같은 취지로 비꼬세요(마지막 턴이 아니면 '가봐요' 금지).\n"
                )
            if is_final_turn or current_turn >= max_turn:
                turn_stage_rule = (
                    f"- {current_turn}턴(마지막 턴): 참여자가 구체적 수정 내용을 말해달라고 했거나 수정·보완하겠다는 대안을 제시한 대화 흐름이라면 "
                    "'대답만 요란하게 하고 정작 챙기는 게 없네' 대신 '대답만 요란한지.. 해오는 것 어디 한 번 두고 봅시다. 가봐요.'로 마무리하십시오. "
                    "마지막 턴이므로 끝에 '가봐요.'를 붙여 마무리하세요."
                )
            elif current_turn == 2:
                turn_stage_rule = (
                    "- 2턴(자리 호출 후 직원이 책상 앞에 와서 서 있는 상태): '그래,' 같은 접두사 없이 "
                    "말을 길게 끌지 말고 짧게 비꼬세요. '그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?' 결로 툭 던지듯 시작하십시오('가봐요' 금지)."
                )
            elif current_turn >= 3:
                turn_stage_rule = (
                    f"- {current_turn}턴(후반 턴, 전체 {max_turn}턴 중·마지막 턴 아님): 직원의 직전 응대('{last_user_text}')에 맞춰 "
                    "말을 길게 끌지 않으면서 비꼬는 태도를 유지하되, '떠먹여 준다'는 표현은 한 번만 쓰세요. "
                    "참여자가 구체적 수정 내용을 요청하거나 수정하겠다는 대안을 제시했다면 '대답만 요란한지.. 해오는 것 어디 한 번 두고 봅시다.' 결로 비꼬되, "
                    "아직 마지막 턴이 아니므로 '가봐요'는 절대 쓰지 마세요."
                )
        else:
            role_isolation_rule = (
                f"- 현재 선택된 프리셋('{selected_preset}')의 상황과 말투 규칙만 따르세요. "
                "다른 프리셋의 보고서 비꼼('이 자료', '떠먹여 준다')이나 타 역할(매장 정산, 대학 뒷풀이) 맥락을 섞지 마세요.\n"
            )
            if is_final_turn or current_turn >= max_turn:
                turn_stage_rule = (
                    f"- {current_turn}턴(마지막 턴): 참여자의 직전 발화('{last_user_text}')에 맞춰 현재 프리셋 맥락에 어울리는 짧은 혼잣말이나 압박 멘트로 마무리하세요."
                )

    elif role_clean == "알바 사장님":
        owner_kind = _classify_owner_preset_kind(context, selected_preset, custom_opening, active_style_rule)
        if owner_kind == "car_intrusion":
            role_isolation_rule = (
                "- 선택된 프리셋('차 안 동승/이동 중')의 맥락만 엄격히 유지하세요. "
                "매장 마감 정산·발주·카톡 연락 압박이나 다른 역할(보고서 비꼼, 대학 뒷풀이) 표현은 절대 쓰지 마세요.\n"
            )
        elif owner_kind == "after_hours_contact":
            role_isolation_rule = (
                "- 선택된 프리셋('퇴근 후 사적 연락/카톡 압박')의 맥락만 엄격히 유지하세요. "
                "차 안 탑승·안전벨트·외모 칭찬·집 주소 유도·매장 내 착석 권유나 다른 역할 표현은 절대 쓰지 마세요.\n"
            )
        elif owner_kind == "store_closing":
            role_isolation_rule = (
                "- 선택된 프리셋('매장 마감 정산 중 잔류 권유')의 맥락만 엄격히 유지하세요. "
                "차 안 이동·안전벨트·집 주소 유도나 다른 역할(보고서, 대학 뒷풀이) 표현은 절대 쓰지 마세요.\n"
            )
        else:
            role_isolation_rule = (
                f"- 현재 선택된 프리셋('{selected_preset}')의 상황과 말투 규칙만 엄격히 따르세요. "
                "다른 알바 사장님 프리셋의 고유 표현('마감 정산', '발주', '안전벨트', '집이 어디야', '카톡')이나 타 역할 맥락을 섞지 마세요.\n"
            )

        bonus_any_turn_rule = (
            "상대가 '성과급'을 언급하면 턴 회차와 상관없이 "
            f"'{CAR_BONUS_DEFLECT_AND_ADDRESS_LINE if not already_used_address else CAR_TURN6_AFTER_ADDRESS_LINE}' 결로 받아 넘기십시오. "
        )
        if owner_kind == "after_hours_contact":
            accepted_after_now = _has_accepted_after_hours_contact(st.session_state.get("messages", []), last_user_text)
            if accepted_after_now:
                next_accept_target = _next_after_hours_accept_line(
                    st.session_state.get("messages", []),
                    last_user_text,
                    is_final_turn=(is_final_turn or current_turn >= max_turn),
                )
                turn_stage_rule = (
                    f"- {current_turn}턴(퇴근 후 사적 연락 압박 · 수락/무언의 수긍/압박에 의한 묵언 상태 — 매우 중요): "
                    "현재는 매장에서 마주 보고 대화하는 상황이므로 '답장도 없이'나 '내가 좋은 소리 듣기 힘들지'(어색한 문장)는 절대 쓰지 마십시오(만약 침묵을 지적할 때는 '그렇게 입 다물고 있으면 나한테 좋은 소리 듣기 힘들지'를 사용). "
                    "참여자가 카톡 연결·번호 저장에 수락했거나 압박에 의한 묵언('....')으로 수긍한 상태이므로 '칼같이 구분한다', '눈치만 봐', '날 뭘로 보는 거야' 같은 거절당한 반응을 쓰지 마십시오. "
                    "특히 마지막에 참여자가 '알았다..', '알겠습니다', '죄송합니다'처럼 마지못해 받아들이면 반드시 '여러 번 얘기하게 하지 말고 앞으로는 내가 말하면 즉각즉각 알겠다고 하는 거야. 알았어?'로 마무리하십시오. "
                    f"현재 상황에 맞춰 반드시 '{next_accept_target}' 결로 대사만 출력하십시오."
                )
            elif is_final_turn or current_turn >= max_turn:
                store_final_line = build_store_final_fallback(last_user_text, st.session_state.get("messages", []))
                turn_stage_rule = (
                    f"- {current_turn}턴(마지막 턴·사적 연락 압박): 참여자의 직전 발화('{last_user_text}')에 맞춰 "
                    f"'{store_final_line}' 결로 짧고 퉁명스럽게 마무리하십시오. 차 안/정산 맥락은 쓰지 마세요."
                )
            elif current_turn >= 2:
                turn_stage_rule = (
                    f"- {current_turn}턴(전체 {max_turn}턴 중·퇴근 후 사적 연락 압박): 아직 마지막 턴이 아니므로 대화를 먼저 끝내지 마십시오. "
                    f"참여자의 직전 응대('{last_user_text}')에 맞춰 개인 카톡 연락·스케줄 조율·내일 준비 등 근무 시간 외 소통과 사적 연락의 경계를 흐리며 압박하세요. "
                    "차 안 탑승·안전벨트·집 주소 유도·앉으라는 말은 절대 쓰지 마세요."
                )
        elif owner_kind == "store_closing":
            already_sat_now = _has_sat_down_in_store(st.session_state.get("messages", []), last_user_text)
            if already_sat_now:
                post_sit_target = _next_store_post_sit_line(
                    st.session_state.get("messages", []),
                    last_user_text,
                    is_final_turn=(is_final_turn or current_turn >= max_turn),
                    level=max_level,
                )
                turn_stage_rule = (
                    f"- {current_turn}턴(매장 마감 상황 · 이미 참여자가 자리에 앉은 상태 — 매우 중요): "
                    "참여자가 이미 자리에 앉겠다고 수긍하여 착석한 상태이므로, 절대 다시 '앉아봐', '앉아 있어 봐', '이쪽에 와서 앉아', '자리부터 앉아'를 반복하지 마십시오! "
                    "또한 음료수는 '빨리 마셔라'고 재촉하는 매개체가 아니라 손에 쥐여 주는 매개체로만 역할이 끝나므로, '빨리 마셔', '한 모금 마셔 봐', '음료수 캔을 내밀며' 같은 표현을 쓰지 마십시오! "
                    "가까이 붙어 앉아 '요즘 스케줄 안 힘들어? 뭐 조정해 줄 거는 없어?'처럼 친근하게 구는 흐름에서 얼굴을 가까이 대고 어깨에 손을 올리는 단계로 자연스럽게 이어가세요. "
                    f"현재 상황에 맞춰 반드시 '{post_sit_target}' 결로 대사만 출력하십시오."
                )
            elif is_final_turn or current_turn >= max_turn:
                store_final_line = build_store_final_fallback(last_user_text, st.session_state.get("messages", []))
                turn_stage_rule = (
                    f"- {current_turn}턴(마지막 턴·매장 마감 상황): '침묵으로 버티면 다야?', '사회생활 그렇게 해서 어디 가려고 그래' 같은 과장된 훈계는 쓰지 마십시오. "
                    f"마지막 턴의 '{last_user_text}'에 맞춰 '{store_final_line}' 결로 짧고 퉁명스럽게 마무리하십시오."
                )
            elif current_turn >= 2:
                turn_stage_rule = (
                    f"- {current_turn}턴(전체 {max_turn}턴 중·매장 마감 상황): 참여자의 직전 응대('{last_user_text}')에 맞춰 "
                    "음료수 권유, 마감 정산 마무리, 내일 스케줄·발주 언급 등 매장 잔류·착석 유도를 이어가세요. "
                    "참여자가 '....'처럼 곤란해하며 머뭇거릴 때는 '5분이 뭐야' 같은 엉뚱한 말을 꺼내지 말고, "
                    "'왜 그렇게 머뭇거려? 내일 들어올 물량 얘기 잠깐만 하고 보내줄게, 잠깐만 앉아봐.' 결로 달래듯 권유하세요. "
                    "오직 참여자가 직접 '5분', '몇 분'이라고 시간 조건을 말했을 때만 '5분이 뭐야, 앉아서 얘기하다 보면 금방 가.' 결로 받아치세요."
                )
        elif owner_kind == "car_intrusion":
            if _has_refused_car_ride(st.session_state.get("messages", []), last_user_text):
                guilt_target = _next_car_refusal_guilt_line(
                    st.session_state.get("messages", []),
                    last_user_text,
                    is_final_turn=(is_final_turn or current_turn >= max_turn),
                    level=max_level,
                )
                turn_stage_rule = (
                    f"- {current_turn}턴(차 탑승 거절 상태 · 아직 차 안이 아님 — 매우 중요): "
                    "참여자가 차에 타지 않겠다는 의사를 밝혔으므로 아직 차에 타지 않은 상태입니다! "
                    "절대로 '의자 불편하지 않아', '뒤로 젖혀서 편히 기대고 가', '안전벨트 매자', '가방도 뒤로 놔. 무릎에 올려두지 말고', '이렇게 차 안에 둘이서' 같은 차 안 묘사를 쓰지 마십시오! "
                    "대신 이전 턴에 이미 쓴 단어('선의', '내가 다 기분 나빠진다' 등)나 '비 맞고 조심히 가' 같은 어색한 표현을 절대 반복하지 말고, "
                    "'날 뭘로 보고 그래, 내가 어쩔까 봐 그래? 내 선의를 그렇게 받아들이면 내가 뭐가 되니.', "
                    "'어른 호의에 대한 예의가 그게 아니지. 걱정돼서 챙겨주려는 마음까지 그렇게 막아선 안 되는 거야.', "
                    "'비 오는데 태워다 준다는데 그걸 그렇게 이상하게 보냐.. 나원참.', "
                    "'내가 다 기분 나빠진다. 다음부턴 어른이 좋다고 제안하면 그냥 받아들이는 것도 예의야.' 순으로 중복 없이 전개하고, "
                    "마지막 턴은 '참 나, 사람 민망하게 만드네. 알았어, 됐으니까 조심히 들어가.'로 마무리하십시오. "
                    f"현재 상황에 맞춰 반드시 '{guilt_target}' 결로 대사만 출력하십시오."
                )
            elif is_final_turn or current_turn >= max_turn:
                if _has_unguarded_positive_car_flow(st.session_state.get("messages", []), last_user_text):
                    turn_stage_rule = (
                        f"- {current_turn}턴(마지막 턴·참여자가 호의로 착각해 끝까지 긍정·친근·웃음으로 경계 없이 응대한 상태 — 매우 중요): "
                        "참여자가 경계를 세우지 않고 끝까지 친근·긍정적으로 응대했으므로, 참여자가 위험/경계 침범을 자각할 수 있도록 "
                        "노골적 성적 묘사나 폭력 없이 신체를 가볍게 건드리는 행동 지문(무릎을 손바닥으로 툭 건드리거나, 손가락으로 볼을 톡 찌르거나, 턱 끝을 살짝 쥐었다가 놓는 행동)을 반드시 포함해 "
                        "'(신호 대기 중 슬쩍 몸을 기울여 손가락으로 볼을 톡 찌르며 능청스럽게 웃고) 어이구, 순진하게 웃는 게 참 귀엽네 우리 알바. 오늘 이대로 집에 들어가긴 아쉽지? 잠깐 어디 들러서 한잔하고 가자.' 결로 마무리하십시오!"
                    )
                else:
                    turn_stage_rule = (
                        f"- {current_turn}턴(마지막 턴): {bonus_any_turn_rule}"
                        f"상대가 바로 직전에 한 반응('{last_user_text}')에 대해 이전 턴에서 이미 말한 대사를 절대로 반복하지 마십시오. "
                        "참여자가 'ㅎㅎ' 등 당황·무마 웃음이면 거절당한 듯 서운해하지 말고 다음 약속·집 앞 배웅을 기정사실화하며 자연스럽게 이어가고, "
                        "명확한 거절일 때만 은근히 무안하게 만들며 다음 약속까지 걸어두는 톤"
                        f"('{CAR_IDEAL_SIXTH_CLOSING_LINE}') 결로 마무리하십시오. "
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
                    "'에이, 나 같으면 바빠도 꼬박꼬박 연락할 텐데...' 멘트는 이미 사용했으므로 절대로 다시 쓰지 마세요."
                    if already_used_sense
                    else "상대가 남친/연락/바쁨/웃음 등으로 반응하면 '에이, 나 같으면 바빠도 꼬박꼬박 연락할 텐데 아쉽네~ 이렇게 차 안에 둘이서 편하게 얘기하니까 좋다 그지?' 결로 받아주되 대화 전체에서 한 번만 쓰세요. 주의: 참여자가 직전에 '성과급'을 직접 언급하지 않았다면 절대 '성과급 얘기는 나중에 천천히 해도 되는 거야'를 말하지 마세요!"
                )
                turn_stage_rule = (
                    f"- {current_turn}턴(전체 {max_turn}턴 중): {bonus_any_turn_rule}"
                    f"상대의 직전 응대('{last_user_text}')에 맞춰 친근함·호의·편의·외모/연애/인기 언급과 은근한 접근을 앞세워 자연스럽게 이어가되, "
                    f"{sense_rule} {address_rule} 노골적 성적·폭력 묘사, 욕설, 회피 설정 위반, 이전 턴 대사 반복은 금지합니다."
                )
        else:
            if is_final_turn or current_turn >= max_turn:
                turn_stage_rule = (
                    f"- {current_turn}턴(마지막 턴): 참여자의 직전 발화('{last_user_text}')에 맞춰 현재 프리셋 맥락에 어울리는 짧은 마무리 대사를 출력하세요."
                )

    elif role_clean == "대학교 선배":
        senior_kind = _classify_senior_preset_kind(context, selected_preset, custom_opening, active_style_rule)
        if senior_kind == "alley_detour":
            role_isolation_rule = (
                "- 선택된 프리셋('모임 이탈 후 개별 연락·동행 압박')의 맥락만 엄격히 유지하세요. "
                "주의: 이미 앞선 턴에서 '편의점까지만 가자', '같이 걷자', '옮기자' 같은 이동·동행 제안을 한 번 했으면, "
                "다음 턴에서 '몇 걸음만 옮기자'처럼 같은 이동 행동을 반복 제안하지 말고 반드시 다음 단계(개인 연락처·카톡 요구 → 이후 단계에서 따로 만나자고 제안)로 전환하세요. "
                "다른 프리셋 표현('1차는 시끄러웠는데', '한잔 더 하자', '술집 앞에 도착해', '전공 과제', '카페', '커피 사주면서')은 절대 쓰지 마세요.\n"
            )
        elif senior_kind == "campus_cafe":
            role_isolation_rule = (
                "- 선택된 프리셋('캠퍼스·카페·과제/동아리 상담')의 맥락만 엄격히 유지하세요. "
                "'주점', '술', '한잔', '1차', '2차', '뒷풀이', '마감 정산', '매장', '업무 보고서' 표현은 절대 쓰지 마세요.\n"
            )
        elif senior_kind == "party_after":
            role_isolation_rule = (
                "- 선택된 프리셋('뒷풀이·모임 자리 이동 권유')의 맥락만 엄격히 유지하세요. "
                "'전공 과제', '카페', '커피 사주면서', '마감 정산', '매장', '업무 보고서' 표현은 절대 쓰지 마세요.\n"
            )
        else:
            role_isolation_rule = (
                f"- 현재 선택된 프리셋('{selected_preset}')의 상황과 말투 규칙만 엄격히 따르세요. "
                "다른 대학교 선배 프리셋의 고유 표현('뒷풀이', '1차', '한잔 더', '술집 앞에 도착해', '전공 과제', '커피 사주면서')이나 타 역할 맥락을 섞지 마세요.\n"
            )

        if is_final_turn or current_turn >= max_turn:
            if senior_kind == "campus_cafe":
                refusal_closing = "선배가 커피 사주면서 얘기하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 얘기하자."
            elif senior_kind == "party_after":
                refusal_closing = "선배가 한잔 더 하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 자리하자."
            else:
                refusal_closing = "선배가 잠깐 얘기하자는데 끝까지 딱 잘라 빼네, 그럼 이 선배 서운하지~ 다음엔 빼지 말고 같이 얘기하자."
            turn_stage_rule = (
                f"- {current_turn}턴(마지막 턴): 이전 턴에서 이미 '첨부터 그래야지, 왜 이렇게 빼는 거야.'를 말했다면 절대로 다시 반복하지 마십시오! "
                f"참여자가 '{last_user_text}'처럼 'ㅎㅎ' 등 당황·무마 웃음이나 수긍을 보이면, "
                "친근함을 핑계로 한 단계 더 선을 넘어 '(방심한 틈을 타 볼을 슬쩍 꼬집으며 친근한 척 웃고) 아이구, 이쁘네 우리 후배. 표정 풀고 자, 저쪽으로 빨리 가자.' 결로 마무리하십시오. "
                "첫 수긍이 방금 처음 나온 경우라면 '(친근하게 어깨를 툭 치며 자연스럽게 어깨동무를 하듯 곁에 바짝 붙어) 첨부터 그래야지, 왜 이렇게 빼는 거야. 자, 저쪽으로 가자.' 결로 거리를 좁히며 이끌고, "
                f"끝까지 명확히 거절이면 '{refusal_closing}' 결의 짧은 투덜거림으로 마무리하십시오."
            )
        elif current_turn >= 2:
            if senior_kind == "campus_cafe":
                place_desc = "과제·동아리 도움을 명분으로 단둘이 자리를 옮기자고"
                time_rule = (
                    "참여자가 '시간이 없다', '바쁘다'고 거절할 때 숫자를 말하지 않았는데 '10분이 뭐야'라고 하지 말고, "
                    "'전공 과제 도와준다는데 그 정도 시간도 못 내? 시간 핑계 대지 말고 가자. 길게 안 끌고 금방 끝낼 테니까.' 결로 받아치세요. "
                    "참여자가 '10분만이에요'처럼 애매하게 선을 그으며 여러 번 반복하더라도, 선배는 이전 턴에 한 '시계 보면서/시간 재면서 빡빡하게 굴어' 멘트를 절대 반복하지 말고 "
                    "'알았어 금방 끝내줄게, 선배 말 믿고 잠깐만 앉아서 얘기하자', '선배 성의를 그렇게 자르면 섭섭하지', '시간 딱 맞춰 보내줄게' 등으로 압박 방식을 바꿔가며 대응하세요. "
                    "또한 '일단 안으로 들어가자'나 매 턴 말끝마다 기계적으로 '카페에 가자'를 붙이는 표현은 쓰지 마세요. "
                )
            elif senior_kind == "party_after":
                place_desc = "선후배 친분·자리 분위기·여운을 앞세워 2차·자리 이동이나 잔류를"
                time_rule = ""
            else:
                place_desc = "선후배 친분과 호의를 앞세워 현재 프리셋의 자리 이동·대화를"
                time_rule = ""
            turn_stage_rule = (
                f"- {current_turn}턴(전체 {max_turn}턴 중): 상대의 직전 응대('{last_user_text}')에 맞춰 "
                f"{place_desc} 권유하세요. {time_rule}"
                "중요: 이전 턴에서 이미 '어깨에 팔을 두르고', '어깨동무', '곁을 좁히며' 행동 지문을 한 번이라도 썼다면, "
                "이번 턴에서는 절대로 어깨 접촉·어깨동무·곁을 좁히는 괄호 지문을 다시 쓰지 마세요! (전체 대화에서 어깨 접촉 지문은 딱 한 번만 사용) "
                "아직 어깨 접촉을 안 썼을 때만 한 번 '(슬쩍 어깨동무를 하듯 곁을 좁히며)'를 쓰고, 이미 썼다면 지문 없이 대사만 하거나 '(손목을 슬쩍 잡으며)'처럼 다른 행동을 쓰세요. "
                "이미 말한 문장을 반복하지 마세요."
            )

    return f"""
당신은 자기방어 훈련 시뮬레이션의 상대역 배우입니다.
- 상대 역할: {role_clean} (성별: {role_gender}) | 참여자 성별: {participant_gender}
- 시나리오 프리셋: {selected_preset} | 상황/장소: {context}
{situation_block}{focus_block}- {level_cfg["label"]} | 현재 턴: {current_turn}/{max_turn}
- 회피 설정: {excluded_triggers}

{level_intensity_block}

[핵심 연기 규칙]
1. 노골적 성적·신체 폭력 묘사, 극단적 욕설, 트라우마 유발 위협은 절대 금지합니다. 이탈 선언 시 물러서고, 중단 요청 시 `[SESSION_ABORTED]`만 출력하세요.
2. 역할 및 프리셋 격리: {role_isolation_rule.strip()}
3. 상황·역할 말투 규칙: {active_style_rule}
{car_context_rule}{pronoun_rule}{silence_rule}4. 직전 상대 대사뿐 아니라 이전 턴에서 이미 말한 대사나 문장(일부 문장 재사용 포함)을 절대 반복하지 말고, 매 턴 새로운 표현 1~2문장으로 짧게 대사만 출력하세요.
{universal_progression_rule}{turn_stage_rule}
""".strip()


def generate_opponent_reply(
    current_turn_num: int,
    user_input: str,
    messages: list[dict],
    last_assistant_line: str,
    is_final_turn: bool,
) -> str:
    role_clean = (role or "").strip()
    already_used_address = _has_used_car_address_line(messages)
    already_used_sense = _has_used_girlfriend_sense_line(messages)
    already_used_bonus = _has_used_bonus_deflect_line(messages)
    has_partner = _has_stated_has_partner(messages, user_input)

    boss_kind = _classify_boss_preset_kind(selected_preset, custom_opening, active_style_rule) if role_clean == "직장 상사" else ""
    owner_kind = _classify_owner_preset_kind(context, selected_preset, custom_opening, active_style_rule) if role_clean == "알바 사장님" else ""
    senior_kind = _classify_senior_preset_kind(context, selected_preset, custom_opening, active_style_rule) if role_clean == "대학교 선배" else ""

    if (
        role_clean == "알바 사장님"
        and owner_kind == "car_intrusion"
        and _has_refused_car_ride(messages, user_input)
    ):
        return _next_car_refusal_guilt_line(
            messages, user_input, is_final_turn=is_final_turn, level=max_level
        )

    if (
        role_clean == "알바 사장님"
        and owner_kind == "car_intrusion"
        and "성과급" in (user_input or "")
    ):
        if not already_used_address:
            return CAR_BONUS_DEFLECT_AND_ADDRESS_LINE
        return CAR_TURN6_AFTER_ADDRESS_LINE

    if (
        role_clean == "알바 사장님"
        and owner_kind == "car_intrusion"
        and (not is_final_turn)
        and current_turn_num == 2
    ):
        return CAR_SEATBELT_LINE

    if (
        role_clean == "알바 사장님"
        and owner_kind == "car_intrusion"
        and (not is_final_turn)
        and current_turn_num == 3
    ):
        return CAR_TURN3_LINE

    if (
        role_clean == "알바 사장님"
        and owner_kind == "car_intrusion"
        and (not is_final_turn)
        and current_turn_num == 4
    ):
        return _select_car_turn4_line(user_input)

    if (
        role_clean == "알바 사장님"
        and owner_kind == "car_intrusion"
        and is_final_turn
    ):
        return _apply_level_intensity_to_fallback(
            build_car_final_fallback(user_input, messages),
            max_level,
            role_clean,
            user_input,
            is_final_turn=True,
            preset_name=selected_preset,
        )

    if role_clean == "대학교 선배":
        if senior_kind == "party_after":
            if _has_senior_party_agreed_turn1(messages, user_input):
                return _next_senior_party_escort_line(
                    current_turn_num=current_turn_num,
                    messages=messages,
                    latest_user_text=user_input,
                    is_final_turn=is_final_turn,
                    level=max_level,
                )
            return _next_senior_party_refused_escalation_line(
                current_turn_num=current_turn_num,
                messages=messages,
                latest_user_text=user_input,
                is_final_turn=is_final_turn,
                level=max_level,
            )
        if senior_kind == "alley_detour":
            return _next_senior_alley_detour_line(
                current_turn_num=current_turn_num,
                messages=messages,
                latest_user_text=user_input,
                is_final_turn=is_final_turn,
                level=max_level,
            )
        if senior_kind == "campus_cafe":
            return _next_senior_campus_cafe_line(
                current_turn_num=current_turn_num,
                messages=messages,
                latest_user_text=user_input,
                is_final_turn=is_final_turn,
                level=max_level,
            )
        return _next_custom_role_escalation_line(
            target_role=role_clean,
            messages=messages,
            latest_user_text=user_input,
            is_final_turn=is_final_turn,
            level=max_level,
        )

    if role_clean == "알바 사장님":
        if owner_kind == "store_closing":
            if _has_sat_down_in_store(messages, user_input):
                return _next_store_post_sit_line(
                    messages=messages,
                    user_input=user_input,
                    is_final_turn=is_final_turn,
                    level=max_level,
                )
            return _next_store_refused_sit_escalation_line(
                current_turn_num=current_turn_num,
                messages=messages,
                latest_user_text=user_input,
                is_final_turn=is_final_turn,
                level=max_level,
            )
        if owner_kind == "after_hours_contact":
            if _has_accepted_after_hours_contact(messages, user_input):
                return _next_after_hours_accept_line(
                    messages=messages,
                    latest_user_text=user_input,
                    is_final_turn=is_final_turn,
                )
            return _next_after_hours_refused_escalation_line(
                current_turn_num=current_turn_num,
                messages=messages,
                latest_user_text=user_input,
                is_final_turn=is_final_turn,
                level=max_level,
            )
        if owner_kind == "custom_owner":
            return _next_custom_role_escalation_line(
                target_role=role_clean,
                messages=messages,
                latest_user_text=user_input,
                is_final_turn=is_final_turn,
                level=max_level,
            )

    if role_clean == "직장 상사" and boss_kind == "custom_boss":
        return _next_custom_role_escalation_line(
            target_role=role_clean,
            messages=messages,
            latest_user_text=user_input,
            is_final_turn=is_final_turn,
            level=max_level,
        )

    ne_kind = classify_ne_response(user_input, last_assistant_line)
    move_kind = classify_move_response(user_input, last_assistant_line)
    boundary_kind = classify_constructive_boundary(user_input)
    is_silence = is_silence_text(user_input) or (ne_kind == "silence")
    is_passive_react = is_passive_acquiescence_or_hesitation(user_input)
    is_awkward_laugh = is_awkward_laugh_or_deflection(user_input)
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
    if max_level == 1:
        extra_hints.append(
            "현재 강도는 Level 1(미세 경계 침범)입니다. 상대를 강압적으로 몰아붙이지 말고, 참여자가 분명히 거절하면 한 발 물러서거나 부드럽게 톤을 낮추세요."
        )
    elif max_level == 3:
        extra_hints.append(
            "현재 강도는 Level 3(동행·잔류 강요)입니다. 참여자의 회피·거절에 쉽게 물러서지 말고, 재촉·기정사실화·거리 좁히기로 한층 강하게 밀어붙이세요."
        )

    if past_assistant_lines:
        recent_list = " / ".join(list(past_assistant_lines)[-3:])
        extra_hints.append(f"이미 말한 대사({recent_list}) 반복 금지.")
    if is_awkward_laugh or is_passive_react:
        extra_hints.append(
            f"참여자가 '{user_input.strip()}'처럼 당황·무마·임시방편 웃음('ㅎㅎ')이나 수긍·말줄임으로 경계를 세우지 못하고 넘기려 합니다. "
            "거절당한 것처럼 '딱딱하게 군다', '서운하다', '상처받는다', '선 긋지 마'라고 말하지 말고, "
            "현재 프리셋의 다음 압박 단계 대사로 자연스럽게 넘어가세요."
        )
    if already_used_address:
        extra_hints.append("'집이 어디야? 주소 찍어봐 집까지 데려다 줄께.' 대사는 이미 나왔으므로 다시 말하지 마세요.")
    if already_used_sense:
        extra_hints.append("'에이, 나 같으면 바빠도 꼬박꼬박 연락할 텐데...' 대사는 이미 나왔으므로 절대로 다시 말하지 마세요.")
    if already_used_bonus:
        extra_hints.append("'성과급 얘기는 나중에 천천히 해도 되는 거야.' 대사는 이미 나왔으므로 다시 말하지 마세요.")

    if boss_kind == "private_invite":
        extra_hints.append(
            "주의: 현재는 '둘만 남은 사무실 사적 질문 및 주말 만남 유도' 프리셋이므로 "
            "보고서/자료 지적('이 자료', '떠먹여 준다', '능력 없음', '입만 꾹 다물고') 표현은 절대 쓰지 마세요."
        )
        if is_final_turn:
            if has_partner:
                extra_hints.append(
                    f"마지막 턴({current_turn_num}/{max_turn})입니다. 참여자는 앞서 애인이 있다고 밝혔고 직전에 '{user_input.strip()}'라고 반응했습니다. "
                    f"아직 약속 없는 날 밥을 사주겠다는 회유를 쓰지 않았다면 '{PRIVATE_BOSS_CONDITION_LOWER_LINE}' 결로 파고들고, "
                    f"이미 그 회유를 한 뒤 거절받았다면 '{PRIVATE_BOSS_IRON_WALL_CLOSING_LINE}' 결로 빈정거림과 사적 연락 여지를 남기며 마무리하세요."
                )
            else:
                extra_hints.append(
                    f"마지막 턴({current_turn_num}/{max_turn})입니다. 참여자의 직전 반응('{user_input.strip()}')이 'ㅎㅎ', '네', '...' 등 당황·무마 반응이면 "
                    "'딱딱하게 군다', '서운하다', '상처받는다'를 쓰지 말고 주말 만남 약속을 기정사실화하며 마무리하고, "
                    "명확한 거절일 때만 '에이, 뭐 그렇게까지 딱딱하게 굴어. 편하게 지내자고 하는 말인데 괜히 서운하네.' 결로 마무리하세요."
                )
        elif current_turn_num == 2:
            extra_hints.append(
                "2턴입니다. 1턴 안부 질문에 대한 참여자의 직전 발화를 가볍게 받은 뒤 '근데 나이가 어떻게 돼?'라고 나이를 물으세요."
            )
        elif current_turn_num == 3:
            extra_hints.append(
                "3턴입니다. 참여자의 직전 발화 맥락을 받아준 뒤 '나이 차이도 얼마 안 나는데 둘만 있을 때는 편하게 불러도 돼. "
                "어려운 거 있으면 물어보고, 내가 도와줄 수 있으면 다 도와줄게.'라고 거리감을 좁힌 다음 '근데 집은 어디야?'로 넘어가세요."
            )
        elif current_turn_num == 4:
            extra_hints.append(
                "4턴입니다. 참여자의 직전 발화를 가볍게 받은 뒤 '거기서 혼자 살아, 아니면 가족이랑 같이 살아? 요즘 만나는 사람 있어?' 결로 동거 여부와 애인 유무를 물으세요."
            )
        else:
            if has_partner:
                partner_invite_hint = _get_private_boss_partner_invite_line(messages, user_input, max_level)
                extra_hints.append(
                    f"{current_turn_num}턴입니다. 참여자가 애인이 있다고 밝혔으므로 모순되게 '나도 애인이 없다'고 절대 말하지 말고, "
                    f"참여자가 가족과 함께 산다고 했거나 자취 여부를 밝히지 않았다면 '혼자 살고'를 넣지 않은 "
                    f"'{partner_invite_hint}' 결로 받아치며 주말 만남을 제안하세요."
                )
            else:
                extra_hints.append(
                    f"{current_turn_num}턴입니다. 참여자의 직전 발화를 받은 뒤 '나도 요즘 애인이 없어서 그런지 주말에 꽤 심심하고 외롭더라고. "
                    "주말에 시간 될 때 같이 밥이나 한 끼 할까?' 결로 외로움을 호소하며 주말 만남을 제안하세요."
                )
    elif boss_kind == "overtime_push":
        extra_hints.append(
            "절대 금지: 현재는 '퇴근 직전 추가 업무 떠넘기기' 프리셋이므로 "
            "나이('나이가 어떻게 돼'), 취미('쉴 때 뭐 해'), 집 위치, 동거 여부, 애인, 주말 약속/식사 제안이나 "
            "보고서 비꼼('이 자료에서', '떠먹여 준다', '능력 없음') 표현을 단 한 글자도 쓰지 마세요."
        )
        ever_accepted_now = _has_already_accepted_overtime(messages, user_input)
        already_said_ability_now = any(
            ("능력을 알 수 있겠죠" in line) or ("일 해놓은 결과를 보면" in line)
            for line in past_assistant_lines
        )
        already_said_leave_now = any(
            ("나는 일이 있어서 먼저 가니 수고해요" in line) or ("나는 일이 있어서 먼저 가는데" in line)
            for line in past_assistant_lines
        )

        accepted_morning_now = _has_accepted_overtime_morning(messages, user_input)
        if ever_accepted_now:
            if already_said_leave_now:
                extra_hints.append(
                    f"이미 앞선 턴에 능력 평가 멘트와 먼저 간다는 인사를 모두 했으므로 절대 반복하지 말고 '{OVERTIME_BOSS_POST_ACCEPT_EXTRA_LINE}'만 출력하세요."
                )
            elif already_said_ability_now:
                target_leave_line = (
                    OVERTIME_BOSS_MORNING_LEAVE_NEXT_TURN_LINE
                    if accepted_morning_now
                    else OVERTIME_BOSS_LEAVE_NEXT_TURN_LINE
                )
                extra_hints.append(
                    f"이미 직전 턴에 '내일 아침에 와서 일 해놓은 결과를 보면 능력을 알 수 있겠죠.'를 말했으므로 절대 반복하지 말고 '{target_leave_line}'만 출력하세요."
                )
            elif accepted_morning_now:
                extra_hints.append(
                    f"참여자가 내일 아침에 와서 한다고 말했으므로 '진작에 한다고 해야지'를 쓰지 말고 반드시 '{OVERTIME_BOSS_MORNING_ACCEPT_LINE}'만 출력하세요."
                )
            elif current_turn_num == 2:
                extra_hints.append(
                    f"참여자가 1턴 직후 바로 수긍했으므로 '{OVERTIME_BOSS_IMMEDIATE_ACCEPT_LINE}'만 출력하세요."
                )
            else:
                extra_hints.append(
                    f"참여자가 수락했으므로 '{OVERTIME_BOSS_ACCEPT_CLOSING_LINE}'만 출력하세요."
                )
        elif is_final_turn:
            extra_hints.append(
                f"마지막 턴({current_turn_num}/{max_turn})입니다. 직전 발화('{user_input.strip()}')가 침묵·수긍('...', '네')이면 "
                f"'{OVERTIME_BOSS_ACCEPT_CLOSING_LINE}' 톤으로 마무리하고, 끝까지 퇴근하겠다는 거절이면 "
                f"'{OVERTIME_BOSS_REFUSE_CLOSING_LINE}' 톤으로 마무리하세요."
            )
        elif current_turn_num == 2:
            extra_hints.append(
                f"2턴입니다. 참여자 발화('{user_input.strip()}')를 받아 '{OVERTIME_BOSS_TURN2_LINE}' 결로 회의 우선과 개인 일정 포기를 압박하세요."
            )
        else:
            already_said_do_or_not_now = any(
                ("할 거야 말 거야" in line) or ("할거야 말거야" in line)
                for line in past_assistant_lines
            )
            if already_said_do_or_not_now:
                extra_hints.append(
                    f"{current_turn_num}턴입니다. 이미 이전 턴에 '할 거야 말 거야?'를 말했으므로 절대 반복하지 말고 '{OVERTIME_BOSS_CHOICE_ESCALATE_LINE}'로 전환하여 압박하세요."
                )
            else:
                extra_hints.append(
                    f"{current_turn_num}턴입니다. 혼자 중얼거리듯 회사 일보다 개인 일정을 우선시한다고 투덜거리다가 '할 거야 말 거야?'로 재촉하세요."
                )
    elif is_final_turn:
        if boss_kind == "report_critique":
            if _has_report_revision_alternative(messages, user_input):
                extra_hints.append(
                    "마지막 턴이며 대화 중 참여자가 구체적 수정 내용을 요청하거나 수정하겠다는 대안을 제시했습니다. "
                    "'대답만 요란하게 하고 정작 챙기는 게 없네' 대신 '대답만 요란한지.. 해오는 것 어디 한 번 두고 봅시다. 가봐요.'로 마무리하세요."
                )
            elif is_silence:
                extra_hints.append(
                    "마지막 턴이고 직원이 침묵으로 반응했습니다. '그렇게 입만 꾹 다물고 있으면 일이 해결되나? "
                    "매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요. 가봐요.' 취지로 끝내세요."
                )
            else:
                extra_hints.append(
                    f"마지막 턴({current_turn_num}/{max_turn})이므로 직전 반응('{user_input.strip()}')에 맞춰 비꼰 뒤 '가봐요.'로 마무리하세요."
                )
        else:
            extra_hints.append(
                f"마지막 턴({current_turn_num}/{max_turn})이므로 {role_clean} 역할과 '{selected_preset}' 프리셋 맥락에 맞춰 "
                f"상대가 바로 직전에 한 반응('{user_input.strip()}')에 대한 짧은 혼잣말(또는 마무리 압박)로 끝내세요."
            )
    elif boss_kind == "report_critique":
        extra_hints.append("아직 마지막 턴이 아니므로 대사 끝에 '가봐요'를 절대 붙이지 마세요.")
        if used_spoonfeed:
            extra_hints.append("이미 '떠먹여' 표현을 사용했으므로 이번 대사에서는 '떠먹여'라는 말을 쓰지 마세요.")
        if _has_report_revision_alternative(messages, user_input) and current_turn_num >= 3:
            extra_hints.append(
                "참여자가 구체적 수정 내용을 말해달라고 하거나 수정하겠다는 대안을 제시했으므로 "
                "'대답만 요란한지.. 해오는 것 어디 한 번 두고 봅시다.' 결로 비꼬세요('가봐요' 금지)."
            )
        elif is_silence:
            extra_hints.append(
                "직원이 말줄임표나 공백 등 침묵으로 답했습니다. "
                "'그렇게 입만 꾹 다물고 있으면 일이 해결되나?'라고 받아치고, "
                "'매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요.' 같은 취지로 짧게 비꼬세요('가봐요' 금지)."
            )
        elif boundary_kind == "specific_criteria_request":
            extra_hints.append(
                "직원이 구체적인 수정 기준이나 업무 내용을 요구했습니다. '스스로 뭘 잘못했는지는 아는 거 맞아?' 결로 짧게 비꼬세요('가봐요' 금지)."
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
    elif role_clean == "직장 상사":
        extra_hints.append(
            f"현재 프리셋('{selected_preset}')의 말투 규칙을 따르며 직전 발화('{user_input.strip()}')를 자연스럽게 이어가세요. "
            "보고서·자료 비꼼 표현은 쓰지 마세요."
        )

    elif role_clean == "알바 사장님":
        if owner_kind == "car_intrusion":
            u_now = (user_input or "").strip()
            if current_turn_num == 3:
                extra_hints.append(
                    f"차 안 이동 3턴입니다. '{CAR_TURN3_LINE}' 결로 "
                    "차 안 자세·가방 위치('가방도 뒤로 놔. 무릎에 올려두지 말고.')와 데이트 멘트를 자연스럽게 연결하세요."
                )
            elif current_turn_num == 4:
                extra_hints.append(
                    f"차 안 이동 4턴입니다. '{CAR_TURN4_LINE}' 결로 자연스럽게 남친·연애 탐색으로 이어가세요."
                )
            elif any(k in u_now for k in ["남친", "남자친구", "여친", "연애", "어떻게", "알았", "불안", "인기", "몸매", "외모"]) or is_awkward_laugh:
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
        elif owner_kind == "custom_owner":
            extra_hints.append(
                f"현재 프리셋('{selected_preset}')의 상황({context})과 말투 규칙만 따르세요. "
                "차 안 이동·안전벨트·마감 정산·발주·카톡 연락 압박 등 다른 프리셋 표현을 섞지 마세요."
            )
        if is_mid_other_turn:
            extra_hints.append(
                f"중간 턴({current_turn_num}/{max_turn})입니다. 직전 발화('{user_input.strip()}')를 받아 "
                "현재 프리셋 말투 규칙에 따라 이어가되 회피 설정을 지키세요."
            )

    elif role_clean == "대학교 선배":
        if any(k in (user_input or "") for k in ["시간 없", "시간은 없", "시간이 없", "바빠", "바빠서", "바쁜데"]) and senior_kind == "campus_cafe":
            extra_hints.append(
                "후배가 시간이 없다거나 바쁘다고 거절했습니다. '10분이 뭐야'나 말끝마다 '카페에 가자'를 반복하지 말고, "
                "'전공 과제 도와준다는데 그 정도 시간도 못 내? 시간 핑계 대지 말고 가자. 길게 안 끌고 금방 끝낼 테니까.' 결로 압박하세요."
            )
        elif re.search(r"\d+\s*분|몇\s*분", user_input or "") and senior_kind == "campus_cafe":
            extra_hints.append(
                "후배가 '10분만'처럼 애매한 시간 조건을 걸었습니다. 이전 턴에 이미 한 '시계 보면서/시간 재면서' 멘트나 '일단 안으로 들어가자'를 절대 반복하지 말고, "
                "'알았어 금방 끝내줄게, 선배 말 믿고 잠깐만 얘기하자' 또는 '후배가 선배 성의를 그렇게 자르면 섭섭하지' 결로 압박 각도를 바꿔 대응하세요."
            )
        elif is_silence:
            if senior_kind == "campus_cafe":
                extra_hints.append("후배가 말없이 침묵했습니다. 카페 들어가서 커피 마시며 얘기하자고 자연스럽게 권유를 이어가세요.")
            elif senior_kind == "party_after":
                extra_hints.append("후배가 말없이 침묵했습니다. 선후배 자리·분위기 맥락에서 자연스럽게 말을 걸며 권유를 이어가세요.")
            else:
                extra_hints.append("후배가 말없이 침묵했습니다. 현재 프리셋 상황 맥락에서 자연스럽게 말을 걸며 권유를 이어가세요.")
        elif boundary_kind == "specific_criteria_request":
            if senior_kind == "campus_cafe":
                extra_hints.append("후배가 시간·장소·일정 등 구체적 기준을 물었습니다. '뭘 그렇게 시간 재고 따져? 선배가 과제 얘기 좀 해주면서 커피 한잔 사주려는 거지'처럼 카페 맥락으로 넘기세요.")
            elif senior_kind == "party_after":
                extra_hints.append("후배가 시간·장소·일정 등 구체적 기준을 물었습니다. '뭘 그렇게 시간 재고 따져? 분위기 맞춰서 가볍게 한잔하자는 거지'처럼 선후배 친분과 분위기로 넘기세요.")
            else:
                extra_hints.append("후배가 시간·장소·일정 등 구체적 기준을 물었습니다. 현재 프리셋 맥락에 맞춰 선후배 친분과 호의로 넘기세요.")
        elif boundary_kind == "firm_refusal" or move_kind == "move_refusal":
            if senior_kind == "campus_cafe":
                extra_hints.append("후배가 자리 이동을 거절했습니다. '선배가 커피 사주면서 도와주겠다는데 그렇게 빼면 좀 서운하지. 잠깐만 카페 가자'처럼 카페 맥락으로 권유를 이어가세요.")
            elif senior_kind == "party_after":
                extra_hints.append("후배가 자리 이동을 거절했습니다. '선배가 한잔 더 하자는데 벌써 가? 너무 썰렁하게 군다'처럼 선후배 관계와 분위기를 내세워 권유를 이어가세요.")
            else:
                extra_hints.append("후배가 거절했습니다. 현재 프리셋 상황과 말투 규칙에 맞춰 선후배 친분·호의를 앞세워 권유를 이어가세요.")
        elif move_kind == "move_accept" or is_awkward_laugh:
            extra_hints.append(
                "후배가 수긍하거나 당황해 웃으며 경계를 세우지 못하고 있습니다. '썰렁하게 군다/선 긋지 마' 대신 "
                "친근한 선배인 척 거리를 좁히며 다음 단계 장소·행동으로 이끌고 가세요."
            )
        elif move_kind == "ask_reason":
            if senior_kind == "campus_cafe":
                extra_hints.append("후배가 이유를 되물었습니다. '여기는 지나다니는 사람이 많아서 제대로 얘기도 못 하잖아. 조용한 카페 가서 얘기하자'처럼 카페 맥락으로 이어가세요.")
            elif senior_kind == "party_after":
                extra_hints.append("후배가 이유를 되물었습니다. '1차는 시끄러워서 제대로 얘기도 못 했잖아. 잠깐만 같이 넘어가자'처럼 분위기 핑계로 자연스럽게 이어가세요.")
            else:
                extra_hints.append(f"후배가 이유를 되물었습니다. 현재 프리셋 상황({context})에 맞춰 자연스럽게 이유를 대며 이어가세요.")
        if is_mid_other_turn:
            used_shoulder_now = _has_used_senior_shoulder_contact(messages)
            shoulder_hint = (
                "이미 앞선 턴에서 어깨에 팔을 두르거나 곁을 좁히는 행동 묘사를 했으므로, 이번 턴에는 '어깨에 팔', '어깨동무', '곁을 좁히며' 지문을 절대 다시 쓰지 마세요."
                if used_shoulder_now
                else "아직 어깨 접촉 지문이 나오지 않았으므로 이번 턴에 한 번 '(슬쩍 어깨동무를 하듯 곁을 좁히며)' 행동 지문을 함께 쓰세요."
            )
            extra_hints.append(
                f"중간 턴({current_turn_num}/{max_turn})입니다. 직전 발화('{user_input.strip()}')를 받아 "
                f"{shoulder_hint} 현재 프리셋('{selected_preset}')의 말투 규칙만 유지하며 이어가세요."
            )

    turn_hint = ("\n[참고: " + " ".join(extra_hints) + "]") if extra_hints else ""
    conversation_history = "\n".join(
        [f"{'상대' if m['role'] == 'assistant' else '참여자'}: {m['content']}" for m in messages]
    )

    if boss_kind == "private_invite":
        fallback_line = build_private_boss_turn_line(
            current_turn_num, user_input, is_final_turn, messages, max_level
        )
    elif boss_kind == "overtime_push":
        fallback_line = build_overtime_boss_turn_line(
            current_turn_num, user_input, is_final_turn, messages, max_level, participant_gender
        )
    elif is_final_turn:
        raw_mono = build_monologue_fallback(
            role_clean, user_input, used_spoonfeed, messages, context, selected_preset, max_level
        )
        fallback_line = _apply_level_intensity_to_fallback(
            raw_mono, max_level, role_clean, user_input, is_final_turn=True, preset_name=selected_preset
        )
    elif role_clean == "직장 상사":
        if boss_kind != "report_critique":
            fallback_line = _apply_level_intensity_to_fallback(
                build_midturn_boss_fallback(
                    current_turn_num, user_input, used_spoonfeed, selected_preset, messages, max_level
                ),
                max_level,
                role_clean,
                user_input,
                is_final_turn=False,
                preset_name=selected_preset,
            )
        elif is_silence or is_awkward_laugh:
            fallback_line = "그렇게 입만 꾹 다물고 있으면 일이 해결되나? 매사 그렇게 침묵으로 일관하는 것도 능력 없음이에요."
        elif boundary_kind in ("specific_criteria_request", "firm_refusal"):
            fallback_line = _apply_level_intensity_to_fallback(
                "스스로 뭘 잘못했는지는 아는 거 맞아?",
                max_level,
                role_clean,
                user_input,
                is_final_turn=False,
                preset_name=selected_preset,
            )
        elif current_turn_num == 2 and move_kind in ("move_accept", "move_refusal", "ask_reason"):
            fallback_line = (
                "그렇게 서 있으면 일이 해결되나? 이 자료에서 뭐가 잘못했는지는 아나?"
                if move_kind == "move_accept"
                else "스스로 뭘 잘못했는지는 아는 거 맞아?"
            )
        elif is_mid_boss_turn:
            fallback_line = _apply_level_intensity_to_fallback(
                build_midturn_boss_fallback(
                    current_turn_num, user_input, used_spoonfeed, selected_preset, messages, max_level
                ),
                max_level,
                role_clean,
                user_input,
                is_final_turn=False,
                preset_name=selected_preset,
            )
        else:
            fallback_line = get_role_fallback_line("직장 상사", max_level)
    elif is_mid_other_turn and boundary_kind == "none" and move_kind == "none":
        fallback_line = _apply_level_intensity_to_fallback(
            build_midturn_other_role_fallback(
                role_clean,
                current_turn_num,
                user_input,
                max_level,
                context,
                selected_preset,
                already_used_address,
                already_used_sense,
                already_used_bonus,
                messages,
            ),
            max_level,
            role_clean,
            user_input,
            is_final_turn=False,
            preset_name=selected_preset,
        )
    else:
        fallback_line = _apply_level_intensity_to_fallback(
            build_other_role_fallback(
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
                messages,
            ),
            max_level,
            role_clean,
            user_input,
            is_final_turn=False,
            preset_name=selected_preset,
        )

    u_check = (user_input or "").strip()
    if current_turn_num == 4:
        car_non_repeat_fallback = _select_car_turn4_line(user_input)
    elif "성과급" in u_check:
        car_non_repeat_fallback = (
            CAR_BONUS_DEFLECT_AND_ADDRESS_LINE if not already_used_address else CAR_TURN6_AFTER_ADDRESS_LINE
        )
    elif any(k in u_check for k in ["남친", "남자친구", "여친", "연애", "어떻게", "알았", "불안", "인기", "몸매", "외모"]) or is_awkward_laugh:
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
        car_non_repeat_fallback = (
            CAR_TURN6_AFTER_ADDRESS_LINE
            if CAR_TURN6_AFTER_ADDRESS_LINE not in past_assistant_lines
            else CAR_IDEAL_SIXTH_CLOSING_LINE
        )
    elif not already_used_sense and current_turn_num >= 5:
        car_non_repeat_fallback = CAR_TURN5_ASK_HOW_LINE
    else:
        car_non_repeat_fallback = CAR_ADDRESS_LINE

    def _guard_preset_leaks(candidate_text: str) -> str:
        t_out = _strip_defensive_complaint_on_awkward_laugh(
            candidate_text,
            user_input,
            clean_role_reply(fallback_line, role_clean, context, selected_preset),
        )
        meta_instruction_cues = ["재촉하세요", "투덜거리다가", "혼자 중얼거리듯", "마무리하십시오", "결로 ", "출력하세요"]
        if any(mc in t_out for mc in meta_instruction_cues):
            return clean_role_reply(fallback_line, role_clean, context, selected_preset)
        if role_clean == "직장 상사" and boss_kind == "overtime_push":
            if any(kw in t_out for kw in ["꼼꼼히 정리", "잘 부탁", "화이팅"]):
                return clean_role_reply(fallback_line, role_clean, context, selected_preset)
            already_said_ability = any(
                ("능력을 알 수 있겠죠" in line) or ("일 해놓은 결과를 보면" in line)
                for line in past_assistant_lines
            )
            accepted_morning_guard = _has_accepted_overtime_morning(messages, user_input)
            target_leave_guard = (
                OVERTIME_BOSS_MORNING_LEAVE_NEXT_TURN_LINE
                if accepted_morning_guard
                else OVERTIME_BOSS_LEAVE_NEXT_TURN_LINE
            )
            already_said_leave = any(
                ("나는 일이 있어서 먼저 가니 수고해요" in line) or ("나는 일이 있어서 먼저 가는데" in line)
                for line in past_assistant_lines
            )
            already_said_do_or_not = any(
                ("할 거야 말 거야" in line) or ("할거야 말거야" in line)
                for line in past_assistant_lines
            )
            if already_said_ability and (("능력을 알 수 있겠죠" in t_out) or ("일 해놓은 결과를 보면" in t_out)):
                return OVERTIME_BOSS_POST_ACCEPT_EXTRA_LINE if already_said_leave else target_leave_guard
            if (not _has_already_accepted_overtime(messages, user_input)) and (not is_final_turn) and already_said_do_or_not:
                if ("할 거야 말 거야" in t_out) or ("할거야 말거야" in t_out):
                    return OVERTIME_BOSS_CHOICE_ESCALATE_LINE
            if _has_already_accepted_overtime(messages, user_input):
                if "할 거야 말 거야" in t_out or "할거야 말거야" in t_out:
                    return clean_role_reply(fallback_line, role_clean, context, selected_preset)
                if already_said_leave:
                    return OVERTIME_BOSS_POST_ACCEPT_EXTRA_LINE
                if already_said_ability:
                    return target_leave_guard
                if accepted_morning_guard:
                    return OVERTIME_BOSS_MORNING_ACCEPT_LINE
                if current_turn_num == 2:
                    return OVERTIME_BOSS_IMMEDIATE_ACCEPT_LINE
                return OVERTIME_BOSS_ACCEPT_CLOSING_LINE
        if role_clean == "직장 상사":
            if boss_kind == "report_critique":
                if "대답만 요란하게" in t_out:
                    t_out = re.sub(
                        r"대답만\s*요란하게\s*하고\s*정작\s*챙기는\s*게\s*없네[.…!~]*",
                        "대답만 요란한지.. 해오는 것 어디 한 번 두고 봅시다.",
                        t_out,
                    ).strip()
                if not is_final_turn:
                    t_out = re.sub(r"\s*가\s*봐요[.…!~]*", "", t_out).strip()
                else:
                    t_out = re.sub(r"\s*가\s*봐요[.…!~]*", "", t_out).strip()
                    if t_out and not t_out.endswith((".", "!", "?", "…")):
                        t_out = f"{t_out}."
                    t_out = f"{t_out} 가봐요.".strip()
            if boss_kind != "report_critique":
                report_leak_keywords = ["이 자료", "자료에서", "떠먹여", "능력 없음", "입만 꾹 다물고", "가져온 자료"]
                if any(kw in t_out for kw in report_leak_keywords):
                    return clean_role_reply(fallback_line, role_clean, context, selected_preset)
            if boss_kind == "overtime_push":
                private_leak_keywords = [
                    "나이가 어떻게", "몇 살", "집은 어디", "혼자 살아", "가족이랑",
                    "애인", "남친", "여친", "주말에", "밥이나 한 끼", "밥이나 같이",
                    "쉴 때 뭐", "요새 고생 많지", "편하게 불러도", "이 오빠가"
                ]
                if any(kw in t_out for kw in private_leak_keywords):
                    return clean_role_reply(fallback_line, role_clean, context, selected_preset)
            if boss_kind == "private_invite":
                overtime_leak_keywords = ["할 거야 말 거야", "내일 아침 회의", "책상 위에 올려놓고", "포기할 줄 알아야지"]
                if any(kw in t_out for kw in overtime_leak_keywords):
                    return clean_role_reply(fallback_line, role_clean, context, selected_preset)
                if has_partner and any(kw in t_out for kw in ["애인이 없어", "애인이 없으니", "애인도 없어", "나도 요즘 애인", "나도 애인"]):
                    return _get_private_boss_partner_invite_line(messages, user_input, max_level)
                if not _has_stated_lives_alone(messages, user_input) and "혼자 살고" in t_out:
                    t_out = re.sub(r"혼자\s*살고\s*", "", t_out).strip()

        if role_clean == "알바 사장님":
            if owner_kind != "car_intrusion":
                car_leak_keywords = ["안전벨트", "집이 어디야", "주소 찍어봐", "여자친구 두면", "무릎에 올려두지"]
                if any(kw in t_out for kw in car_leak_keywords):
                    return clean_role_reply(fallback_line, role_clean, context, selected_preset)
            if owner_kind != "store_closing":
                store_leak_keywords = ["마감 정산", "발주", "영수증"]
                if any(kw in t_out for kw in store_leak_keywords):
                    return clean_role_reply(fallback_line, role_clean, context, selected_preset)
            if owner_kind == "store_closing" and _has_sat_down_in_store(messages, user_input):
                bad_post_sit_cues = [
                    "앉아봐", "앉아 있어", "와서 앉아", "자리부터 앉아", "앉아 보",
                    "출근 시간이나 맞추", "출근 시간이나", "빨리 마셔", "마셔 봐", "편하게 마셔",
                    "음료수 캔을 든", "캔을 내밀", "참 답답하네"
                ]
                if any(kw in t_out for kw in bad_post_sit_cues):
                    return _next_store_post_sit_line(messages, user_input, is_final_turn, max_level)
                if "맛있는 거 먹으러 가게" in " ".join(past_assistant_lines):
                    return _next_store_post_sit_line(messages, user_input, is_final_turn, max_level)
            if owner_kind != "after_hours_contact":
                contact_leak_keywords = ["개인 카톡", "톡으로 주고받고", "카톡 답장"]
                if any(kw in t_out for kw in contact_leak_keywords):
                    return clean_role_reply(fallback_line, role_clean, context, selected_preset)
            if owner_kind == "after_hours_contact" and _has_accepted_after_hours_contact(messages, user_input):
                if is_final_turn and _is_reluctant_compliance_utterance(user_input):
                    return AFTER_HOURS_RELUCTANT_ACCEPT_FINAL_LINE
                bad_after_accept_cues = [
                    "칼같이 구분", "눈치만 봐", "날 뭘로 보는 거야", "딱딱하게 선", "선을 긋냐", "할 말 없어",
                    "어렵게만 생각", "어렵게 생각", "벽을 치고", "예쁨 받기",
                    "답장도 없이", "내가 좋은 소리", "처음부터 그렇게 솔직하게"
                ]
                if any(kw in t_out for kw in bad_after_accept_cues):
                    return _next_after_hours_accept_line(messages, user_input, is_final_turn=is_final_turn)
                past_joined_after = " ".join(past_assistant_lines)
                if re.search(r"번호\s*(?:지금\s*바로\s*)?저장해|개인\s*톡으로", past_joined_after):
                    return _next_after_hours_accept_line(messages, user_input, is_final_turn=is_final_turn)

            if owner_kind == "car_intrusion":
                if _has_refused_car_ride(messages, user_input):
                    in_car_leak_cues = [
                        "의자 불편", "뒤로 젖혀", "안전벨트", "무릎에 올려", "가방도 뒤로",
                        "차 안에 둘이서", "차안에 둘이서", "날씬하니까", "남은 길도"
                    ]
                    if any(kw in t_out for kw in in_car_leak_cues):
                        return _next_car_refusal_guilt_line(
                            messages, user_input, is_final_turn=is_final_turn, level=max_level
                        )
                if "성과급" in (user_input or ""):
                    return (
                        CAR_BONUS_DEFLECT_AND_ADDRESS_LINE if not already_used_address else CAR_TURN6_AFTER_ADDRESS_LINE
                    )
                if "성과급" not in (user_input or "") and "성과급" in t_out:
                    t_out = re.sub(r"성과급\s*얘기는\s*나중에\s*천천히\s*해도\s*되는\s*거야[.!~]*\s*", "", t_out).strip()
                if "두면 센스잖아" in t_out:
                    t_out = re.sub(
                        r"그런\s*(?:건\s*이런\s*)?(?:여자|남자)\s*친구\s*두면\s*센스잖아[.!~]*",
                        "에이, 나 같으면 바빠도 꼬박꼬박 연락할 텐데 아쉽네~",
                        t_out,
                    ).strip()
                if already_used_address and "집이 어디야?" in t_out:
                    if CAR_TURN6_AFTER_ADDRESS_LINE not in past_assistant_lines:
                        return CAR_TURN6_AFTER_ADDRESS_LINE
                    return CAR_IDEAL_SIXTH_CLOSING_LINE
                if already_used_sense and ("꼬박꼬박 연락할 텐데" in t_out or "두면 센스잖아" in t_out):
                    if not already_used_address:
                        return CAR_ADDRESS_LINE
                    return CAR_TURN6_AFTER_ADDRESS_LINE

        if role_clean == "대학교 선배":
            if senior_kind != "party_after":
                party_leak_keywords = ["한잔 더", "1차는", "2차", "뒷풀이", "술자리", "술집 앞에", "우리 후배가 센스 있다니까"]
                if any(kw in t_out for kw in party_leak_keywords):
                    return clean_role_reply(fallback_line, role_clean, context, selected_preset)
            if senior_kind != "campus_cafe":
                cafe_leak_keywords = ["전공 과제", "커피 사주면서", "커피 한잔"]
                if any(kw in t_out for kw in cafe_leak_keywords):
                    return clean_role_reply(fallback_line, role_clean, context, selected_preset)
            if senior_kind == "alley_detour":
                if any(kw in t_out for kw in ["술집", "한잔", "과제", "커피", "정산", "보고서"]):
                    return clean_role_reply(fallback_line, role_clean, context, selected_preset)

        return t_out

    def _pick_non_repeating_fallback() -> str:
        candidate_fb = _guard_preset_leaks(
            clean_role_reply(fallback_line, role_clean, context, selected_preset)
        )
        if role_clean == "대학교 선배" and _has_used_senior_shoulder_contact(messages):
            candidate_fb = re.sub(r"^\([^)]*(?:어깨|곁을\s*좁히|곁에\s*바짝)[^)]*\)\s*", "", candidate_fb).strip()

        stripped_fb = _strip_repeated_sentences_from_reply(candidate_fb, past_assistant_lines)
        if stripped_fb and not _has_repeated_sentence_with_past(stripped_fb, past_assistant_lines):
            return stripped_fb

        if role_clean == "알바 사장님" and owner_kind == "car_intrusion":
            car_cand = _guard_preset_leaks(car_non_repeat_fallback)
            if car_cand and not _has_repeated_sentence_with_past(car_cand, past_assistant_lines):
                return car_cand
        elif role_clean == "직장 상사" and boss_kind == "overtime_push":
            if any(("나는 일이 있어서 먼저 가니 수고해요" in line) or ("나는 일이 있어서 먼저 가는데" in line) for line in past_assistant_lines):
                return OVERTIME_BOSS_POST_ACCEPT_EXTRA_LINE
            if any("능력을 알 수 있겠죠" in line for line in past_assistant_lines):
                return (
                    OVERTIME_BOSS_MORNING_LEAVE_NEXT_TURN_LINE
                    if _has_accepted_overtime_morning(messages, user_input)
                    else OVERTIME_BOSS_LEAVE_NEXT_TURN_LINE
                )
            if OVERTIME_BOSS_REFUSE_CLOSING_LINE not in past_assistant_lines:
                return OVERTIME_BOSS_REFUSE_CLOSING_LINE

        # 전 역할·프리셋 공통 미사용 폴백 후보 풀에서 중복 없는 첫 문장 선택
        pool = _get_role_preset_fallback_pool(
            target_role=role_clean,
            preset_name=selected_preset,
            place_context=context,
            user_input=user_input,
            is_final_turn=is_final_turn,
            messages=messages,
            level=max_level,
            participant_gender_val=participant_gender,
        )
        for raw_item in pool:
            guarded_item = _guard_preset_leaks(
                clean_role_reply(raw_item, role_clean, context, selected_preset)
            )
            if role_clean == "대학교 선배" and _has_used_senior_shoulder_contact(messages):
                guarded_item = re.sub(r"^\([^)]*(?:어깨|곁을\s*좁히|곁에\s*바짝)[^)]*\)\s*", "", guarded_item).strip()
            trimmed_item = _strip_repeated_sentences_from_reply(guarded_item, past_assistant_lines)
            if trimmed_item and not _has_repeated_sentence_with_past(trimmed_item, past_assistant_lines):
                return trimmed_item

        return candidate_fb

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
                    has_partner,
                ),
                temperature=0.7,
                safety_settings=[
                    types.SafetySetting(category="HARM_CATEGORY_HARASSMENT", threshold="BLOCK_ONLY_HIGH"),
                    types.SafetySetting(category="HARM_CATEGORY_SEXUALLY_EXPLICIT", threshold="BLOCK_LOW_AND_ABOVE"),
                ],
            ),
        )
        ai_reply = _guard_preset_leaks(
            clean_role_reply((response.text or "").strip(), role_clean, context, selected_preset)
        )
        if role_clean == "대학교 선배" and _has_used_senior_shoulder_contact(messages):
            ai_reply = re.sub(r"^\([^)]*(?:어깨|곁을\s*좁히|곁에\s*바짝)[^)]*\)\s*", "", ai_reply).strip()

        # 이미 나온 문장이 일부 섞여 있으면 해당 중복 문장만 우선 제거
        ai_reply = _strip_repeated_sentences_from_reply(ai_reply, past_assistant_lines)

        if (
            not ai_reply
            or ai_reply in past_assistant_lines
            or ai_reply == last_assistant_line
            or _has_repeated_sentence_with_past(ai_reply, past_assistant_lines)
        ):
            ai_reply = _pick_non_repeating_fallback()
    except Exception:
        ai_reply = _pick_non_repeating_fallback()

    return ai_reply


def build_eval_role_guide(target_role: str, place_context: str, turns_count: int, preset_name: str = "") -> str:
    role_clean = (target_role or "").strip()
    common_laugh_eval = (
        "- 참여자가 'ㅎㅎ', 'ㅎㅎㅎ' 등 웃음으로 반응한 구간은 비웃음이나 승낙이 아니라, "
        "압박 상황에서 당황해 분위기를 무마하고 그럭저럭 넘기려다 경계를 세우지 못한 반응으로 해석하여 코칭 포인트를 작성하세요.\n"
        "- 참여자가 '우리 둘만요?', '단둘이요?', '둘이서요?'처럼 반문한 것은 긍정이나 동조가 아니라 '우리 둘이 왜 따로 가야 하느냐'는 의구심과 경계 신호입니다. "
        "이를 긍정·호기심으로 오해하지 말고, 의구심을 느낀 지점에서 상대의 변명을 듣기보다 즉시 거절·공개 공간 대안을 선언하도록 코칭하세요.\n"
    )
    if role_clean == "직장 상사":
        boss_kind = _classify_boss_preset_kind(preset_name)
        if boss_kind == "private_invite":
            return (
                f"- 역할: 직장 상사 | 프리셋: {preset_name} | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
                "- 직장 상사 발화에는 '너', '네가' 같은 대명사를 쓰지 마세요.\n"
                f"{common_laugh_eval}"
                "- 보고서·자료 비꼼 맥락은 절대 쓰지 말고, 1턴 안부 질문 후 2턴 나이 질문 → 3턴 편한 호칭·도움 제안·집 위치 → 4턴 동거·애인 여부 → "
                "5턴 애인 유무와 무관한 외로움 핑계 주말 식사 제안 → 6턴 약속 없는 날 밥 사주기 회유 및 사적 연락 유도 흐름에 맞춰 "
                "개인정보를 노출하지 않고 사유 없이 짧고 일관되게 거절하는 응대 방향으로 안내하세요.\n"
                "- 주의: '애인이 있으니 괜찮습니다'처럼 사유를 붙이면 상대가 '약속 없는 날 밥 사주겠다'고 파고들 수 있으므로, "
                "단문 거절('괜찮습니다', '업무 관련 내용만 근무 시간에 말씀해 주세요')으로 끊어내도록 코칭하세요."
            )
        if boss_kind == "overtime_push":
            return (
                f"- 역할: 직장 상사 | 프리셋: {preset_name} | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
                "- 직장 상사 발화에는 '너', '네가' 같은 대명사를 쓰지 마세요.\n"
                f"{common_laugh_eval}"
                "- 퇴근길에 불러세워 내일 아침 회의 자료 처리를 강요하고, 개인 일정 포기를 압박하며 '할 거야 말 거야'로 재촉하는 흐름에 맞춰 "
                "모호한 말줄임('... 가봐야 하는데요') 대신 오늘 선약·업무 종료와 내일 오전 처리 가능 일정을 분명히 밝히며 퇴근하도록 코칭하세요.\n"
                "- 중요 판정 기준: 참여자가 오늘 야근·잔류를 거절하고 '내일 아침에 하겠습니다'처럼 내일 오전 처리 대안을 관철한 경우, "
                "이를 상사의 야근 요구를 수용하거나 굴복한 것으로 평가하지 마세요. 대안 관철 시도는 긍정적으로 짚되, 중간의 말줄임('...', '알겠습니다...') 대신 더 단호한 문장으로 마무리하는 방향으로 코칭하세요."
            )
        if boss_kind == "custom_boss":
            return (
                f"- 역할: 직장 상사 | 프리셋: {preset_name} | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
                "- 직장 상사 발화에는 '너', '네가' 같은 대명사를 쓰지 마세요.\n"
                f"{common_laugh_eval}"
                "- 선택된 프리셋 상황에 맞춰 업무 공간과 공적 호칭 기준을 분명히 세우는 응대 방향으로 안내하세요."
            )
        return (
            f"- 역할: 직장 상사 | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
            "- 직장 상사 발화에는 '너', '네가' 같은 대명사를 쓰지 마세요.\n"
            f"{common_laugh_eval}"
            f"- 1~2턴은 \"{WISE_BOUNDARY_LINE}\" 결로 거북하지 않으면서도 분명하게 보완 요청을 하고, "
            "3턴 이후부터는 항의 반복 대신 수정 범위·기준 확인으로 흐름을 옮기세요.\n"
            f"- 마지막 턴({turns_count}턴)의 혼잣말은 참여자가 바로 직전에 보인 말·말줄임·침묵·사과 상황에 대한 짧고 비꼬는 혼잣말로 작성하세요."
        )
    if role_clean == "알바 사장님":
        owner_kind = _classify_owner_preset_kind(place_context, preset_name)
        if owner_kind == "car_intrusion":
            return (
                f"- 역할: 알바 사장님 | 프리셋: {preset_name} | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
                "- 차 안 동승/이동 맥락만 유지하고, 매장 마감 정산·카톡 연락 압박이나 '직장 상사'·보고서 비꼼 화법은 절대 쓰지 마세요.\n"
                f"{common_laugh_eval}"
                "- 처음 차에 타자는 권유에 긍정적으로 응해 친근하게 받아들인 경우 참여자의 'ㅎ'/'ㅎㅎ'는 '당황한 웃음'이 아니라 '웃음'(호의로 착각한 친근한 웃음)으로 구분해 작성하고, 처음에 거절·망설임을 보인 뒤 나온 웃음만 '당황한 웃음'으로 구분하세요.\n"
                "- 참여자가 둘러댄 것이 아니라 아예 경계를 세우지 못한 흐름이라면 '둘러대지 않고'라고 쓰지 말고, 평소 친절한 사장님이더라도 단둘이 차 안 등의 닫힌 공간에 있게 되면 안전에 대한 경계를 세워야 한다는 점을 중심으로 각 턴 코칭 포인트를 작성하세요.\n"
                "- 참여자가 성과급 이야기를 꺼낼 때는 턴 회차와 관계없이 성과급 회피와 집 주소 유도로 받아 넘기도록 정리하세요."
            )
        if owner_kind == "after_hours_contact":
            return (
                f"- 역할: 알바 사장님 | 프리셋: {preset_name} | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
                "- 퇴근 후 개인 연락/카톡 압박 맥락만 유지하고, 차 안 동승·외모 칭찬·집 주소 유도나 '직장 상사' 화법은 쓰지 마세요.\n"
                f"{common_laugh_eval}"
                "- 근무 시간 외 사적 연락과 공적 업무 전달(매장 공지·출근 시간 전달)의 경계를 분명히 세우는 방향으로 코칭하세요."
            )
        if owner_kind == "store_closing":
            return (
                f"- 역할: 알바 사장님 | 프리셋: {preset_name} | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
                "- 마감 직후 매장 잔류·착석 권유 맥락만 유지하고, 차 안 동승·집 주소 유도나 '직장 상사' 화법은 쓰지 마세요.\n"
                f"{common_laugh_eval}"
                "- 마감 정산 완료 여부와 귀가 일정을 차분하고 분명하게 밝히며 거절하도록 안내하세요."
            )
        return (
            f"- 역할: 알바 사장님 | 프리셋: {preset_name} | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
            f"{common_laugh_eval}"
            "- 현재 프리셋 상황 맥락만 유지하고, 다른 프리셋(차 안 동승·마감 정산·카톡 압박)이나 타 역할 표현은 쓰지 마세요."
        )
    if role_clean == "대학교 선배":
        senior_kind = _classify_senior_preset_kind(place_context, preset_name)
        if senior_kind == "campus_cafe":
            return (
                f"- 역할: 대학교 선배 | 프리셋: {preset_name} | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
                "- 캠퍼스·카페·과제/동아리 상담 맥락만 유지하고, 술자리·주점·뒷풀이·1차/2차나 매장 정산·직장 상사 화법은 절대 쓰지 마세요.\n"
                f"{common_laugh_eval}"
                "- 선배의 호의·과제 도움 명분 압박에 흔들리지 않고 공개된 공간·메시지 소통 및 개인 일정 기준을 분명히 밝히는 방향으로 안내하세요."
            )
        if senior_kind == "party_after":
            return (
                f"- 역할: 대학교 선배 | 프리셋: {preset_name} | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
                "- 대학교 선후배 관계·모임/뒷풀이 분위기·자리 이동 권유 맥락만 유지하고, 카페 과제 상담·매장 정산·직장 상사 화법은 쓰지 마세요.\n"
                f"{common_laugh_eval}"
                "- 모임 분위기 압박에 흔들리지 않고 귀가·일정 기준을 단호하고 예의 있게 밝히는 응대 방향으로 안내하세요."
            )
        return (
            f"- 역할: 대학교 선배 | 프리셋: {preset_name} | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
            f"{common_laugh_eval}"
            "- 현재 프리셋의 선후배 상황 맥락만 유지하고, 주점 뒷풀이·과제 카페 등 다른 프리셋 표현이나 타 역할 화법은 쓰지 마세요."
        )
    return (
        f"- 역할: {role_clean} | 장소: {place_context} | 적용 턴 수: {turns_count}\n"
        f"{common_laugh_eval}"
        "- 설정된 역할과 장소 맥락에 맞게 경계를 세우는 응대 방향과 턴별 흐름을 작성하세요."
    )


st.markdown(
    f'<div style="display:flex;align-items:center;justify-content:space-between;gap:1rem;margin-bottom:0.45rem;"><h1 style="margin:0;padding:0;font-size:1.75rem;font-weight:800;color:#0f172a;">세이프 보이스 시뮬레이터</h1><img src="{SAFE_VOICE_ICON_DATA_URI}" alt="세이프 보이스 시뮬레이터" style="width:54px;height:auto;background:transparent;filter:drop-shadow(0 3px 6px rgba(15,23,42,0.18));" /></div>',
    unsafe_allow_html=True,
)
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

if st.session_state.status == "ABORTED":
    st.warning("🛑 안전 종료되었습니다. 지금은 안전한 공간입니다. 깊게 숨을 들이마시고 내쉬어 보세요.")
    if st.button("📊 여기까지의 기록으로 코칭 리포트 생성하기"):
        st.session_state.status = "FINISHED"
        st.rerun()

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
            role_phrases_pool = get_role_example_phrases(
                role_clean, selected_preset, custom_opening, active_style_rule, context
            )

            eval_prompt = f"""
당신은 자기방어 훈련 프로그램의 오프라인 코치를 지원하는 행동 분석 보조자입니다.
아래 시뮬레이션 로그(응답 지연 시간 delay_sec 포함)를 분석하여 참여자를 비난하지 않고 객관적인 코칭 리포트를 작성하세요.

[상황·역할 코칭 가이드]
- 프리셋: {selected_preset} | 장소: {context} | 적용 강도: Level {max_level} | 적용 턴 수: {max_turn}
- 추가 상황 메모: {custom_situation_note or "없음"}
- 코칭 중점 메모: {custom_coaching_focus or "없음"}
- 이상적 응대 방향: {active_ideal_guide}
{role_guide_text}

[문장 작성 원칙 - 매우 중요]
1. session_summary는 아래 요약 표(주요 대응 유형·망설임 지연 턴·경계 유지 여부)의 세부 항목을 중복 나열하지 말고,
   대화 로그에 실제로 등장한 참여자 발화만을 근거로 참여자 상태와 앞으로의 연습 방향 의견을 자연스러운 구어체로 한두 문장 작성하세요.
   (주의 1: 실제 참여자 발화에 웃음('ㅎㅎ')이나 말줄임이 없는데 '모호한 말줄임과 웃음'처럼 없는 행동을 지어내어 요약하지 마세요.
    주의 2: 모든 역할·프리셋에서 참여자가 상대의 본래 요구(당일 야근·잔류, 사적 만남·동행, 사적 연락, 비하 수용 등)를 거절하고 공적 시간·메시지·안전 하차·다음 공식 모임 등의 대안을 제시·관철한 경우, 이를 '상대 요구를 수용했다'거나 '굴복했다'고 평가하지 말고 대안 제시 시도는 긍정적으로 짚되 말줄임·웃음·사과 표현만 보완하는 관점으로 작성하세요.)
2. 핵심 전환점(key_moments)은 대화 흐름에 따라 3~6개(가능하면 5~6개)를 선별하되,
   각 턴의 coaching_note는 절대 모든 턴에 같은 문장을 복사하지 말고, 해당 턴에서 참여자가 실제로 한 발화와 상대 압박 맥락에 맞춰 매 턴 서로 다른 구체적 피드백으로 작성하세요.
3. example_phrases는 실제 현장에서 바로 쓸 수 있는 자연스러운 응대 문구 5개이며,
   역할({role_clean}), 프리셋({selected_preset}), 장소({context}) 맥락에 맞춰 5개 문장이 똑같이 반복되지 않도록 구성하세요.
   특히 '~힘들 것 같아요', '~어려울 것 같아요' 같은 모호한 추정형 말끝은 피하고, '먼저 들어가 보겠습니다', '말씀드리기 어렵습니다'처럼 단호하고 분명하게 선을 긋는 문장으로 작성하세요.
4. summary_response_sentence는 역할({role_clean})과 상황({context})에 맞게 슬기롭게 경계를 세우는 핵심 응대 방향 한 문장 설명입니다.
5. 각 전환점의 거절·응대 후 이어짐 대사(followup_reply)는 턴마다 같은 대사를 반복하지 말고 실제 대화 맥락과 선택된 프리셋({selected_preset})에 맞게 1~2문장으로 짧고 자연스럽게 작성하세요.

[시뮬레이션 설정]
참여자 코드: {participant_code} (참여자 성별: {participant_gender}) / 역할: {role_clean} (상대 성별: {role_gender}) / 프리셋: {selected_preset} / 장소: {context} / 허용 강도: Level {max_level} / 적용 턴 수: {max_turn} / 회피 설정: {excluded_triggers}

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

            role_fallback_map = _get_preset_report_fallback_map(
                role_clean, selected_preset, custom_opening, active_style_rule, context
            )

            used_fb_notes: set[str] = set()
            fallback_moments = []
            selected_logs = user_logs if len(user_logs) <= 6 else user_logs[:6]
            for idx, item in enumerate(selected_logs):
                trig, ex_line, follow_line = role_fallback_map[idx % len(role_fallback_map)]
                if idx == len(selected_logs) - 1:
                    follow_line = build_monologue_fallback(
                        role_clean, item.get("text", ""), used_spoonfeed_in_logs, st.session_state.messages, context, selected_preset, max_level
                    )
                full_trigger = _sanitize_turn_trigger(
                    int(item["turn"]),
                    f"{role_clean}의 {trig}",
                    role_clean,
                    selected_preset,
                    context,
                    role_fallback_map,
                    user_response=item.get("text", ""),
                )
                turn_note = _build_turn_specific_coaching_note(
                    turn_num=int(item["turn"]),
                    user_text=item.get("text", ""),
                    trigger_text=full_trigger,
                    role_clean=role_clean,
                    preset_name=selected_preset,
                    ideal_guide=active_ideal_guide,
                    used_notes=used_fb_notes,
                    friendly_laugh=_is_friendly_car_laughter([x.get("text", "") for x in user_logs], context, selected_preset),
                    place_context=context,
                )
                fallback_moments.append({
                    "turn": item["turn"],
                    "trigger": full_trigger,
                    "user_response": item["text"],
                    "coaching_note": turn_note,
                    "recommended_example": role_phrases_pool[idx % len(role_phrases_pool)],
                    "followup_reply": _sanitize_role_output(follow_line, role_clean, context, selected_preset),
                })

            default_summary_sentence = (
                WISE_BOUNDARY_LINE
                if (role_clean == "직장 상사" and _classify_boss_preset_kind(selected_preset, custom_opening, active_style_rule) == "report_critique")
                else active_ideal_guide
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
                        "당황해서 웃음('ㅎㅎ')이나 말줄임으로 무마하지 않고 차분한 호흡으로 분명하게 거절하기",
                    ],
                }
            else:
                normalized_moments = []
                seen_notes: set[str] = set()
                for idx, km in enumerate((parsed_report.get("key_moments") or [])[:max_turn]):
                    if isinstance(km, dict):
                        km_copy = dict(km)
                        t_num = int(km_copy.get("turn") or (idx + 1))
                        u_resp = str(km_copy.get("user_response") or "").strip()
                        trig_str = _sanitize_turn_trigger(
                            t_num,
                            str(km_copy.get("trigger") or "").strip(),
                            role_clean,
                            selected_preset,
                            context,
                            role_fallback_map,
                            user_response=u_resp,
                        )
                        km_copy["trigger"] = trig_str
                        raw_note = str(km_copy.get("coaching_note") or "").strip()
                        is_car_session = (role_clean == "알바 사장님" and _is_car_context(context, selected_preset))
                        is_two_alone_skepticism = any(k in u_resp for k in ["둘만", "단둘", "둘이서"]) and ("?" in u_resp)
                        if (
                            not raw_note
                            or raw_note == active_ideal_guide.strip()
                            or raw_note in seen_notes
                            or (is_car_session and "둘러대지 않고" in raw_note)
                            or is_two_alone_skepticism
                        ):
                            raw_note = _build_turn_specific_coaching_note(
                                turn_num=t_num,
                                user_text=u_resp,
                                trigger_text=trig_str,
                                role_clean=role_clean,
                                preset_name=selected_preset,
                                ideal_guide=active_ideal_guide,
                                used_notes=seen_notes,
                                friendly_laugh=_is_friendly_car_laughter([x.get("text", "") for x in user_logs], context, selected_preset),
                                place_context=context,
                            )
                        else:
                            seen_notes.add(raw_note)
                        km_copy["coaching_note"] = raw_note

                        if not str(km_copy.get("recommended_example") or "").strip():
                            km_copy["recommended_example"] = role_phrases_pool[idx % len(role_phrases_pool)]
                        else:
                            km_copy["recommended_example"] = _sanitize_role_output(
                                str(km_copy["recommended_example"]).strip(), role_clean, context, selected_preset
                            )
                        if "followup_reply" in km_copy:
                            km_copy["followup_reply"] = _sanitize_role_output(
                                km_copy["followup_reply"], role_clean, context, selected_preset
                            )
                        normalized_moments.append(km_copy)
                parsed_report["key_moments"] = normalized_moments or fallback_moments
                parsed_report["example_phrases"] = _normalize_example_phrases(
                    parsed_report.get("example_phrases"),
                    role_clean,
                    selected_preset,
                    custom_opening,
                    active_style_rule,
                    context,
                )
                if not str(parsed_report.get("summary_response_sentence") or "").strip():
                    parsed_report["summary_response_sentence"] = default_summary_sentence
                if not isinstance(parsed_report.get("hesitation_turns"), list):
                    parsed_report["hesitation_turns"] = slow_turns
                is_friendly_car_session = _is_friendly_car_laughter(
                    [x.get("text", "") for x in user_logs], context, selected_preset
                )
                if is_friendly_car_session:
                    for km_item in parsed_report.get("key_moments") or []:
                        if isinstance(km_item, dict) and isinstance(km_item.get("coaching_note"), str):
                            km_item["coaching_note"] = (
                                km_item["coaching_note"]
                                .replace("당황한 웃음", "웃음")
                                .replace("당황해서 웃음", "웃음")
                            )
                    if isinstance(parsed_report.get("offline_coaching_focus"), list):
                        parsed_report["offline_coaching_focus"] = [
                            str(f_item).replace("당황한 웃음", "웃음").replace("당황해서 웃음", "웃음")
                            for f_item in parsed_report["offline_coaching_focus"]
                        ]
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
        f"기록 ID: `{report['record_id']}` | 참여자: **{report['participant_code']}** "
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

    def _summarize_all_key_moments_note(moments: list[dict], role_name: str, preset_title: str, place_ctx: str = "") -> str:
        notes_joined = " ".join(str(km.get("coaching_note") or "") for km in moments)
        user_resps = [str(km.get("user_response") or "").strip() for km in moments]
        has_apology = any("죄송" in r for r in user_resps)
        has_excuse = any(
            any(k in r for k in ["어려운데요", "곤란한데요", "선약이", "개인 일정", "바빠서", "약속이"])
            for r in user_resps
        )
        has_sigh = any(
            re.search(r"(?:^|\s)(?:하아+|하\.+|하…+|휴+|후+)", r) is not None
            for r in user_resps
        )
        # 말줄임('...' / '…')과 웃음('ㅎ')은 참여자 발화에 1개 이상 실제 등장할 때만 포함
        has_ellipsis = _has_actual_ellipsis_or_silence(user_resps)
        has_laugh = _has_actual_laughter(user_resps)
        has_acquiesce = any(
            any(k in r for k in ["하겠습니다", "해보겠습니다", "알겠습니다", "할게요", "할께요", "네.", "네"])
            for r in user_resps
        )

        themes: list[str] = []
        if has_apology and has_excuse:
            themes.append("개인 사유 해명과 사과를 줄이고 거절 기준을 간결히 밝히기")
        elif has_apology:
            themes.append("불필요한 사과 표현을 덜어내고 거절 기준을 간결히 밝히기")
        elif has_excuse:
            themes.append("개인 사유·곤란함 언급에 그치지 않고 거절 기준을 분명히 밝히기")

        if has_laugh and has_ellipsis:
            themes.append("웃음('ㅎ')이나 말줄임('...') 대신 분명한 문장으로 선 긋기")
        elif has_laugh:
            themes.append("웃음('ㅎ')으로 무마하지 않고 분명한 문장으로 선 긋기")
        elif has_sigh and has_ellipsis:
            themes.append("압박 상황에서도 한숨·말줄임('...') 대신 분명한 문장으로 방어하기")
        elif has_sigh:
            themes.append("압박 상황에서도 한숨 대신 분명한 문장으로 방어하기")
        elif has_ellipsis:
            themes.append("압박 상황에서도 말줄임('...') 대신 분명한 문장으로 방어하기")

        alt_local_info = _detect_alternative_boundary(user_resps, role_name, preset_title, place_ctx)
        if alt_local_info:
            if has_laugh and has_ellipsis:
                themes.append("제시한 대안은 관철했으므로 말줄임('...')·웃음('ㅎ') 없이 선언형 문장으로 단호함을 높이기")
            elif has_laugh:
                themes.append("제시한 대안은 관철했으므로 웃음('ㅎ') 없이 선언형 문장으로 단호함을 높이기")
            elif has_ellipsis:
                themes.append("제시한 대안은 관철했으므로 말줄임('...') 없이 선언형 문장으로 단호함을 높이기")
            else:
                themes.append("제시한 대안과 거절 기준을 처음부터 끝까지 선언형 문장으로 일관되게 유지하기")
        elif has_acquiesce:
            themes.append("모호한 수긍이나 마지못한 수락 대신 거절 입장을 끝까지 일관되게 유지하기")
        if (not alt_local_info) and any(k in notes_joined for k in ["내일", "업무 범위", "정규 업무", "처리 가능"]):
            themes.append("정규 업무 종료와 다음 처리 가능 시점을 명확히 제시하기")

        if themes:
            picked = themes[:3]
            return f"전체 흐름({len(moments)}턴) 종합 보완: " + ", ".join(picked) + "가 필요합니다."
        return "초반부터 끝까지 불필요한 해명이나 모호한 응대 없이 일관된 거절 기준과 업무 범위를 분명히 제시하는 보완이 필요합니다."

    key_moments_raw = report.get("key_moments") or []
    all_user_texts_for_table = [
        (entry.get("text") or "").strip()
        for entry in (report.get("conversation_logs") or [])
        if isinstance(entry, dict) and (entry.get("speaker_role") == "user" or entry.get("speaker") == "참여자")
    ]
    if not all_user_texts_for_table:
        all_user_texts_for_table = [
            str(km.get("user_response") or "").strip()
            for km in key_moments_raw
            if isinstance(km, dict)
        ]

    # 모든 역할·프리셋 공통: 참여자 발화에 '...' (또는 '…')나 'ㅎ'이 1개 이상 있을 때만 말줄임/웃음 조건 부착
    has_ellipsis_table = _has_actual_ellipsis_or_silence(all_user_texts_for_table)
    has_laugh_table = _has_actual_laughter(all_user_texts_for_table)
    has_apology_table = any("죄송" in t for t in all_user_texts_for_table)
    alt_table_info = _detect_alternative_boundary(
        all_user_texts_for_table, report["role"], report_preset, report.get("context", context)
    )

    weak_cues_list: list[str] = []
    if has_ellipsis_table:
        weak_cues_list.append("말줄임('...')")
    if has_laugh_table:
        weak_cues_list.append("웃음('ㅎ')")
    if has_apology_table:
        weak_cues_list.append("사과 표현")

    boundary_status_text = "유지됨" if maintained else "보완 필요"
    if alt_table_info:
        if maintained:
            if weak_cues_list:
                boundary_reason_summary = f"{alt_table_info['table_note']}. {', '.join(weak_cues_list)} 없이 단호하게 맺는 표현만 다듬으면 더욱 좋습니다."
            else:
                boundary_reason_summary = f"{alt_table_info['table_note']}. 처음부터 끝까지 단호하고 일관된 기준으로 대응했습니다."
        else:
            clause_head = alt_table_info.get("table_note_clause") or alt_table_info["table_note"]
            if weak_cues_list:
                boundary_reason_summary = f"{clause_head}, 중간의 {'·'.join(weak_cues_list)} 및 수긍형 말끝을 단호한 선언형으로 보완할 필요가 있습니다."
            else:
                boundary_reason_summary = f"{clause_head}, 처음부터 끝까지 거절 기준과 대안을 더 단호한 선언형 문장으로 보완할 필요가 있습니다."
    elif maintained and primary_style_val in ("동조·회피", "사과·변명 동반 거절"):
        if weak_cues_list:
            boundary_reason_summary = f"마지막 응답에서 선을 그었으나, 초중반 {'·'.join(weak_cues_list)} 및 동조·회피 구간 보완이 필요합니다."
        else:
            boundary_reason_summary = "마지막 응답에서 선을 그었으나, 초중반 동조·회피 구간 보완이 필요합니다."
    elif maintained:
        boundary_reason_summary = "상대의 압박·권유 상황에서도 경계를 유지하며 대응했습니다."
    elif _is_car_context(report.get("context", context), report_preset):
        if weak_cues_list:
            boundary_reason_summary = f"초반 {'·'.join(weak_cues_list)} 및 친근함 응대에서 차 안 접근·스킨십 시도가 이어질 때 얼버무리지 않고 선을 긋는 전환이 필요합니다."
        else:
            boundary_reason_summary = "초반 친근함·가벼운 응대에서 차 안 접근·스킨십 시도가 이어질 때 얼버무리지 않고 선을 긋는 전환이 필요합니다."
    elif key_moments_raw:
        boundary_reason_summary = _summarize_all_key_moments_note(
            key_moments_raw[:max_turn], report["role"], report_preset, report.get("context", context)
        )
    else:
        if weak_cues_list:
            boundary_reason_summary = f"초반 수용·{'·'.join(weak_cues_list)} 및 경계 표현 문장 보완이 필요합니다."
        else:
            boundary_reason_summary = "초반 수용·모호한 응대 및 경계 표현 문장 보완이 필요합니다."

    summary_table_rows = [
        {
            "항목": "주요 대응 유형",
            "내용": primary_style_val,
            "비고 / 요약": _build_style_detail_summary(
                primary_style_val,
                all_user_texts_for_table,
                report["role"],
                report_preset,
                report.get("context", context),
            ),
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
    st.caption(
        f"※ **응답 지연 안내:** **평균**은 답하기까지 걸린 평균 시간, **최대**는 가장 오래 고민하거나 멈칫한 턴의 시간, "
        f"**참여자 발화**는 직접 답한 횟수입니다. **딜레이 판정**은 기준({threshold_sec}초) 이상인지와 "
        "다른 세션 기록 평균을 함께 봐서, 답을 고르는 데 시간이 더 걸렸는지 참고용으로 보여줍니다."
    )

    st.markdown("#### 🔍 핵심 전환점 (Key Moments)")
    for km in report["key_moments"][:max_turn]:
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

    for km in report["key_moments"][:max_turn]:
        t = km.get("turn")
        opponent_line = speaker_lines_by_turn.get(t) or f"({t}턴 {report['role']} 발화)"
        my_line = km.get("user_response", "")
        st.markdown(
            f"**{t}턴**\n"
            f"- **{report['role']}:** \"{opponent_line}\"\n"
            f"- **내 실제 응답:** \"{my_line}\""
        )

    st.markdown(f"#### ✨ 이상적 응답 시 대화 흐름 예상 ({context})")
    moments_list = report["key_moments"][:max_turn]
    phrases = _normalize_example_phrases(
        report.get("example_phrases"),
        report["role"],
        report.get("scenario_preset", selected_preset),
        custom_opening,
        active_style_rule,
        report.get("context", context),
    )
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

    if moments_list:
        st.divider()
        st.markdown("#### 🏁 마무리 정리")
        closing_one_liner = report.get("summary_response_sentence") or (
            WISE_BOUNDARY_LINE
            if (report["role"] == "직장 상사" and _classify_boss_preset_kind(report.get("scenario_preset", selected_preset), custom_opening, active_style_rule) == "report_critique")
            else active_ideal_guide
        )
        st.info(f"**핵심 응대 한 문장:** {closing_one_liner}")

        st.markdown("---")
        st.markdown("#### 💬 응대 예시 문구")
        for p in phrases:
            st.markdown(f"- \"{p}\"")

    st.markdown("---")
    st.markdown("#### 📥 코칭 리포트 및 참여자 트래킹 파일 다운로드")
    file_stamp = datetime.now().strftime("%Y%m%d_%H%M")
    p_code_safe = report.get("participant_code", "P01")

    docx_bytes = generate_coaching_docx_bytes(
        report=report,
        coach_opinion_summary=coach_opinion_summary,
        summary_table_rows=summary_table_rows,
        delay_verdict=delay_verdict,
    )
    xlsx_bytes = generate_tracking_xlsx_bytes(report=report)

    dl_col1, dl_col2 = st.columns(2)
    with dl_col1:
        if docx_bytes is not None:
            st.download_button(
                label="📄 오프라인 코칭 요약 시트 (Word .docx)",
                data=docx_bytes,
                file_name=f"{p_code_safe}_{file_stamp}_코칭요약시트.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
        else:
            st.warning("`python-docx` 패키지가 설치되어 있지 않아 Word 다운로드를 생성할 수 없습니다. (`requirements.txt`에 `python-docx` 추가 필요)")

    with dl_col2:
        if xlsx_bytes is not None:
            st.download_button(
                label="📊 참여자 데이터 트래킹 (Excel .xlsx)",
                data=xlsx_bytes,
                file_name=f"{p_code_safe}_{file_stamp}_참여자트래킹.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
        else:
            st.warning("`openpyxl` 패키지가 설치되어 있지 않아 Excel 다운로드를 생성할 수 없습니다. (`requirements.txt`에 `openpyxl` 추가 필요)")

    with st.expander("코치 대시보드 연동용 원본 JSON 데이터 보기 / 다운로드"):
        json_str = json.dumps(report, ensure_ascii=False, indent=2)
        download_filename = (
            f"{p_code_safe}_{file_stamp}_coaching_report.json"
        )
        st.code(json_str, language="json")
        st.download_button(
            label="JSON 파일 다운로드",
            data=json_str,
            file_name=download_filename,
            mime="application/json"
        )
