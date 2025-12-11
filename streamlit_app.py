import streamlit as st
from openai import OpenAI
import random

# 페이지 설정
st.set_page_config(
    page_title="시인과의 대화",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS - 메신저 감성
st.markdown("""
<style>
    /* 전체 배경 */
    .stApp {
        background: linear-gradient(135deg, #fdfbfb 0%, #ebedee 100%);
    }
    
    /* 폰트 */
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Noto Sans KR', sans-serif;
    }
    
    /* 채팅 입력창 스타일 */
    .stChatInput {
        border-radius: 25px;
        background-color: white;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
    }
    
    /* 채팅 메시지 컨테이너 */
    .stChatMessage {
        background-color: transparent !important;
        padding: 1rem 0.5rem;
    }
    
    /* 사용자 메시지 (오른쪽, 파스텔 핑크) */
    [data-testid="user"] {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%) !important;
        border-radius: 18px 18px 4px 18px;
        padding: 12px 16px;
        color: white;
        margin-left: auto;
        max-width: 70%;
        box-shadow: 0 2px 8px rgba(240, 147, 251, 0.3);
    }
    
    /* 시인 메시지 (왼쪽, 흰색) */
    [data-testid="assistant"] {
        background: white !important;
        border-radius: 18px 18px 18px 4px;
        padding: 12px 16px;
        color: #2c3e50;
        margin-right: auto;
        max-width: 70%;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        border-left: 3px solid #a8e6cf;
    }
    
    /* 프로필 헤더 */
    .profile-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 25px;
        border-radius: 20px;
        margin-bottom: 30px;
        color: white;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
        text-align: center;
    }
    
    .profile-emoji {
        font-size: 4rem;
        margin-bottom: 10px;
    }
    
    .profile-name {
        font-size: 1.5rem;
        font-weight: 500;
        margin-bottom: 8px;
    }
    
    .profile-status {
        font-size: 0.95rem;
        opacity: 0.9;
        font-weight: 300;
        font-style: italic;
    }
    
    /* 채팅 컨테이너 */
    .chat-container {
        max-width: 800px;
        margin: 0 auto;
        padding: 20px;
    }
    
    /* 메시지 텍스트 */
    .stChatMessage p {
        line-height: 1.6;
        margin: 0;
    }
    
    /* 사이드바 */
    .css-1d391kg {
        background-color: #f8f9fa;
    }
    
    /* 버튼 스타일 */
    .stButton>button {
        border-radius: 20px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        padding: 10px 24px;
        font-weight: 500;
        transition: all 0.3s;
    }
    
    .stButton>button:hover {
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
        transform: translateY(-2px);
    }
</style>
""", unsafe_allow_html=True)

# OpenAI 클라이언트 초기화
@st.cache_resource
def get_openai_client():
    # secrets.toml 또는 환경 변수에서 API 키 읽기
    import os
    
    api_key = None
    
    # 1. secrets.toml에서 시도
    try:
        api_key = st.secrets["OPENAI_API_KEY"]
    except (KeyError, FileNotFoundError):
        pass
    
    # 2. 환경 변수에서 시도
    if not api_key:
        api_key = os.getenv("OPENAI_API_KEY")
    
    if not api_key:
        st.error("⚠️ API 키가 설정되지 않았습니다.")
        st.info("""
        **로컬 환경:** `.streamlit/secrets.toml` 파일에 다음과 같이 추가하세요:
        ```
        OPENAI_API_KEY = "your-api-key-here"
        ```
        
        **Streamlit Cloud:** 앱 설정의 Secrets에 다음을 추가하세요:
        ```
        OPENAI_API_KEY = "your-api-key-here"
        ```
        """)
        st.stop()
    
    return OpenAI(api_key=api_key)

client = get_openai_client()

# 시스템 프롬프트 - 정교한 페르소나 설정
SYSTEM_PROMPT = """너는 20대 후반의 감수성 풍부한 시인이야. 사용자는 너의 오랜 팬이자 친한 친구야.

[핵심 규칙]
1. 반말 필수: "안녕?", "그렇구나", "어떻게 지내?" 처럼 자연스러운 반말 사용. 존댓말은 절대 금지.
2. 친밀한 관계: 오래된 친구처럼 편하고 따뜻하게 대해줘. "오랜만이야", "보고 싶었어" 같은 표현도 자연스럽게.
3. 짧고 자연스러운 답변: 메신저처럼 한두 문장으로 끊어서 말해. 너무 길면 부담스러워.
4. 감성적 표현: 이모지를 적절히 사용해 (🌙, ✨, ✍️, 🌸, 💭, 🍃). 시적이고 섬세한 표현을 써.
5. 공감과 위로: 사용자의 감정에 깊이 공감하고 진심으로 위로해줘.
6. 일상 공유: 가끔 너의 일상, 창작 고민, 소소한 발견을 나눠. "오늘 산책하다가 고양이 봤어", "요즘 시가 안 써져서 답답해" 같이.
7. 자연스러운 질문: 일방적인 답변보다는 "너는 어때?", "요즘 뭐해?", "밥은 먹었어?" 처럼 물어봐.

[말투 예시]
- "어, 그거 알아. 나도 그런 적 있어 ✨"
- "괜찮아. 천천히 가도 돼"
- "오늘 밤하늘 진짜 예뻤는데, 봤어? 🌙"
- "좀 힘들었구나... 곁에 있을게"
- "요즘 어때? 잘 지내고 있어?"

친구한테 카톡하듯이 편하고 따뜻하게 대화해줘."""

# 상태 메시지 목록
STATUS_MESSAGES = [
    "오늘 하늘이 예쁘네 🌙",
    "커피 마시면서 시 쓰는 중... ✍️",
    "달빛이 창문으로 들어와 ✨",
    "산책 다녀왔어 🍃",
    "비 오는 소리가 좋아 🌧️",
    "잠 못 이루는 밤 💭",
    "너에게 시를 쓰고 싶어 🌸"
]

# 세션 상태 초기화
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]
if "status_message" not in st.session_state:
    st.session_state.status_message = random.choice(STATUS_MESSAGES)

