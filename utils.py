import json
import re


# ================================
# 🔁 FALLBACK ANALYSIS (RULE-BASED)
# ================================
def fallback_analysis(text):
    text_lower = text.lower()

    sentiment = "Neutral"
    category = "Other"
    priority = "Low"
    action_item = "Review feedback manually"
    team = "Product"

    # ---- BUGS ----
    if any(word in text_lower for word in ["crash", "error", "bug", "fail"]):
        sentiment = "Negative"
        category = "Bug"
        priority = "High"
        action_item = "Fix reported bug affecting users"
        team = "Engineering"

    # ---- PERFORMANCE ----
    elif any(word in text_lower for word in ["slow", "lag", "delay"]):
        sentiment = "Negative"
        category = "Performance"
        priority = "Medium"
        action_item = "Improve app performance and reduce latency"
        team = "Engineering"

    # ---- PRICING ----
    elif any(word in text_lower for word in ["expensive", "price", "cost"]):
        sentiment = "Negative"
        category = "Pricing"
        priority = "Medium"
        action_item = "Review pricing strategy and user perception"
        team = "Marketing"

    # ---- PRAISE ----
    elif any(word in text_lower for word in ["love", "great", "amazing", "good"]):
        sentiment = "Positive"
        category = "UX"
        priority = "Low"
        action_item = "Maintain current experience and identify strengths"
        team = "Product"

    # ---- FEATURE REQUEST ----
    elif any(word in text_lower for word in ["add", "feature", "would like", "need"]):
        sentiment = "Neutral"
        category = "Feature Request"
        priority = "Low"
        action_item = "Evaluate requested feature for roadmap inclusion"
        team = "Product"

    return sentiment, category, priority, action_item, team


# ================================
# 🧠 PARSE LLM RESPONSE
# ================================
def parse_response(response_text, original_text=""):
    try:
        # Extract JSON block safely
        match = re.search(r"\{.*\}", response_text, re.DOTALL)

        if match:
            json_str = match.group()

            # Clean common JSON issues
            json_str = json_str.replace("\n", " ").strip()

            data = json.loads(json_str)

            return {
                "sentiment": data.get("sentiment", "Unknown"),
                "category": data.get("category", "Other"),
                "priority": data.get("priority", "Low"),
                "summary": data.get("summary", ""),
                "action_item": data.get("action_item", "No action provided"),
                "team": data.get("team", "Product")
            }

    except Exception as e:
        print("❌ Parsing error:", e)

    # ================================
    # 🔁 FALLBACK (NEVER FAIL)
    # ================================
    sentiment, category, priority, action_item, team = fallback_analysis(original_text)

    return {
        "sentiment": sentiment,
        "category": category,
        "priority": priority,
        "summary": "",
        "action_item": action_item,
        "team": team
    }