from google_play_scraper import reviews, Sort
from datetime import datetime, timedelta


def get_reviews_from_playstore(app_url, count=100):
    try:
        # ---- Extract app id from URL ----
        # Example: https://play.google.com/store/apps/details?id=com.example.app
        app_id = app_url.split("id=")[-1].split("&")[0]

        all_reviews = []
        continuation_token = None

        # ---- Time filter (last 60 days) ----
        cutoff_date = datetime.now() - timedelta(days=20)

        while True:
            batch, continuation_token = reviews(
                app_id,
                lang="en",
                country="in",
                sort=Sort.NEWEST,  # 🔥 ensures recent first
                count=200,  # batch size
                continuation_token=continuation_token
            )

            if not batch:
                break

            for r in batch:
                review_date = r.get("at")

                # Stop if older than 60 days
                if review_date < cutoff_date:
                    return all_reviews

                all_reviews.append({
                    "feedback": r.get("content"),
                    "rating": r.get("score"),
                    "date": review_date
                })

                # Stop if reached max limit
                if len(all_reviews) >= count:
                    return all_reviews

            # Stop if no more pages
            if continuation_token is None:
                break

        return all_reviews

    except Exception as e:
        print("❌ Error fetching reviews:", e)
        return []