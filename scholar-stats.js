(() => {
    const panel = document.querySelector(".scholar-panel");
    if (!panel || !/^https?:$/.test(location.protocol)) return;

    const url = new URL("scholar-stats.json", document.currentScript.src);
    const lang = document.documentElement.lang;
    const chinese = lang === "zh-CN";
    const integer = value => Number.isSafeInteger(value) && value >= 0;
    const number = new Intl.NumberFormat(lang);

    fetch(url, { cache: "no-cache" })
        .then(response => response.ok ? response.json() : null)
        .then(data => {
            if (!data || !/^\d{4}-\d{2}-\d{2}$/.test(data.updated) || !integer(data.since)) return;
            const time = panel.querySelector("time");
            const date = new Date(data.updated + "T00:00:00Z");
            if (!Number.isFinite(date.getTime()) || data.updated < time.dateTime) return;

            const rows = ["citations", "h_index", "i10_index"].map(key => data.metrics?.[key]);
            if (!rows.every(row => Array.isArray(row) && row.length === 2 && row.every(integer))) return;
            if (!Array.isArray(data.annual) || !data.annual.length ||
                !data.annual.every(entry => integer(entry.year) && integer(entry.citations))) return;
            const annual = [...data.annual].sort((a, b) => a.year - b.year).slice(-8);

            panel.querySelector(".scholar-total strong").textContent = number.format(rows[0][0]);
            const table = panel.querySelector(".scholar-metrics");
            table.tHead.rows[0].cells[2].textContent = chinese ? `自${data.since}年起` : `Since ${data.since}`;
            rows.forEach((row, i) => {
                row.forEach((value, j) => { table.tBodies[0].rows[i].cells[j + 1].textContent = number.format(value); });
            });
            time.dateTime = data.updated;
            const formatted = new Intl.DateTimeFormat(lang, { dateStyle: "medium", timeZone: "UTC" }).format(date);
            time.textContent = chinese ? `更新于${formatted}` : `Updated ${formatted}`;

            const chart = panel.querySelector(".citation-chart");
            const bars = chart.querySelector(".citation-bars");
            const template = bars.firstElementChild.cloneNode(true);
            const max = Math.max(...annual.map(entry => entry.citations));
            const step = Math.max(5, Math.ceil(max / 40) * 10);
            chart.style.setProperty("--citation-max", step * 4);
            bars.style.gridTemplateColumns = `repeat(${annual.length}, minmax(0, 1fr))`;
            const firstYear = annual[0].year;
            const lastYear = annual[annual.length - 1].year;
            bars.setAttribute("aria-label", chinese ? `${firstYear}至${lastYear}年各年度引用次数` : `Citations per year, ${firstYear} to ${lastYear}`);
            bars.replaceChildren(...annual.map(({ year, citations }) => {
                const bar = template.cloneNode(true);
                const label = chinese ? `${year}年：${citations}次引用` : `${year}: ${citations} citations`;
                bar.title = label;
                bar.setAttribute("aria-label", label);
                bar.querySelector(".citation-bar").style.setProperty("--citations", citations);
                bar.querySelector(".citation-bar span").textContent = citations;
                bar.querySelector(".citation-year").textContent = year;
                return bar;
            }));
            chart.querySelectorAll(".citation-axis span").forEach((tick, i) => {
                tick.textContent = (4 - i) * step;
            });
        })
        .catch(() => { /* Keep the embedded snapshot when the live file is unavailable. */ });
})();
