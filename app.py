import streamlit as st
import random
from difflib import SequenceMatcher
from streamlit_mic_recorder import speech_to_text

# --- 환경 설정 ---
st.set_page_config(page_title="건물주 영어 게임", page_icon="🏢", layout="centered")

st.markdown("""
    <style>
    .big-font { font-size:20px !important; font-weight: bold; }
    .floor-box {
        background-color: #E3F2FD; padding: 15px; margin: 5px;
        border-radius: 10px; text-align: center; font-size: 18px;
        font-weight: bold; border: 2px dashed #64B5F6;
    }
    .my-floor {
        background-color: #FFF9C4; padding: 15px; margin: 5px;
        border-radius: 10px; text-align: center; font-size: 18px;
        font-weight: bold; border: 2px solid #FBC02D;
    }
    </style>
""", unsafe_allow_html=True)

# --- 상가(장소) 데이터 ---
SHOPS = ["Bakery 🍞", "Toy Store 🧸", "Pet Shop 🐶", "Hospital 🏥", "Bookstore 📚", "Candy Shop 🍭"]
FLOOR_NAMES = {5: "fifth", 4: "fourth", 3: "third", 2: "second", 1: "first"}

# --- 핵심 기술: 접속한 모든 유저가 공유하는 서버 메모리 ---
@st.cache_resource
def get_server_rooms():
    return {} # {'방번호': {'p1': {'건물': {1:'Bakery'...}}, 'p2': {'건물': {...}}}}

server_rooms = get_server_rooms()

def init_session():
    if 'page' not in st.session_state:
        st.session_state.page = 'lobby'
    if 'room_code' not in st.session_state:
        st.session_state.room_code = ""
    if 'player_id' not in st.session_state:
        st.session_state.player_id = ""
    if 'my_building' not in st.session_state:
        st.session_state.my_building = {}

init_session()

# --- 화면 1: 로비 (방 접속) ---
def show_lobby():
    st.title("🏢 꼬마 빌딩 건물주 게임")
    st.write("짝꿍과 같은 **방 번호**를 입력하고 접속하세요!")
    
    room_code = st.text_input("🔑 방 번호 (예: 1004)", max_chars=4)
    player_id = st.radio("당신은 누구인가요?", ["Player 1", "Player 2"])
    
    if st.button("🚀 게임 방 입장"):
        if room_code:
            st.session_state.room_code = room_code
            st.session_state.player_id = "p1" if player_id == "Player 1" else "p2"
            
            # 서버에 방이 없으면 생성
            if room_code not in server_rooms:
                server_rooms[room_code] = {'p1': {'building': {}}, 'p2': {'building': {}}}
            
            st.session_state.page = 'build'
            st.rerun()
        else:
            st.warning("방 번호를 입력해주세요!")

# --- 화면 2: 내 건물 설계하기 ---
def show_build_screen():
    st.title("🏗️ 내 빌딩 건축하기")
    st.write("각 층에 어떤 상가를 입점시킬지 골라주세요!")
    
    # 건물 짓기 UI
    my_build = {}
    for floor in range(5, 0, -1):
        choice = st.selectbox(f"{floor}층 상가 선택", ["비워두기"] + SHOPS, key=f"floor_{floor}")
        if choice != "비워두기":
            my_build[floor] = choice
            
    if st.button("✅ 건축 완료 및 상대방 건물 보러가기"):
        if len(my_build) == 5:
            st.session_state.my_building = my_build
            # 내가 만든 건물을 서버에 저장 (짝꿍이 볼 수 있게)
            server_rooms[st.session_state.room_code][st.session_state.player_id]['building'] = my_build
            st.session_state.page = 'play'
            st.rerun()
        else:
            st.error("5개 층을 모두 채워주세요!")

# --- 화면 3: 짝꿍 건물 맞추기 (스피킹 활동) ---
def check_answer(user_text, target_floor):
    expected_text = f"on the {FLOOR_NAMES[target_floor]} floor"
    clean_user = user_text.lower().replace("-", " ")
    return expected_text in clean_user

def show_play_screen():
    st.title("🕵️ 짝꿍 빌딩 알아내기")
    room = server_rooms[st.session_state.room_code]
    
    opponent_id = "p2" if st.session_state.player_id == "p1" else "p1"
    opponent_building = room[opponent_id]['building']
    
    if not opponent_building:
        st.warning("⏳ 짝꿍이 아직 건물을 짓고 있습니다. 잠시 후 새로고침을 누르세요.")
        if st.button("🔄 새로고침"):
            st.rerun()
        return

    st.write("짝꿍에게 영어로 질문하고, 대답을 듣고 녹음하세요!")
    st.info("🗣️ 질문 예시: **Where is the Bakery?**")

    # 남의 건물(빈칸) vs 내 건물(정답) 보여주기
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### ❓ 짝꿍의 빌딩")
        for floor in range(5, 0, -1):
            shop_name = opponent_building.get(floor, "")
            shop_clean = shop_name.split()[0] if shop_name else "" # 이모지 떼고 단어만
            
            # 음성 인식 UI를 각 층마다 배치
            st.markdown(f"<div class='floor-box'>{floor}F: {shop_clean} ?</div>", unsafe_allow_html=True)
            
            user_spoken = speech_to_text(
                language='en-US',
                start_prompt=f"🎙️ {floor}층 정답 말하기",
                stop_prompt="🛑 녹음 완료",
                just_once=True,
                key=f"ans_{floor}"
            )
            
            if user_spoken:
                if check_answer(user_spoken, floor):
                    st.success(f"정답! {shop_name}")
                else:
                    st.error(f"오답 인식됨: {user_spoken}")

    with col2:
        st.markdown("### 🏢 나의 빌딩 (정답지)")
        for floor in range(5, 0, -1):
            st.markdown(f"<div class='my-floor'>{floor}F: {st.session_state.my_building.get(floor, '')}</div>", unsafe_allow_html=True)

# --- 메인 흐름 ---
if st.session_state.page == 'lobby':
    show_lobby()
elif st.session_state.page == 'build':
    show_build_screen()
elif st.session_state.page == 'play':
    show_play_screen()
