import streamlit as st
import pandas as pd
import uuid

from llama_api import analyze_feedback
from utils import parse_response
from playstore_scraper import get_reviews_from_playstore

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ---- PAGE CONFIG ----
st.set_page_config(page_title="Feedback Analyzer", layout="wide")
st.title("📊 Customer Feedback Analyzer")

# ---- SESSION STATE ----
if "raw_data" not in st.session_state:
    st.session_state["raw_data"] = None
if "data" not in st.session_state:
    st.session_state["data"] = None

# ================================
# 🔹 INPUT SOURCES
# ================================
st.write("### Choose Input Sources")

sources = st.multiselect(
    "Select sources:",
    ["Upload CSV", "Play Store Link"]
)

all_dfs = []

# ================================
# 📂 CSV
# ================================
if "Upload CSV" in sources:
    uploaded_file = st.file_uploader("Upload CSV with 'feedback' column")

    if uploaded_file:
        df_csv = pd.read_csv(uploaded_file)

        if "feedback" not in df_csv.columns:
            st.error("CSV must contain 'feedback'")
            st.stop()

        all_dfs.append(df_csv)
        st.success(f"Loaded {len(df_csv)} rows from CSV")

# ================================
# 📱 PLAY STORE
# ================================
if "Play Store Link" in sources:
    app_url = st.text_input("Play Store URL")

    if st.button("Fetch Play Store Reviews"):
        if not app_url:
            st.warning("Enter a valid Play Store link")
            st.stop()

        data = get_reviews_from_playstore(app_url, count=10000)

        if not data:
            st.error("Could not fetch Play Store reviews")
        else:
            df_play = pd.DataFrame(data)

            if "content" in df_play.columns:
                df_play = df_play.rename(columns={"content": "feedback"})

            if "feedback" not in df_play.columns:
                st.error("Invalid Play Store data format")
            else:
                all_dfs.append(df_play)
                st.success(f"Fetched {len(df_play)} reviews")

# ================================
# 🔗 COMBINE DATA
# ================================
valid_dfs = [df for df in all_dfs if isinstance(df, pd.DataFrame) and not df.empty]

if valid_dfs:
    df = pd.concat(valid_dfs, ignore_index=True)
    df.drop_duplicates(subset=["feedback"], inplace=True)

    st.session_state["raw_data"] = df
    st.session_state["data"] = None

    st.write(f"### Combined Data ({len(df)} rows)")
    st.dataframe(df.head(3))

# ================================
# 🤖 ANALYZE
# ================================
df = st.session_state.get("raw_data")

if df is not None and st.button("Analyze Feedback"):

    MAX_ANALYSIS = 200
    df_to_analyze = df.head(MAX_ANALYSIS)

    st.info(f"Analyzing {len(df_to_analyze)} reviews")

    debug_mode = st.checkbox("Show Debug Logs", value=False)

    results = []
    progress = st.progress(0)

    with st.spinner("Analyzing..."):
        for i, text in enumerate(df_to_analyze["feedback"]):
            raw = analyze_feedback(text)

            if debug_mode:
                st.write(raw)

            parsed = parse_response(raw, text)
            results.append(parsed)

            progress.progress((i + 1) / len(df_to_analyze))

    result_df = pd.DataFrame(results)

    final_df = pd.concat(
        [df_to_analyze.reset_index(drop=True), result_df],
        axis=1
    )

    # ================================
    # 🔥 FIX: PRIORITY + CRITICALITY
    # ================================
    if "priority" not in final_df.columns:
        final_df["priority"] = "Medium"

    def infer_criticality(row):
        text = str(row.get("feedback", "")).lower()
        priority = str(row.get("priority", "")).lower()
        sentiment = str(row.get("sentiment", "")).lower()

        if any(word in text for word in ["crash", "not working", "failed", "error"]):
            return "Critical"

        if any(word in text for word in ["slow", "lag", "bug"]):
            return "High"

        if priority == "high" and sentiment == "negative":
            return "High"

        if priority == "medium":
            return "Medium"

        return "Low"

    if "criticality" not in final_df.columns:
        final_df["criticality"] = final_df.apply(infer_criticality, axis=1)
    else:
        final_df["criticality"] = final_df.apply(
            lambda row: row["criticality"]
            if pd.notna(row["criticality"]) and row["criticality"] != ""
            else infer_criticality(row),
            axis=1
        )

    st.session_state["data"] = final_df

