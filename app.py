import streamlit as st
import requests
import json

# ===================== CONFIG & STATE =====================
st.set_page_config(page_title="ComicAI - Generator", page_icon="💥", layout="wide")

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"

if "messages" not in st.session_state:
    st.session_state.messages = []

# ===================== SIDEBAR =====================
with st.sidebar:
    st.title("⚙️ Configuration")
    
    api_key = st.text_input("Groq API Key", type="password", placeholder="gsk_...")
    st.markdown("[Get your free key here](https://console.groq.com/keys)")
    
    st.divider()
    
    genre = st.selectbox(
        "Genre", 
        ["superhero", "comedy", "adventure", "sci-fi", "horror", "romance", "fantasy", "slice-of-life"]
    )
    
    style = st.selectbox(
        "Art Style",
        ["manga", "western comic", "minimalist", "retro pop-art", "noir"]
    )
    
    panels = st.slider("Number of Panels", min_value=2, max_value=8, value=4)
    temperature = st.slider("Temperature (Creativity)", min_value=0.0, max_value=2.0, value=0.8, step=0.1)
    top_p = st.slider("Top-P", min_value=0.0, max_value=1.0, value=0.9, step=0.1)
    
    st.divider()
    if st.button("Clear History"):
        st.session_state.messages = []
        st.rerun()

# ===================== UI HELPERS =====================
def draw_comic_panels(comic_data, num_panels):
    title = comic_data.get("title", "MY COMIC STRIP")
    st.markdown(f"<h3 style='text-align: center; color: #ff4b4b; font-family: sans-serif; font-weight: 900; letter-spacing: 2px;'>💥 {title} 💥</h3>", unsafe_allow_html=True)
    
    panel_data = comic_data.get("panels", [])
    
    # Create columns to simulate a comic strip
    cols_per_row = min(num_panels, 4)
    for i in range(0, len(panel_data), cols_per_row):
        row_panels = panel_data[i:i+cols_per_row]
        cols = st.columns(len(row_panels))
        
        for idx, col in enumerate(cols):
            p = row_panels[idx]
            with col:
                # Custom CSS container for panel
                st.markdown(f"""
                <div style='border: 3px solid #111; border-radius: 8px; overflow: hidden; height: 100%; display: flex; flex-direction: column; background: white; color: black; box-shadow: 4px 4px 0px rgba(0,0,0,0.2);'>
                    <div style='background: linear-gradient(135deg, #e2e8f0, #cbd5e0); padding: 20px; text-align: center; font-size: 50px;'>
                        {p.get('emoji', '🎨')}
                        <div style='font-size: 16px; font-weight: bold; color: #e53e3e;'>{p.get('soundEffect', '')}</div>
                    </div>
                    <div style='padding: 10px; flex-grow: 1; display: flex; flex-direction: column; justify-content: space-between;'>
                        {f"<div style='background: #fef08a; padding: 5px; font-size: 12px; font-weight: bold; margin-bottom: 10px; border: 1px solid #111;'>{p.get('caption', '')}</div>" if p.get('caption') else ""}
                        <div style='text-align: center; margin: auto;'>
                            {f"<div style='border: 2px solid #111; border-radius: 50px; padding: 10px; font-size: 14px; font-style: italic; background: #f8fafc; position: relative;'>{p.get('dialogue', '')}</div>" if p.get('dialogue') else ""}
                        </div>
                    </div>
                    <div style='background: #111; color: white; text-align: right; font-size: 10px; padding: 2px 5px;'>{p.get('number', idx+1)}</div>
                </div>
                <br>
                """, unsafe_allow_html=True)
    
    moral = comic_data.get("moral")
    if moral:
        st.markdown(f"<p style='text-align: center; font-style: italic; color: #64748b;'>\"{moral}\"</p>", unsafe_allow_html=True)


# ===================== MAIN CHAT INTERFACE =====================
st.title("💥 ComicAI")
st.caption("Generate structured comic strips using Groq (LLaMA 3.3)")

# Display chat messages
for msg in st.session_state.messages:
    if msg["role"] == "user":
        with st.chat_message("user"):
            st.markdown(msg["content"])
    elif msg["role"] == "assistant":
        with st.chat_message("assistant"):
            if "comic_data" in msg:
                draw_comic_panels(msg["comic_data"], panels)
            else:
                st.markdown(msg["content"])

# Chat input
if prompt := st.chat_input("E.g., A clumsy wizard turns into a frog..."):
    if not api_key:
        st.error("Please enter your Groq API Key in the sidebar to generate comics.")
        st.stop()
        
    # Append and show user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
        
    # Generate Comic
    with st.chat_message("assistant"):
        with st.spinner("Drawing your comic strip..."):
            system_msg = f"""You are ComicAI, an expert comic strip writer. Generate a {genre} comic strip in {style} art style with exactly {panels} panels.
            
            Return ONLY valid JSON (no markdown, no explanation) with this exact structure:
            {{
              "title": "COMIC TITLE IN CAPS",
              "panels": [
                {{
                  "number": 1,
                  "setting": "Brief scene description",
                  "character": "Character name",
                  "dialogue": "Short punchy dialogue",
                  "caption": "Narrator caption",
                  "soundEffect": "One word sound effect like POW",
                  "emoji": "Single relevant emoji"
                }}
              ],
              "moral": "One-line punchline or moral"
            }}
            """
            
            # Prepare messages for API (filtering out our custom 'comic_data' key for the API)
            api_messages = [{"role": "system", "content": system_msg}]
            for m in st.session_state.messages[-5:]:
                api_messages.append({"role": m["role"], "content": m.get("raw_response", m["content"])})
                
            try:
                response = requests.post(
                    GROQ_URL,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": GROQ_MODEL,
                        "messages": api_messages,
                        "temperature": temperature,
                        "top_p": top_p,
                        "response_format": {"type": "json_object"}
                    }
                )
                
                if response.status_code == 200:
                    raw_json = response.json()["choices"][0]["message"]["content"]
                    comic_data = json.loads(raw_json)
                    
                    draw_comic_panels(comic_data, panels)
                    
                    # Store in session state
                    st.session_state.messages.append({
                        "role": "assistant", 
                        "content": "Comic generated successfully.",
                        "raw_response": raw_json,
                        "comic_data": comic_data
                    })
                else:
                    st.error(f"API Error ({response.status_code}): {response.text}")
                    st.session_state.messages.pop() # Remove failed user message
                    
            except Exception as e:
                st.error(f"Failed to generate comic: {str(e)}")
                st.session_state.messages.pop() # Remove failed user message
