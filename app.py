import streamlit as st
import pandas as pd
import json
import time
import rank
import importlib
import os
import streamlit.components.v1 as components

# Set page configuration
st.set_page_config(page_title="Ranking system", layout="wide", initial_sidebar_state="collapsed")

# Custom CSS for Premium Minimalist Aesthetics
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Fira+Code:wght@300;400;600&family=Outfit:wght@300;400;600&display=swap');

    /* Keyframe Animations */
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    @keyframes pulseGlow {
        0% { box-shadow: 0 0 10px rgba(168, 85, 247, 0.2); }
        50% { box-shadow: 0 0 20px rgba(168, 85, 247, 0.5); }
        100% { box-shadow: 0 0 10px rgba(168, 85, 247, 0.2); }
    }

    /* Custom Cursor Animations */
    * {
        cursor: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24"><circle cx="12" cy="12" r="5" fill="%23ec4899" opacity="0.9"/><circle cx="12" cy="12" r="10" fill="%23a855f7" opacity="0.4"/></svg>') 12 12, auto !important;
    }
    a:hover, button:hover, [data-testid="stFileUploadDropzone"]:hover {
        cursor: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28"><circle cx="14" cy="14" r="6" fill="%2310b981" opacity="1"/><circle cx="14" cy="14" r="14" fill="%2310b981" opacity="0.3"/></svg>') 14 14, pointer !important;
    }

    /* Target the components.html iframe and force it to the background */
    iframe {
        position: fixed !important;
        top: 0 !important;
        left: 0 !important;
        width: 100vw !important;
        height: 100vh !important;
        z-index: 0 !important;
        pointer-events: none !important;
        opacity: 0.8 !important;
    }
    
    /* Ensure main content sits above the iframe */
    .stApp > header {
        z-index: 10 !important;
    }
    .main {
        z-index: 5 !important;
        position: relative;
        background: transparent !important;
        animation: fadeIn 0.8s cubic-bezier(0.4, 0, 0.2, 1);
    }

    /* Main Background */
    .stApp {
        background-color: #050505;
        background-image: 
            radial-gradient(circle at 50% 0%, rgba(168, 85, 247, 0.1) 0%, transparent 50%),
            radial-gradient(circle at 50% 100%, rgba(236, 72, 153, 0.05) 0%, transparent 50%),
            linear-gradient(rgba(255, 255, 255, 0.015) 1px, transparent 1px),
            linear-gradient(90deg, rgba(255, 255, 255, 0.015) 1px, transparent 1px);
        background-size: 100% 100%, 100% 100%, 30px 30px, 30px 30px;
        color: #e5e7eb;
        font-family: 'Fira Code', 'Courier New', monospace;
    }
    
    .main {
        animation: fadeIn 0.8s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    /* Headers */
    h1, h2, h3, h4, h5, h6 {
        color: #ffffff;
        font-weight: 300;
        font-family: 'Outfit', sans-serif;
        text-align: center;
        letter-spacing: 1px;
    }
    
    h1::before {
        content: " Welcome to";
        color: #a855f7; /* neon purple */
        font-size: 0.5em;
        display: block;
        font-family: 'Fira Code', monospace;
        letter-spacing: 2px;
        text-transform: uppercase;
    }

    h4 {
        margin-top: 2rem;
        font-family: 'Fira Code', monospace;
    }

    h4::before {
        content: ">_ ";
        color: #ec4899; /* Higgsfield pink */
        animation: blink 1s step-end infinite;
    }
    
    @keyframes blink { 50% { opacity: 0; } }
    
    /* Glassmorphism Upload Box */
    [data-testid="stFileUploadDropzone"] {
        background: rgba(20, 20, 20, 0.4) !important;
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(168, 85, 247, 0.3) !important;
        border-radius: 8px !important;
        transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1) !important;
        margin: 0 auto;
        box-shadow: 0 4px 30px rgba(0, 0, 0, 0.5);
    }
    [data-testid="stFileUploadDropzone"]:hover {
        border-color: #ec4899 !important;
        background: rgba(236, 72, 153, 0.05) !important;
        transform: translateY(-2px);
        box-shadow: 0 8px 30px rgba(236, 72, 153, 0.15);
    }
    
    /* Premium Buttons */
    .stButton {
        display: flex;
        justify-content: center;
        margin-top: 1.5rem;
    }
    .stButton>button {
        background: rgba(168, 85, 247, 0.1);
        backdrop-filter: blur(4px);
        color: #f3f4f6;
        border: 1px solid rgba(168, 85, 247, 0.5);
        border-radius: 4px;
        font-family: 'Fira Code', monospace;
        font-weight: 600;
        letter-spacing: 1px;
        padding: 0.6rem 3.5rem;
        transition: all 0.3s ease;
        animation: pulseGlow 3s infinite;
    }
    .stButton>button:hover {
        background: rgba(236, 72, 153, 0.15);
        border-color: #ec4899;
        color: #ffffff;
        transform: scale(1.02);
        box-shadow: 0 0 20px rgba(236, 72, 153, 0.4);
    }
    
    /* Glass Dataframes */
    [data-testid="stDataFrame"] {
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 8px;
        background: rgba(10, 10, 10, 0.6);
        backdrop-filter: blur(10px);
        margin: 0 auto;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.4);
    }
    
    /* Typography Overrides */
    p, span, div {
        font-family: 'Fira Code', 'Courier New', monospace;
    }
    
    .centered-text {
        text-align: center;
        width: 100%;
        display: block;
        opacity: 0.8;
    }
    
    hr {
        border-color: rgba(255, 255, 255, 0.05);
        margin: 3rem 0;
    }
    </style>
