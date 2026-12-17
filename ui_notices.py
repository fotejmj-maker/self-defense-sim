import streamlit as st


def render_privacy_notice_expander() -> None:
    """① 이름 입력란 바로 아래에 넣는 개인정보 보호 및 국내/해외 저장소 안내"""
    with st.expander("🔒 개인정보 수집 및 국외 저장 안내"):
        st.markdown(
            """
            - **수집 목적**: 시뮬레이터 대화 진행 및 결과 코칭 시트 생성
            - **수집 항목**: 입력한 이름(또는 별칭), 대화 기록
            - **저장 및 처리 안내**: 본 서비스는 클라우드 기반 인프라(Streamlit, AI API 등)를 사용하며,
              입력하신 데이터는 **국내 또는 해외 서버에 저장·처리될 수 있습니다.**
            - 민감한 개인정보(실명, 연락처, 주소 등) 입력이 부담스러우신 경우 **별칭 또는 이니셜** 사용을 권장합니다.
            """
        )


def render_limitations_and_copyright_footer() -> None:
    """사용자 페이지 맨 하단에 넣는 시뮬레이터 한계 안내 및 지적재산권(Copyright) 표기"""
    st.divider()

    # 시뮬레이터의 한계 및 오프라인 심화 학습 안내
    st.info(
        """
        **⚠️ 시뮬레이터 이용 시 유의사항 및 한계 안내**

        - 본 프로그램은 **AI와의 가상 대화 연습**으로, 실제 대면 상황의 분위기·감정·위협 요소와 다를 수 있습니다.
        - AI가 생성하는 반응과 코칭 문장은 연습을 돕기 위한 **참고 자료**이며, 법적·의학적·심리적 전문 판단을 대신하지 않습니다.
        - 실제 상황에 적용할 수 있는 보다 깊이 있는 경계 설정 연습과 피드백은 **전문가와 함께하는 오프라인 교육·워크숍**에서 심화 학습하시기를 권장합니다.
        """
    )

    # 지적재산권(Copyright) 표기
    st.markdown(
        """
        <div style="text-align: center; color: #6B7280; font-size: 0.85rem; margin-top: 16px; line-height: 1.6;">
            © 2026 <strong>주식회사 포테 (FOTE · Feet On The Earth)</strong>. All rights reserved.<br>
            본 서비스의 시나리오, 문구, 구성 및 디자인에 대한 모든 지적재산권은 주식회사 포테에 있으며,
            무단 복제·배포·변형 및 상업적 이용을 금합니다.
        </div>
        """,
        unsafe_allow_html=True,
    )