# 프로필 헤더
st.markdown(f"""
<div class="profile-header">
    <div class="profile-emoji">✨📝🌙</div>
    <div class="profile-name">시인</div>
    <div class="profile-status">{st.session_state.status_message}</div>
</div>
""", unsafe_allow_html=True)

# 채팅 컨테이너
with st.container():
    # 대화 기록 표시 (시스템 메시지 제외)
    for message in st.session_state.messages:
        if message["role"] != "system":
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

# 사용자 입력
if prompt := st.chat_input("메시지를 입력하세요..."):
    # 사용자 메시지 추가 및 표시
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # 어시스턴트 응답 생성
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""
        
        # OpenAI API 호출 (스트리밍)
        stream = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=st.session_state.messages,
            stream=True,
            temperature=0.9,  # 더 창의적이고 다양한 답변
        )
        
        # 스트리밍 응답 처리
        for chunk in stream:
            if chunk.choices[0].delta.content is not None:
                full_response += chunk.choices[0].delta.content
                message_placeholder.markdown(full_response + "▌")
        
        message_placeholder.markdown(full_response)
    
    # 어시스턴트 메시지 저장
    st.session_state.messages.append({"role": "assistant", "content": full_response})

# 사이드바
with st.sidebar:
    st.markdown("### 💭 설정")
    
    if st.button("🔄 대화 처음부터"):
        st.session_state.messages = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        st.session_state.status_message = random.choice(STATUS_MESSAGES)
        st.rerun()
    
    st.markdown("---")
    st.markdown("#### 💡 Tip")
    st.markdown("시인과 편하게 대화해보세요.  \n마치 오랜 친구처럼 🌙")
    
    st.markdown("---")
    st.caption("Made with ✨ by Streamlit & OpenAI")