""", unsafe_allow_html=True)

# Falling Letters Matrix Animation via HTML Component
components.html("""
<!DOCTYPE html>
<html>
<head>
<style>
  body { margin: 0; overflow: hidden; background-color: #050505; }
  canvas { display: block; }
</style>
</head>
<body>
<canvas id="matrix"></canvas>
<script>
  const canvas = document.getElementById('matrix');
  const ctx = canvas.getContext('2d');
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
  const letters = '01ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('');
  const fontSize = 14;
  const columns = canvas.width / fontSize;
  const drops = [];
  for(let x = 0; x < columns; x++) drops[x] = Math.random() * -100;
  
  function draw() {
    ctx.fillStyle = 'rgba(5, 5, 5, 0.08)';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = 'rgba(168, 85, 247, 0.35)'; // Light purple
    ctx.font = fontSize + 'px monospace';
    for(let i = 0; i < drops.length; i++) {
      if (drops[i] > 0) {
          const text = letters[Math.floor(Math.random() * letters.length)];
          ctx.fillText(text, i * fontSize, drops[i] * fontSize);
      }
      if(drops[i] * fontSize > canvas.height && Math.random() > 0.975) drops[i] = 0;
      drops[i]++;
    }
  }
  setInterval(draw, 33);
  
  window.addEventListener('resize', () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
  });
</script>
</body>
</html>
""", height=0, width=0)

st.title("Ranking system")
st.markdown("<span class='centered-text' style='color: #a855f7; text-shadow: 0 0 10px rgba(168,85,247,0.5);'>[SYSTEM] Initializing Intelligent Discovery & Candidate Ranking Engine v2.0...</span>", unsafe_allow_html=True)
st.markdown("<br><br>", unsafe_allow_html=True)

# Use columns to center the content
col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    st.markdown("<h4 style='text-align: center;'>IMPORT DATA</h4>", unsafe_allow_html=True)
    st.markdown("<span class='centered-text' style='color: #6b7280; font-size: 0.85em;'>// Awaiting candidate payload (.json, .jsonl, .gz, .csv)</span>", unsafe_allow_html=True)
    
    uploaded_file = st.file_uploader("UPLODE FILE", type=['json', 'jsonl', 'gz'], label_visibility="collapsed")
    
    if uploaded_file is not None:
        temp_path = "temp_uploaded_candidates." + uploaded_file.name.split('.')[-1]
        with open(temp_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        st.markdown("<br><span class='centered-text' style='color: #10b981;'>[OK] Payload synchronized. Ready for execution.</span>", unsafe_allow_html=True)
        
        if st.button("RANK DATA"):
            st.markdown("<br><span class='centered-text'>&gt; Initiating `run_pipeline()`...</span>", unsafe_allow_html=True)
            with st.spinner("Compiling tensors and processing candidates..."):
                try:
                    importlib.reload(rank)
                    out_path = "temp_submission.csv"
                    rank.run_pipeline(temp_path, out_path)
                    df = pd.read_csv(out_path)
                    st.session_state['ranked_df'] = df
                    st.markdown(f"<span class='centered-text' style='color: #10b981;'>[SUCCESS] Operation 0xRANK completed. Candidates processed: {len(df)}</span>", unsafe_allow_html=True)
                except Exception as e:
                    err_msg = f"<span class='centered-text' style='color: #ef4444;'>[FATAL] Segmentation fault: {str(e)}</span>"
                    st.markdown(err_msg, unsafe_allow_html=True)

st.markdown("<br><hr>", unsafe_allow_html=True)

if 'ranked_df' in st.session_state:
    st.markdown("<h4 style='text-align: center;'>OUTPUT_BUFFER</h4>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 8, 1])
    with col2:
        df = st.session_state['ranked_df']
        st.dataframe(df, use_container_width=True, height=400)
        
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="EXPORT_RESULTS (.csv)",
            data=csv,
            file_name='submission.csv',
            mime='text/csv',
        )
