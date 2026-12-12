"""Flask backend for the Netflix Catalog Explorer.

Run:  python app.py   then open http://127.0.0.1:5000
"""
from flask import Flask, jsonify, render_template, request

import analysis

app = Flask(__name__)
DF = analysis.load_data()  # loaded once at start-up


def current_filter():
    return request.args.get("type", "All"), request.args.get("year", "All")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/years")
def api_years():
    years = DF["year_added"].dropna().astype(int).unique().tolist()
    return jsonify(sorted(years, reverse=True))


@app.route("/api/overview")
def api_overview():
    content_type, year = current_filter()
    df = analysis.filter_df(DF, content_type, year)
    trend_df = analysis.filter_df(DF, content_type, "All")
    data = analysis.charts(df, trend_df)
    return jsonify({
        "kpis": analysis.kpis(df),
        "insights": analysis.insights(df, data["year"], year),
        "charts": data,
    })


@app.route("/api/titles")
def api_titles():
    content_type, year = current_filter()
    df = analysis.filter_df(DF, content_type, year)
    query = request.args.get("q", "")
    page = request.args.get("page", 0, type=int)
    return jsonify(analysis.titles_page(df, query, page))


if __name__ == "__main__":
    app.run(debug=True)
