# Website Messaging Clarity Analyzer

This is a lightweight AI-powered tool that analyzes a website homepage and provides a structured messaging clarity audit.

## What It Does

The tool takes a website URL or manually pasted homepage text and returns:

- A 1-2 sentence summary of what the business does
- A clarity score from 1 to 10
- A short explanation of the score
- 2-3 specific, actionable suggestions to improve messaging clarity

## How to Run

1. Clone the repository:

    git clone https://github.com/Justin2777/website-clarity-analyzer.git
    cd website-clarity-analyzer

2. Create and activate a virtual environment:

    python3 -m venv venv
    source venv/bin/activate

3. Install dependencies:

    pip install -r requirements.txt

4. Create a `.env` file in the project root:

    OPENAI_API_KEY=your_openai_api_key_here
    OPENAI_MODEL=gpt-4o-mini

5. Run the app:

    streamlit run app.py

## Approach

I structured the project as a simple three-step pipeline:

1. Extract relevant homepage text from a provided URL using requests and BeautifulSoup.
2. If scraping fails, allow the user to paste homepage text manually.
3. Send the extracted text to an LLM with a structured prompt and return a JSON-based clarity audit.

The evaluation focuses on whether the website clearly communicates:

- What the business does
- Who the target customer is
- What problem the business solves
- What value the business provides
- Whether the call to action is clear

## Design Notes

I kept the solution intentionally simple because the goal was to build something useful within a short time limit. The manual text fallback makes the tool more reliable when websites block scraping or rely heavily on JavaScript rendering.

## Example Output

See `example_output.json`.

The app supports both URL scraping and manual homepage text input as a fallback when a website blocks automated scraping.
