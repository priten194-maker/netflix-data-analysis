# Netflix Catalog Explorer

**Live demo:** https://netflix-data-analysis-atw2.onrender.com

A small web app that analyses the public Netflix Movies and TV Shows dataset. A **Python (Flask + Pandas) backend** cleans the data and serves it as a JSON API, and a **JavaScript frontend** (Chart.js) draws the charts, filters and searchable catalog table.

## Features
- KPI tiles: total titles, movie and TV show share, countries, average movie length
- Filters by content type and by year added
- 7 charts: movies vs TV shows, titles added per year, top countries, top genres, ratings, movie length, top directors
- Auto-generated key insights that change with the filters
- Searchable, paginated catalog table

## Tech stack
Python 3, Flask, Pandas, Chart.js, HTML and CSS

## Project structure
```
netflix-data-analysis/
├── app.py              # Flask app and API routes
├── analysis.py         # Pandas: loading, cleaning and analysis
├── requirements.txt
├── data/
│   └── netflix_titles.csv   # you add this file (see below)
├── templates/
│   └── index.html
└── static/
    ├── css/style.css
    └── js/app.js
```

## API
| Route | What it returns |
|---|---|
| `GET /api/years` | Years in which titles were added |
| `GET /api/overview?type=&year=` | KPIs, insights and all chart data |
| `GET /api/titles?type=&year=&q=&page=` | One page of the catalog table |

`type` is `All`, `Movie` or `TV Show`. `year` is `All` or a year such as `2019`.

## Setup
1. Download `netflix_titles.csv` from [Kaggle](https://www.kaggle.com/datasets/shivamb/netflix-shows) and put it in the `data/` folder.
2. Create a virtual environment and install the packages:
   ```bash
   python -m venv venv
   venv\Scripts\activate          # Windows
   source venv/bin/activate       # Mac/Linux
   pip install -r requirements.txt
   ```
3. Start the server:
   ```bash
   python app.py
   ```
4. Open http://127.0.0.1:5000 in your browser.

## Data cleaning steps
1. Filled missing director, cast, country and rating values with "Unknown"
2. Dropped duplicate rows
3. Converted `date_added` to dates and extracted the year
4. Pulled movie minutes out of the `duration` column
5. Split multi-value columns (country, genre, director) so each value is counted separately

## Author
Riten Patel | [GitHub](https://github.com/priten194-maker)

