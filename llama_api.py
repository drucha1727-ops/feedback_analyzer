from groq import Groq
import os
from dotenv import load_dotenv

# ---- LOAD ENV ----
load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY")


if not API_KEY:
    raise ValueError("❌ GROQ_API_KEY not found in .env file")

client = Groq(api_key=API_KEY)


# ================================
# 🤖 ANALYZE FEEDBACK FUNCTION
# ================================
def analyze_feedback(text):
    prompt = f"""
You are a senior product analyst at a tech company.

Analyze the following customer feedback and return structured insights.

Customer Feedback:
\"\"\"{text}\"\"\"

Instructions:

1. Sentiment:
- Positive
- Neutral
- Negative

2. Category (choose ONE):
- Bug
- Pricing
- UX
- Support
- Feature Request
- Performance
- Other

3. Priority:
- High → crashes, payments, blockers
- Medium → UX issues, repeated complaints
- Low → minor suggestions, praise

4. Action Item:
- Write ONE clear, actionable task
- Should be specific and executable
- Example: "Fix app crash on login screen for Android users"

5. Team Assignment (choose ONE):
- Engineering → bugs, crashes, performance
- Product → feature gaps, roadmap decisions
- Design → UX/UI issues
- Support → customer service complaints
- Marketing → pricing, communication, expectations

Return ONLY valid JSON in this exact format:
{{
  "sentiment": "...",
  "category": "...",
  "priority": "...",
  "summary": "...",
  "action_item": "...",
  "team": "..."
}}

Do NOT add explanations.
Do NOT add text outside JSON.
"""

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {
                    "role": "system",
                    "content": "You are a strict JSON generator. Only output valid JSON."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0
        )

        content = response.choices[0].message.content.strip()

        return content

    except Exception as e:
        print("❌ ERROR:", e)
        return ""