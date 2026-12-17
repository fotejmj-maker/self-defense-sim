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

# ※ 이 아래에 기존 coach_dashboard.py의 나머지 코드(st.set_page_config 줄 제외)를 그대로 붙여넣으세요.
# 기존 리포트 JSON 불러오기, 참여자 필터, 세션 이력 표/CSV 다운로드, 딜레이/침묵 분석, 코치 메모 저장/삭제, JSON 통합 내보내기 기능이 그대로 작동합니다.
st.title("🧭 오프라인 코칭 대시보드 (관리자)")
st.caption("인증이 완료되었습니다. 기존 coach_dashboard.py의 본문 로직을 이 아래에 유지하세요.")
