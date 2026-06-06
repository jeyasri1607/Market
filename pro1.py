import streamlit as st
import sqlite3
import google.generativeai as genai
from groq import Groq
from tavily import TavilyClient
from supabase import create_client
from datetime import datetime
from dotenv import load_dotenv
import os

# -----------------------------
# LOAD ENV FILE
# -----------------------------
load_dotenv()

# -----------------------------
# API KEYS FROM ENV
# -----------------------------
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# -----------------------------
# CONFIGURE APIS
# -----------------------------
genai.configure(api_key=GEMINI_API_KEY)
groq_client = Groq(api_key=GROQ_API_KEY)
tavily_client = TavilyClient(api_key=TAVILY_API_KEY)
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# -----------------------------
# SQLITE DATABASE
# -----------------------------
conn = sqlite3.connect("market.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS feedback(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    feedback TEXT,
    source TEXT,
    analysis TEXT,
    opportunity_score INTEGER,
    created_at TEXT
)
""")

conn.commit()

# -----------------------------
# GEMINI ANALYSIS
# -----------------------------
def analyze_feedback(feedback):

    model = genai.GenerativeModel("gemini-2.5-flash")

    prompt = f"""
    Analyze the following customer feedback.

    Return:

    1. Sentiment
    2. Top Pain Points
    3. Market Opportunities
    4. Trending Needs
    5. Customer Persona
    6. Revenue Potential
    7. Opportunity Score (0-100)

    Feedback:
    {feedback}
    """

    response = model.generate_content(prompt)
    return response.text


# -----------------------------
# GROQ SWOT
# -----------------------------
def swot_analysis(feedback):

    completion = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "user",
                "content": f"Create SWOT Analysis from:\n\n{feedback}"
            }
        ]
    )

    return completion.choices[0].message.content


# -----------------------------
# TAVILY MARKET RESEARCH
# -----------------------------
def market_research(keyword):

    try:
        result = tavily_client.search(
            query=keyword,
            max_results=5
        )

        output = ""

        for item in result["results"]:
            output += f"\n{item['title']}\n{item['content']}\n"

        return output

    except:
        return "No market research found."


# -----------------------------
# SAVE SQLITE
# -----------------------------
def save_sqlite(feedback, source, analysis, score):

    cursor.execute("""
        INSERT INTO feedback
        (feedback, source, analysis, opportunity_score, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (
        feedback,
        source,
        analysis,
        score,
        str(datetime.now())
    ))

    conn.commit()


# -----------------------------
# SAVE SUPABASE
# -----------------------------
def save_supabase(feedback, source, analysis, score):

    try:
        supabase.table("market_analysis").insert({
            "feedback": feedback,
            "source": source,
            "analysis": analysis,
            "opportunity_score": score
        }).execute()
    except:
        pass


# -----------------------------
# STREAMLIT UI
# -----------------------------
st.set_page_config(page_title="AI Market Opportunity Analyzer", layout="wide")

st.title("📈 AI Market Opportunity Analyzer")

st.write("Analyze customer feedback and discover market opportunities.")

source = st.selectbox("Feedback Source", ["Interview", "Survey", "Review", "Social Media"])

industry = st.text_input("Industry")

competitor = st.text_input("Competitor Name")

feedback = st.text_area("Customer Feedback", height=250)

if st.button("Analyze Market Opportunity"):

    if feedback.strip() == "":
        st.warning("Enter feedback")
        st.stop()

    with st.spinner("Analyzing..."):

        analysis = analyze_feedback(feedback)
        swot = swot_analysis(feedback)
        research = market_research(industry + " " + competitor)

        score = 85  # you can later make this AI-generated

        save_sqlite(feedback, source, analysis, score)
        save_supabase(feedback, source, analysis, score)

    st.success("Analysis Completed")

    st.subheader("AI Analysis")
    st.write(analysis)

    st.subheader("SWOT Analysis")
    st.write(swot)

    st.subheader("Market Research")
    st.write(research)

    st.metric("Opportunity Score", f"{score}/100")


# -----------------------------
# HISTORY
# -----------------------------
st.subheader("Previous Analyses")

rows = cursor.execute("""
    SELECT *
    FROM feedback
    ORDER BY id DESC
""").fetchall()

for row in rows:
    with st.expander(f"Record #{row[0]}"):
        st.write("Source:", row[2])
        st.write("Feedback:", row[1])
        st.write("Score:", row[4])