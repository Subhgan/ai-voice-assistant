
import streamlit as st
import streamlit.components.v1 as components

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
header, footer, #MainMenu {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)

html = """
<!DOCTYPE html>
<html>
<head>
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    background: #090d18;
    color: white;
    font-family: Arial, sans-serif;
    text-align: center;
}
h1 {
    font-size: 30px;
    margin-top: 12px;
}
.bubble {
    width: 180px;
    height: 180px;
    margin: 35px auto 20px;
    border-radius: 50%;
    background: radial-gradient(circle at 30% 30%,
        #80d8ff, #365cff, #16104a);
    box-shadow: 0 0 60px #365cff;
    animation: pulse 1.5s infinite;
}
@keyframes pulse {
    0%,100% { transform: scale(1); }
    50% { transform: scale(1.08); }
}
.subtitle {
    color: #aab9d6;
    margin-bottom: 28px;
}
button {
    border: 0;
    border-radius: 30px;
    padding: 14px 25px;
    margin: 8px;
    font-size: 16px;
    font-weight: bold;
    cursor: pointer;
}
#start {
    background: #365cff;
    color: white;
    min-width: 220px;
}
#mic {
    background: #202b45;
    color: white;
    min-width: 160px;
}
#status {
    color: #aab9d6;
    margin-top: 18px;
    min-height: 24px;
}
</style>
</head>
<body>

<h1>AI Voice Assistant</h1>
<div class="bubble"></div>
<div class="subtitle">Your personal AI assistant</div>

<button id="start">Start Conversation</button>
<br>
<button id="mic" disabled>🎙️ Mic OFF</button>

<div id="status">Ready to connect</div>
<p style="color:#8291ae;font-size:13px">
English | Urdu | Roman Urdu
</p>

<script>
let ws = null;
let micEnabled = false;
let stream = null;
let audioContext = null;
let processor = null;
let source = null;
let nextPlayTime = 0;
let activeSources = [];

const startBtn = document.getElementById("start");
const micBtn = document.getElementById("mic");
const statusText = document.getElementById("status");

function setStatus(text) {
    statusText.textContent = text;
}

function stopAudio() {
    if (processor) processor.disconnect();
    if (source) source.disconnect();
    if (stream) stream.getTracks().forEach(t => t.stop());
    if (audioContext) audioContext.close();

    processor = null;
    source = null;
    stream = null;
    audioContext = null;
    activeSources.forEach(s => {
        try { s.stop(); } catch(e) {}
    });
    activeSources = [];
    nextPlayTime = 0;
}

function stopConversation() {
    micEnabled = false;
    micBtn.textContent = "🎙️ Mic OFF";
    micBtn.disabled = true;

    if (ws) {
        ws.onclose = null;
        ws.close();
        ws = null;
    }

    stopAudio();
    startBtn.textContent = "Start Conversation";
    setStatus("Conversation OFF");
}

async function startConversation() {
    try {
        setStatus("Connecting...");
        const protocol = location.protocol === "https:" ? "wss://" : "ws://";
        ws = new WebSocket(protocol + location.host + "/voice/");

        ws.onopen = async () => {
            try {
                stream = await navigator.mediaDevices.getUserMedia({
                    audio: {
                        channelCount: 1,
                        echoCancellation: true,
                        noiseSuppression: true
                    }
                });

                audioContext = new AudioContext({sampleRate: 16000});
                source = audioContext.createMediaStreamSource(stream);
                processor = audioContext.createScriptProcessor(4096, 1, 1);

                processor.onaudioprocess = (event) => {
                    if (!micEnabled || !ws || ws.readyState !== WebSocket.OPEN) return;

                    const input = event.inputBuffer.getChannelData(0);
                    const pcm = new Int16Array(input.length);

                    for (let i = 0; i < input.length; i++) {
                        const sample = Math.max(-1, Math.min(1, input[i]));
                        pcm[i] = sample < 0 ? sample * 32768 : sample * 32767;
                    }

                    ws.send(pcm.buffer);
                };

                source.connect(processor);
                processor.connect(audioContext.destination);

                micEnabled = true;
                micBtn.disabled = false;
                micBtn.textContent = "🎙️ Mic ON";
                startBtn.textContent = "Stop Conversation";
                setStatus("Connected — speak now");
            } catch (err) {
                setStatus("Microphone permission required: " + err.message);
                stopConversation();
            }
        };

        ws.onmessage = async (event) => {
            const msg = JSON.parse(event.data);

            if (msg.type === "connected") {
                setStatus("Gemini connected");
            }

            if (msg.type === "interrupted") {
                activeSources.forEach(s => {
                    try { s.stop(); } catch(e) {}
                });
                activeSources = [];
                nextPlayTime = audioContext.currentTime;
            }

            if (msg.type === "audio") {
                const binary = atob(msg.data);
                const pcm = new Int16Array(binary.length / 2);

                for (let i = 0; i < pcm.length; i++) {
                    const lo = binary.charCodeAt(i * 2);
                    const hi = binary.charCodeAt(i * 2 + 1);
                    pcm[i] = (hi << 8) | lo;
                }

                const samples = new Float32Array(pcm.length);
                for (let i = 0; i < pcm.length; i++) {
                    samples[i] = pcm[i] / 32768;
                }

                const buffer = audioContext.createBuffer(1, samples.length, 24000);
                buffer.copyToChannel(samples, 0);

                const player = audioContext.createBufferSource();
                player.buffer = buffer;
                player.connect(audioContext.destination);

                const playAt = Math.max(nextPlayTime, audioContext.currentTime);
                player.start(playAt);
                nextPlayTime = playAt + buffer.duration;

                activeSources.push(player);
                player.onended = () => {
                    activeSources = activeSources.filter(s => s !== player);
                };
            }
        };

        ws.onerror = () => setStatus("Connection error — check backend");
        ws.onclose = () => {
            if (ws) stopConversation();
        };

    } catch (err) {
        setStatus("Error: " + err.message);
    }
}

startBtn.onclick = () => {
    if (ws && ws.readyState === WebSocket.OPEN) {
        stopConversation();
    } else if (!ws || ws.readyState === WebSocket.CLOSED) {
        startConversation();
    }
};

micBtn.onclick = () => {
    micEnabled = !micEnabled;
    micBtn.textContent = micEnabled ? "🎙️ Mic ON" : "🎙️ Mic OFF";
    setStatus(micEnabled ? "Microphone ON — speak now" :
        "Microphone OFF — listening to Gemini");
};
</script>
</body>
</html>
"""

components.html(html, height=570, scrolling=False)
