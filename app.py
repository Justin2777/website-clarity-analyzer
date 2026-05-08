import os
import json
import re
from urllib.parse import urlparse

import requests
import streamlit as st
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()


def normalize_url(url: str) -> str:
    url = url.strip()
    if not url:
        return ""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


def is_valid_url(url: str) -> bool:
    parsed = urlparse(normalize_url(url))
    return bool(parsed.netloc)


def extract_homepage_text(url: str) -> str:
    url = normalize_url(url)

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
        )
    }

    response = requests.get(url, headers=headers, timeout=12)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    for tag in soup(["script", "style", "noscript", "svg", "img"]):
        tag.decompose()

    pieces = []

    if soup.title and soup.title.string:
        pieces.append(f"Page Title: {soup.title.string.strip()}")

    meta_desc = soup.find("meta", attrs={"name": "description"})
    if meta_desc and meta_desc.get("content"):
        pieces.append(f"Meta Description: {meta_desc.get('content').strip()}")

    for tag in soup.find_all(["h1", "h2", "h3", "p", "button", "a"]):
        text = tag.get_text(" ", strip=True)
        text = re.sub(r"\s+", " ", text)
        if text and len(text) > 2:
            pieces.append(text)

    seen = set()
    unique_lines = []
    for line in pieces:
        cleaned = line.strip()
        key = cleaned.lower()
        if cleaned and key not in seen:
            seen.add(key)
            unique_lines.append(cleaned)

    return "\n".join(unique_lines)[:8000]


def analyze_messaging(homepage_text: str, source_url: str = "") -> dict:
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    if not api_key:
        raise ValueError("Missing OPENAI_API_KEY. Please add it to your .env file.")

    client = OpenAI(api_key=api_key)

    prompt = f"""
You are a website messaging clarity analyst.

Analyze the homepage text below and return ONLY valid JSON with this exact structure:

{{
  "business_summary": "1-2 sentence summary of what the business does",
  "clarity_score": 1,
  "score_reasoning": "brief explanation of the score",
  "actionable_suggestions": [
    "specific suggestion 1",
    "specific suggestion 2",
    "specific suggestion 3"
  ]
}}

Rules:
- clarity_score must be an integer from 1 to 10.
- actionable_suggestions must include 2 or 3 specific suggestions.
- Focus on whether the website clearly communicates what the business does, who it serves, what problem it solves, and why the visitor should care.
- Avoid generic advice like "make it clearer."
- Make suggestions practical and client-ready.

Website URL:
{source_url}

Homepage text:
{homepage_text}
"""

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You are a practical marketing and website clarity analyst. Always return valid JSON."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        response_format={"type": "json_object"},
        temperature=0.3
    )

    content = response.choices[0].message.content
    return json.loads(content)


st.set_page_config(
    page_title="Website Clarity Analyzer",
    page_icon="🔎",
    layout="centered"
)

st.title("🔎 Website Messaging Clarity Analyzer")

st.write(
    "Enter a website URL or paste homepage text manually. "
    "This tool returns a business summary, clarity score, and actionable clarity suggestions."
)

with st.sidebar:
    st.header("About")
    st.write(
        "This prototype extracts homepage text and uses an LLM to generate "
        "a structured messaging clarity audit."
    )
    st.write("Built for a 60-minute AI automation technical assessment.")

url = st.text_input("Website URL", placeholder="https://example.com")

manual_text = st.text_area(
    "Optional: Paste homepage text manually",
    placeholder="Use this if scraping fails or the website blocks automated access.",
    height=180
)

if st.button("Analyze Website", type="primary"):
    homepage_text = ""
    source = ""

    if url.strip():
        if not is_valid_url(url):
            st.error("Please enter a valid website URL.")
            st.stop()

        source = normalize_url(url)

        try:
            with st.spinner("Extracting homepage text..."):
                homepage_text = extract_homepage_text(source)

            if homepage_text:
                st.success("Homepage text extracted successfully.")
            else:
                st.warning("No useful text found from the URL. Using manual text if provided.")

        except requests.exceptions.RequestException as e:
            st.warning("Could not scrape the website, so the app will use manual text if provided.")
            st.caption(str(e))

    if manual_text.strip():
        if homepage_text:
            homepage_text += "\n\nManual homepage text:\n" + manual_text.strip()
        else:
            homepage_text = manual_text.strip()

        if not source:
            source = "Manual text input"

    if not homepage_text.strip():
        st.error("Please enter a website URL that can be scraped or paste homepage text manually.")
        st.stop()

    with st.expander("Preview extracted/analyzed text"):
        st.text(homepage_text[:4000])

    try:
        with st.spinner("Analyzing messaging clarity..."):
            result = analyze_messaging(homepage_text, source)

        st.subheader("Audit Result")

        col1, col2 = st.columns([3, 1])

        with col1:
            st.markdown("### What the business does")
            st.write(result["business_summary"])

        with col2:
            st.metric("Clarity Score", f'{result["clarity_score"]}/10')

        st.markdown("### Why this score?")
        st.write(result["score_reasoning"])

        st.markdown("### Actionable Suggestions")
        for i, suggestion in enumerate(result["actionable_suggestions"], start=1):
            st.write(f"{i}. {suggestion}")

        st.markdown("### JSON Output")
        st.json(result)

        st.download_button(
            label="Download JSON",
            data=json.dumps(result, indent=2),
            file_name="website_clarity_audit.json",
            mime="application/json"
        )

    except Exception as e:
        st.error("Something went wrong during AI analysis.")
        st.caption(str(e))
