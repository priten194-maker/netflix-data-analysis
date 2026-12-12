// Frontend for the Netflix Catalog Explorer. All numbers come from the Flask API (see app.py).
(function () {
  const $ = (id) => document.getElementById(id);
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const state = { type: "All", year: "All", q: "", page: 0 };
  let charts = [];
  let lastOverview = null;

  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  const qs = (extra) => new URLSearchParams(Object.assign({ type: state.type, year: state.year }, extra)).toString();

  async function getJSON(url) {
    const res = await fetch(url);
    if (!res.ok) throw new Error("Request failed: " + url);
    return res.json();
  }

  function drawKpis(k) {
    const items = [
      [k.total.toLocaleString(), "Titles"],
      [k.movies_pct + "%", "Movies (" + k.movies.toLocaleString() + ")"],
      [k.shows_pct + "%", "TV shows (" + k.shows.toLocaleString() + ")"],
      [k.countries.toLocaleString(), "Countries"],
      [k.avg_minutes ? k.avg_minutes + " min" : "-", "Average movie length"],
    ];
    $("kpis").innerHTML = items.map((i) =>
      '<div class="kpi"><div class="n">' + i[0] + '</div><div class="l">' + i[1] + "</div></div>").join("");
    $("count").textContent = k.total.toLocaleString() + " titles shown";
  }

  function drawCharts(c) {
    charts.forEach((x) => x.destroy());
    charts = [];
    const muted = css("--muted"), grid = css("--grid"), acc = css("--accent"), alt = css("--alt");
    Chart.defaults.color = muted;
    Chart.defaults.font.family = "'IBM Plex Sans', system-ui, sans-serif";
    Chart.defaults.borderColor = grid;

    const base = { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } };
    const make = (id, cfg) => charts.push(new Chart($(id), cfg));
    const bar = (id, d, color, horizontal) => make(id, {
      type: "bar",
      data: { labels: d.labels, datasets: [{ data: d.values, backgroundColor: color, borderRadius: 3 }] },
      options: Object.assign({}, base, {
        indexAxis: horizontal ? "y" : "x",
        scales: { x: { grid: { display: !horizontal } }, y: { grid: { display: !horizontal }, beginAtZero: true } },
      }),
    });

    make("c-type", {
      type: "doughnut",
      data: { labels: c.type.labels, datasets: [{ data: c.type.values, backgroundColor: [acc, alt], borderWidth: 0 }] },
      options: { responsive: true, maintainAspectRatio: false, cutout: "58%", plugins: { legend: { position: "bottom" } } },
    });
    make("c-year", {
      type: "line",
      data: {
        labels: c.year.labels,
        datasets: [{
          data: c.year.values, borderColor: acc, backgroundColor: acc + "33", fill: true, tension: 0.25,
          pointRadius: c.year.labels.map((y) => (String(y) === state.year ? 7 : 3)),
        }],
      },
      options: Object.assign({}, base, { scales: { y: { beginAtZero: true } } }),
    });
    bar("c-country", c.country, acc, false);
    bar("c-genre", c.genre, alt, true);
    bar("c-rating", c.rating, acc, false);
    make("c-duration", {
      type: "bar",
      data: { labels: c.duration.labels, datasets: [{ data: c.duration.values, backgroundColor: alt, borderRadius: 2, categoryPercentage: 1, barPercentage: 0.96 }] },
      options: Object.assign({}, base, { scales: { y: { beginAtZero: true } } }),
    });
    bar("c-director", c.director, acc, true);
  }

  async function loadOverview() {
    lastOverview = await getJSON("/api/overview?" + qs());
    drawKpis(lastOverview.kpis);
    $("insights").innerHTML = lastOverview.insights.map((t) => "<li>" + esc(t) + "</li>").join("");
    drawCharts(lastOverview.charts);
  }

  async function loadTable() {
    const d = await getJSON("/api/titles?" + qs({ q: state.q, page: state.page }));
    state.page = d.page;
    $("rows").innerHTML = d.rows.length ? d.rows.map((r) => {
      const movie = r.type === "Movie";
      return "<tr><td>" + esc(r.title) + '</td><td><span class="pill ' + (movie ? "m" : "t") + '">' +
        (movie ? "Movie" : "TV show") + "</span></td><td>" + esc(r.country) + '</td><td class="num">' +
        esc(r.year_added || "-") + "</td><td>" + esc(r.rating) + '</td><td class="num">' + esc(r.duration || "-") + "</td></tr>";
    }).join("") : '<tr><td colspan="6">No titles match your search.</td></tr>';
    const from = d.page * d.per_page;
    $("pinfo").textContent = d.total
      ? "Showing " + (from + 1) + "-" + Math.min(from + d.per_page, d.total) + " of " + d.total.toLocaleString()
      : "0 results";
    $("prev").disabled = d.page === 0;
    $("next").disabled = d.page >= d.pages - 1;
  }

  async function refresh() {
    state.page = 0;
    await Promise.all([loadOverview(), loadTable()]);
  }

  async function init() {
    const years = await getJSON("/api/years");
    $("year").innerHTML = '<option value="All">All years</option>' +
      years.map((y) => '<option value="' + y + '">' + y + "</option>").join("");

    document.querySelectorAll(".seg button").forEach((b) => b.addEventListener("click", () => {
      document.querySelectorAll(".seg button").forEach((x) => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
      state.type = b.getAttribute("data-type");
      refresh();
    }));
    $("year").addEventListener("change", (e) => { state.year = e.target.value; refresh(); });

    let timer;
    $("q").addEventListener("input", (e) => {
      state.q = e.target.value; state.page = 0;
      clearTimeout(timer);
      timer = setTimeout(loadTable, 200);
    });
    $("prev").addEventListener("click", () => { state.page--; loadTable(); });
    $("next").addEventListener("click", () => { state.page++; loadTable(); });

    if (window.matchMedia) {
      window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
        if (lastOverview) drawCharts(lastOverview.charts);
      });
    }
    await refresh();
  }

  init().catch((err) => {
    $("count").textContent = "Could not load data. Is the Flask server running?";
    console.error(err);
  });
})();
