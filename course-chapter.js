(() => {
    const chapter = document.querySelector("#chapter-one");
    if (!chapter) return;

    const lessons = Array.from(chapter.querySelectorAll(".chapter-drawer"));
    const mapLinks = Array.from(chapter.querySelectorAll(".chapter-map a"));
    const pager = chapter.querySelector(".chapter-pager");
    const previous = pager.querySelector(".chapter-previous");
    const next = pager.querySelector(".chapter-next");
    const byHash = new Map(lessons.map(lesson => [`#${lesson.id}`, lesson]));

    function setNeighbor(link, lesson) {
        link.hidden = !lesson;
        if (lesson) {
            link.href = `#${lesson.id}`;
            link.querySelector("strong").textContent = lesson.querySelector("summary strong").textContent;
        }
    }

    function show(lesson) {
        chapter.closest("details").open = true;
        for (const drawer of lessons) {
            drawer.hidden = drawer !== lesson;
            if (drawer !== lesson) drawer.open = false;
        }
        lesson.open = true;
        for (const link of mapLinks) {
            if (link.hash === `#${lesson.id}`) link.setAttribute("aria-current", "location");
            else link.removeAttribute("aria-current");
        }
        const index = lessons.indexOf(lesson);
        setNeighbor(previous, lessons[index - 1]);
        setNeighbor(next, lessons[index + 1]);
        pager.hidden = false;
    }

    chapter.addEventListener("click", event => {
        const link = event.target.closest("a");
        if (!link || event.defaultPrevented || event.button !== 0 ||
            event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        const hash = link.hash;
        const lesson = byHash.get(hash);
        if (!lesson) return;
        event.preventDefault();
        show(lesson);
        if (location.hash !== hash) location.hash = hash;
        else lesson.scrollIntoView({ block: "start" });
        lesson.querySelector("summary").focus({ preventScroll: true });
    });

    window.addEventListener("hashchange", () => {
        const lesson = byHash.get(location.hash);
        if (lesson) {
            show(lesson);
            lesson.scrollIntoView({ block: "start" });
        } else if (!location.hash) {
            show(lessons[0]);
        }
    });

    const initial = byHash.get(location.hash);
    show(initial || lessons[0]);
    if (initial) requestAnimationFrame(() => initial.scrollIntoView({ block: "start" }));
})();
