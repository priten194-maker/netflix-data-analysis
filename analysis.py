"""Data loading and analysis for the Netflix catalog (Pandas)."""
from pathlib import Path

import pandas as pd

DATA_PATH = Path(__file__).parent / "data" / "netflix_titles.csv"


def load_data(path: Path = DATA_PATH) -> pd.DataFrame:
    """Read the CSV and clean it."""
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found at {path}. Download netflix_titles.csv from Kaggle "
            "and put it in the data/ folder."
        )
    df = pd.read_csv(path)

    for col in ["director", "cast", "country", "rating"]:
        df[col] = df[col].fillna("Unknown")
    df = df.drop_duplicates(subset="show_id")

    df["date_added"] = pd.to_datetime(df["date_added"].str.strip(), errors="coerce")
    df["year_added"] = df["date_added"].dt.year
    df["minutes"] = pd.to_numeric(
        df["duration"].where(df["type"] == "Movie").str.replace(" min", "", regex=False),
        errors="coerce",
    )
    return df.reset_index(drop=True)


def filter_df(df: pd.DataFrame, content_type: str = "All", year: str = "All") -> pd.DataFrame:
    """Apply the type and year filters."""
    if content_type in ("Movie", "TV Show"):
        df = df[df["type"] == content_type]
    if year != "All":
        df = df[df["year_added"] == int(year)]
    return df


def top_counts(series: pd.Series, n: int = 10, skip_unknown: bool = True) -> dict:
    """Split comma-separated values, count them and return the top n."""
    items = series.str.split(",").explode().str.strip()
    items = items[items != ""]
    if skip_unknown:
        items = items[items != "Unknown"]
    counts = items.value_counts().head(n)
    return {"labels": counts.index.tolist(), "values": [int(v) for v in counts.values]}


def duration_histogram(minutes: pd.Series, width: int = 20) -> dict:
    """Bin movie lengths into buckets of `width` minutes."""
    minutes = minutes.dropna()
    if minutes.empty:
        return {"labels": [], "values": []}
    start = int(minutes.min() // 10 * 10)
    end = int(-(-(minutes.max() + 1) // width) * width)
    edges = list(range(start, end + width, width))
    binned = pd.cut(minutes, bins=edges, right=False).value_counts(sort=False)
    labels = [f"{int(i.left)}-{int(i.right)}" for i in binned.index]
    return {"labels": labels, "values": [int(v) for v in binned.values]}


def kpis(df: pd.DataFrame) -> dict:
    total = len(df)
    movies = int((df["type"] == "Movie").sum())
    shows = int((df["type"] == "TV Show").sum())
    countries = df["country"].str.split(",").explode().str.strip()
    countries = countries[(countries != "") & (countries != "Unknown")]
    avg = df["minutes"].mean()
    return {
        "total": total,
        "movies": movies,
        "shows": shows,
        "movies_pct": round(movies / total * 100, 1) if total else 0,
        "shows_pct": round(shows / total * 100, 1) if total else 0,
        "countries": int(countries.nunique()),
        "avg_minutes": int(round(avg)) if pd.notna(avg) else None,
    }


def insights(df: pd.DataFrame, trend: dict, year: str = "All") -> list:
    """Plain-language findings for the current filter."""
    if df.empty:
        return ["No titles match these filters."]
    k = kpis(df)
    out = []
    if k["movies"] >= k["shows"]:
        out.append(f"Movies are the larger share: {k['movies_pct']}% of the titles shown.")
    else:
        out.append(f"TV shows are the larger share: {k['shows_pct']}% of the titles shown.")
    if year == "All" and trend["values"]:
        i = max(range(len(trend["values"])), key=trend["values"].__getitem__)
        out.append(f"Most titles were added in {trend['labels'][i]} ({trend['values'][i]:,}).")
    c = top_counts(df["country"], 3)
    if c["labels"]:
        out.append("Top producing countries: " + ", ".join(
            f"{l} ({v:,})" for l, v in zip(c["labels"], c["values"])) + ".")
    g = top_counts(df["listed_in"], 3)
    if g["labels"]:
        out.append("Most common genres: " + ", ".join(g["labels"]) + ".")
    r = df["rating"].value_counts()
    r = r[~r.index.str.endswith("min") & (r.index != "Unknown")]
    if not r.empty:
        out.append(f"The most common rating is {r.index[0]} ({int(r.iloc[0]):,} titles).")
    return out


def charts(df: pd.DataFrame, trend_df: pd.DataFrame) -> dict:
    """All chart data. `trend_df` ignores the year filter so the yearly trend stays visible."""
    yearly = trend_df["year_added"].dropna().astype(int).value_counts().sort_index()
    trend = {"labels": yearly.index.tolist(), "values": [int(v) for v in yearly.values]}

    ratings = df["rating"].value_counts()
    ratings = ratings[~ratings.index.str.endswith("min") & (ratings.index != "Unknown")].head(8)

    return {
        "type": {"labels": ["Movies", "TV shows"],
                 "values": [int((df["type"] == "Movie").sum()), int((df["type"] == "TV Show").sum())]},
        "year": trend,
        "country": top_counts(df["country"]),
        "genre": top_counts(df["listed_in"]),
        "rating": {"labels": ratings.index.tolist(), "values": [int(v) for v in ratings.values]},
        "duration": duration_histogram(df["minutes"]),
        "director": top_counts(df["director"]),
    }


def titles_page(df: pd.DataFrame, query: str = "", page: int = 0, per_page: int = 12) -> dict:
    """One page of the searchable catalog table."""
    q = query.strip().lower()
    if q:
        text = (df["title"].fillna("") + " " + df["director"] + " " + df["country"]).str.lower()
        df = df[text.str.contains(q, regex=False)]
    total = len(df)
    pages = max(1, -(-total // per_page))
    page = min(max(page, 0), pages - 1)
    chunk = df.iloc[page * per_page:(page + 1) * per_page]
    rows = [{
        "title": r.title,
        "type": r.type,
        "country": r.country.split(",")[0].strip(),
        "year_added": int(r.year_added) if pd.notna(r.year_added) else None,
        "rating": r.rating,
        "duration": r.duration if isinstance(r.duration, str) else "",
    } for r in chunk.itertuples()]
    return {"rows": rows, "total": total, "page": page, "pages": pages, "per_page": per_page}