# ================================
# 📈 DASHBOARD
# ================================
if st.session_state.get("data") is not None:
    df = st.session_state["data"]

    st.write("## 📈 Insights Dashboard")

    # FILTER
    category_filter = st.selectbox(
        "Filter by Category",
        ["All"] + list(df["category"].dropna().unique())
    )

    if category_filter != "All":
        df = df[df["category"] == category_filter]

    # ================================
    # TOP ISSUES
    # ================================
    top_issues = (
        df[df["sentiment"] == "Negative"]
        .groupby("category")
        .size()
        .reset_index(name="count")
        .sort_values(by="count", ascending=False)
    )

    st.write("### Top Problem Areas")
    c1, c2 = st.columns([4,1])
    c1.dataframe(top_issues.head(3))
    c2.download_button("⬇️", top_issues.to_csv(index=False),
                       key=f"download_top_{uuid.uuid4()}")

    # ================================
    # METRICS
    # ================================
    c1, c2, c3 = st.columns(3)
    c1.metric("Total", len(df))
    c2.metric("High Priority", len(df[df["priority"] == "High"]))
    c3.metric("Negative", len(df[df["sentiment"] == "Negative"]))

    # ================================
    # ACTION ITEMS
    # ================================
    st.write("## 🚀 Action Items")

    team_summary = (
        df.groupby("team")
        .size()
        .reset_index(name="count")
        .sort_values(by="count", ascending=False)
    )

    c1, c2 = st.columns([4,1])
    c1.dataframe(team_summary)
    c2.download_button("⬇️", team_summary.to_csv(index=False),
                       key=f"download_team_{uuid.uuid4()}")

    # ================================
    # TASK TABLE
    # ================================
    st.write("### Tasks")
    c1, c2 = st.columns([8,1])

    c1.dataframe(
        df[["feedback", "team", "action_item", "priority", "criticality"]]
    )

    c2.download_button("⬇️", df.to_csv(index=False),
                       key=f"download_tasks_{uuid.uuid4()}")

    # ================================
    # PRODUCT INSIGHTS
    # ================================
    st.write("### 🧠 Product Insights")

    insights = df["category"].value_counts().reset_index()
    c1, c2 = st.columns([4,1])
    c1.dataframe(insights)

    c2.download_button("⬇️", insights.to_csv(index=False),
                       key=f"download_insights_{uuid.uuid4()}")

    # ================================
    # 📅 LAST 7 DAYS INSIGHTS (FIXED)
    # ================================
    st.write("## 📅 What changed in last 7 days")

    date_col = None
    for col in ["at", "date", "timestamp", "review_date"]:
        if col in df.columns:
            date_col = col
            break

    if date_col:
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")

        latest_date = df[date_col].max()

        last_7_days = df[df[date_col] >= latest_date - pd.Timedelta(days=7)]
        prev_7_days = df[
            (df[date_col] < latest_date - pd.Timedelta(days=7)) &
            (df[date_col] >= latest_date - pd.Timedelta(days=14))
        ]

        if not last_7_days.empty and not prev_7_days.empty:

            curr = last_7_days["category"].value_counts()
            prev = prev_7_days["category"].value_counts()

            change_df = pd.DataFrame({
                "last_7_days": curr,
                "prev_7_days": prev
            }).fillna(0)

            change_df["change"] = change_df["last_7_days"] - change_df["prev_7_days"]
            change_df = change_df.sort_values(by="change", ascending=False)

            st.dataframe(change_df.head(5))

            st.write("### 🧠 Summary")

            top_inc = change_df.head(2).index.tolist()
            top_dec = change_df.tail(2).index.tolist()

            summary = ""

            if top_inc:
                summary += f"📈 Increase in: {', '.join(top_inc)}. "

            if top_dec:
                summary += f"📉 Decrease in: {', '.join(top_dec)}. "

            curr_neg = len(last_7_days[last_7_days["sentiment"] == "Negative"])
            prev_neg = len(prev_7_days[prev_7_days["sentiment"] == "Negative"])

            if curr_neg > prev_neg:
                summary += "⚠️ Negative sentiment increased."
            else:
                summary += "✅ Negative sentiment improved."

            st.info(summary)

        else:
            st.write("Not enough data for comparison")
    else:
        st.warning("No date column found (expected: at / date / timestamp)")

    # ================================
    # 💡 FEATURE CLUSTERING
    # ================================
    st.write("## 💡 Feature Suggestions")

    feature_df = df[df["category"] == "Feature Request"]

    if not feature_df.empty:
        texts = feature_df["action_item"].fillna("").tolist()

        vectorizer = TfidfVectorizer(stop_words="english")
        X = vectorizer.fit_transform(texts)
        sim = cosine_similarity(X)

        labels = [-1]*len(texts)
        cid = 0
        threshold = 0.85

        for i in range(len(texts)):
            if labels[i] == -1:
                labels[i] = cid
                for j in range(i+1, len(texts)):
                    if sim[i][j] >= threshold:
                        labels[j] = cid
                cid += 1

        clusters = {}
        for i, l in enumerate(labels):
            clusters.setdefault(l, []).append(texts[i])

        rows = []
        for items in clusters.values():
            rows.append({
                "action_item": max(items, key=len),
                "count": len(items)
            })

        cluster_df = pd.DataFrame(rows).sort_values(by="count", ascending=False)

        c1, c2 = st.columns([6,1])
        c1.dataframe(cluster_df.head(5))

        c2.download_button("⬇️", cluster_df.to_csv(index=False),
                           key=f"download_cluster_{uuid.uuid4()}")

    else:
        st.write("No feature requests found")