
import streamlit as st

st.set_page_config(
    page_title="AI Voice Assistant",
    page_icon="🎙️",
    layout="centered"
)

st.markdown("""
<style>
.stApp {
    background: #090d18;
    color: white;
}

h1 {
    text-align: center;
    color: white;
}

.voice-bubble {
    width: 180px;
    height: 180px;
    margin: 35px auto;
    border-radius: 50%;
    background: radial-gradient(
        circle at 30% 30%,
        #80d8ff,
        #365cff,
        #16104a
    );
    box-shadow: 0 0 60px #365cff;
}

.subtitle {
    text-align: center;
    color: #aab9d6;
}
</style>
""", unsafe_allow_html=True)

st.title("AI Voice Assistant")

st.markdown(
    '<div class="voice-bubble"></div>',
    unsafe_allow_html=True
)

st.markdown(
    '<p class="subtitle">Your personal AI voice assistant</p>',
    unsafe_allow_html=True
)

st.info("Voice connection will be added in the next steps.")
