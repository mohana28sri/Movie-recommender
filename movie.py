import streamlit as st
import json
import random
from fpdf import FPDF
from io import BytesIO
import os
import requests
import re

# --- STREAMLIT UI SETUP ---
st.set_page_config(page_title="🎥 Movie Genie", layout="wide")

# Fix background with transparent container overlay
page_bg_img = f'''
<style>
[data-testid="stAppViewContainer"] > .main {{
    background-image: url("https://images.unsplash.com/photo-1607746882042-944635dfe10e?ixlib=rb-4.0.3&auto=format&fit=crop&w=2850&q=80");
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
}}

.block-container {{
    background-color: rgba(0, 0, 0, 0.6);
    padding: 2rem;
    border-radius: 1rem;
}}

h1, h2, h3, h4, h5, h6, p, label, span, .stMarkdown, .stTextInput, .stSelectbox, .stTextArea, .stMultiSelect {{
    color: white !important;
}}
</style>
'''
st.markdown(page_bg_img, unsafe_allow_html=True)

st.title("🎥 Movie Genie 🍿✨")
st.markdown("Your personal AI assistant to discover awesome movies, tailored just for you!")

# --- PDF GENERATOR ---
def generate_pdf(movies):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "Your Movie Genie Picks", ln=True)
    for movie in movies:
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 10, movie["title"], ln=True)
        pdf.set_font("Arial", "", 12)
        pdf.multi_cell(0, 10, movie["reason"])
        pdf.ln(5)
    buffer = BytesIO()
    pdf.output(buffer)
    return buffer.getvalue()

# --- USER INPUT ---
with st.form("movie_form"):
    st.subheader("🎯 Tell Genie What You Like")
    genres = st.multiselect("🎭 Genres", ["Action", "Romance", "Comedy", "Drama", "Sci-Fi", "Fantasy", "Horror", "Mystery", "Animation", "Adventure", "Crime", "Thriller"])
    actors = st.text_input("🌟 Favorite actors or actresses (comma separated)")
    plot = st.text_area("🧠 What kind of story are you in the mood for?")
    mood = st.selectbox("🎈 What's your vibe today?", ["Epic", "Feel-Good", "Chill", "Dark & Twisty", "Mind-blowing", "Classic", "Surprise Me!"])
    submitted = st.form_submit_button("🔮 Show Me Movies")

# --- GENERATE MOVIES USING GEMINI 2.0 FLASH ---
def generate_movies_with_gemini(prompt_text):
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
    api_key = "AIzaSyC_eoqEL5b1gFaf1QATjsz6C8oj0e6gssE"
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [{"parts": [{"text": prompt_text}]}],
        "generationConfig": {"temperature": 0.8, "topK": 40, "topP": 0.95, "maxOutputTokens": 2048},
        "safetySettings": [
            {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": 4},
            {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": 4},
            {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": 4},
            {"category": "HARM_CATEGORY_HARASSMENT", "threshold": 4},
            {"category": "HARM_CATEGORY_CIVIC_INTEGRITY", "threshold": 4}
        ]
    }
    full_url = f"{url}?key={api_key}"
    response = requests.post(full_url, headers=headers, json=payload)
    if response.status_code == 200:
        candidates = response.json().get("candidates", [])
        if candidates:
            return candidates[0]["content"]["parts"][0]["text"]
        else:
            raise Exception("Gemini returned no candidates.")
    else:
        raise Exception(f"Gemini Error: {response.status_code} - {response.text}")

# --- GENERATE MOVIES ---
if submitted:
    with st.spinner("Summoning movie magic from the Genie... 🧞‍♂️"):
        seed = random.randint(1000, 9999)

        actor_hint = ""
        known_actors = {
            "raghava": "Raghava Lawrence, known for Indian horror-comedy films like Kanchana and Muni.",
            "vijay": "Thalapathy Vijay, known for action-packed and mass entertainer Tamil films like Master and Thuppakki.",
            "nani": "Nani, known for feel-good and experimental Telugu films like Jersey and Ante Sundaraniki.",
            "dhanush": "Dhanush, famous for versatile performances in films like Asuran, Raanjhanaa, and Maari.",
            "srk": "Shah Rukh Khan (SRK), known for iconic romantic and dramatic roles in Bollywood hits like DDLJ, Swades, and Jawan.",
            "ntr": "Jr. NTR, popular for powerful Telugu action films like RRR and Aravinda Sametha.",
            "allu arjun": "Allu Arjun, known for stylish action entertainers like Pushpa and Ala Vaikunthapurramuloo."
        }
        for name, hint in known_actors.items():
            if name in actors.lower():
                actor_hint += f"Consider {hint}\n"

        prompt = f"""
You are Movie Genie — a smart, culturally-aware movie recommendation assistant that always suggests real, exciting, and accurate movies.

User's preferences:
- Genres: {', '.join(genres) if genres else 'Any'}
- Favorite Actors: {actors or 'Any'}
- Plot Themes: {plot or 'Any'}
- Mood: {mood}

{actor_hint}

Your task:
Recommend **at least 8 real movies** that match or closely align with the user's preferences.
Respond in JSON format like this:
[
  {{
    "title": "Movie Title",
    "reason": "Why this movie is a great match for the user's input"
  }}
]
"""
        try:
            raw = generate_movies_with_gemini(prompt)
            match = re.search(r"\[\s*{.*?}\s*]", raw, re.DOTALL)
            if match:
                json_data = match.group(0)
                movies = json.loads(json_data)
            else:
                raise Exception("No valid JSON array found in Gemini response.")

            if "raghava" in actors.lower() and not any("kanchana" in m["title"].lower() for m in movies):
                movies.insert(0, {
                    "title": "Kanchana",
                    "reason": "A hit Tamil horror-comedy starring Raghava Lawrence. If you love chill, supernatural stories with laughs and scares, this is a perfect match."
                })

            st.success("🎉 Here's your personalized watchlist:")
            for movie in movies:
                st.subheader(movie["title"])
                st.write(movie["reason"])
                st.markdown("---")

            pdf_data = generate_pdf(movies)
            st.download_button(
                label="📄 Download PDF of Recommendations",
                data=pdf_data,
                file_name="movie_genie_picks.pdf",
                mime="application/pdf"
            )

        except Exception as e:
            st.error(f"❌ Genie couldn't parse a proper response. Error: {e}")
            st.text_area("Raw Output", raw if 'raw' in locals() else "")
