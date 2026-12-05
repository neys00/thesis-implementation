"use strict";
const get = id => document.getElementById(id);
const escapeHTML = value => String(value).replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
})[c]);
const formatCount = value => Number(value).toLocaleString("en-US");
// A smooth displacement illustrates how a design follows the placement grid.
// The Studio runs its fitted TPS separately on the uploaded artwork.
function drawWarpStudy() {
    const canvas = get("warpGrid");
    const ctx = canvas.getContext("2d");
    const offset = Number(get("warpOffset").value);
    get("warpValue").value = (offset > 0 ? "+" : "") + offset + "%";
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    function point(x, y) {
        const influence = (1 - x * x) ** 2 * (1 - y * y) ** 2;
        return [350 + x * 282 + offset * .95 * influence, 140 + y * 110];
    }
    function stroke(curve, color, width) {
        ctx.beginPath();
        for (let i = 0; i <= 80; i++) {
            const pos = point(...curve(i / 80));
            if (i === 0) ctx.moveTo(...pos);
            else ctx.lineTo(...pos);
        }
        ctx.strokeStyle = color;
        ctx.lineWidth = width;
        ctx.stroke();
    }
    const palette = getComputedStyle(canvas);
    const mesh = palette.getPropertyValue("--mesh").trim();
    const ink = palette.color;
    for (let i = 0; i < 7; i++) {
        const n = i / 3 - 1;
        stroke(t => [n, 2 * t - 1], mesh, 1.6);
        stroke(t => [2 * t - 1, n], mesh, 1.6);
    }
    for (const radius of [27, 36]) {
        stroke(t => [radius / 282 * Math.cos(2*Math.PI*t), radius / 110 * Math.sin(2*Math.PI*t)], ink, 3);
    }
    for (let i = 0; i < 16; i++) {
        const angle = i * Math.PI / 8;
        stroke(t => [(38 + 28*t) * Math.cos(angle + .13*t) / 282,
                     (38 + 28*t) * Math.sin(angle + .13*t) / 110], ink, 3);
    }
    ctx.fillStyle = ink;
    ctx.beginPath();
    ctx.arc(...point(0, 0), 5, 0, 2*Math.PI);
    ctx.fill();
}
get("warpOffset").addEventListener("input", drawWarpStudy);
drawWarpStudy();
function tableMarkup(ariaLabel, headers, rows) {
    const header = headers.map(item => `<th scope="col">${escapeHTML(item)}</th>`).join("");
    const body = rows.map(row => `<tr>${row.map((cell, index) => index === 0
        ? `<th scope="row">${escapeHTML(cell)}</th>`
        : `<td>${escapeHTML(cell)}</td>`).join("")}</tr>`).join("");
    return `<div class="research-table-wrap"><table class="research-table" aria-label="${escapeHTML(ariaLabel)}"><thead><tr>${header}</tr></thead><tbody>${body}</tbody></table></div>`;
}

function detailMarkup(data) {
    const segmentation = data.segmentation;
    const tpsRows = data.tps_outputs.map(row => [
        row.region,
        formatCount(row.planned),
        formatCount(row.complete),
        `${(row.complete / row.planned * 100).toFixed(2)}%`
    ]);
    tpsRows.push([
        "Total",
        formatCount(data.tps_totals.planned),
        formatCount(data.tps_totals.complete),
        `${data.tps_totals.completion_rate.toFixed(2)}%`
    ]);
    const unetRows = data.dataset.unet_partitions.map(row => [
        row.partition,
        formatCount(row.original),
        formatCount(row.samples)
    ]);
    unetRows.push(["Total", formatCount(data.dataset.unet_totals.original), formatCount(data.dataset.unet_totals.samples)]);
    const cycleRows = data.dataset.cyclegan_partitions.map(row => [
        row.partition,
        formatCount(row.domain_a),
        formatCount(row.domain_b)
    ]);
    cycleRows.push(["Total", formatCount(data.dataset.cyclegan_totals.domain_a), formatCount(data.dataset.cyclegan_totals.domain_b)]);
    const cycleMetricRows = data.cyclegan_reconstruction.map(row => [row.metric, row.domain_a, row.domain_b]);
    return `<section class="detail-block">
        <h3>U-Net segmentation / test set</h3>
        ${tableMarkup("U-Net segmentation test performance", ["Measure", "Result"], [
            ["Training epochs", segmentation.epochs],
            ["Unaugmented test images", formatCount(segmentation.test_images)],
            ["Mean Dice coefficient", segmentation.mean_dice.toFixed(4)],
            ["Dice standard deviation", segmentation.dice_std.toFixed(4)],
            ["Mean IoU", segmentation.mean_iou.toFixed(4)],
            ["IoU standard deviation", segmentation.iou_std.toFixed(4)]
        ])}
        <p>${escapeHTML(segmentation.interpretation)}</p>
    </section>
    <section class="detail-block">
        <h3>TPS output generation / by region</h3>
        ${tableMarkup("TPS output generation by body region", ["Region", "Planned", "Complete", "Rate"], tpsRows)}
        <p>All ${formatCount(data.tps_totals.complete)} inspected warped masks passed the established technical-integrity requirements. This does not measure anatomical placement accuracy.</p>
    </section>
    <section class="detail-block">
        <h3>Dataset partitions / U-Net</h3>
        ${tableMarkup("U-Net dataset partitions", ["Partition", "Original", "Final samples"], unetRows)}
        <p>${escapeHTML(data.dataset.augmentation_note)}</p>
    </section>
    <section class="detail-block">
        <h3>Dataset partitions / CycleGAN</h3>
        ${tableMarkup("CycleGAN unpaired dataset partitions", ["Partition", "Domain A", "Domain B"], cycleRows)}
        <p>Domain A contains TPS-generated previews; Domain B contains real tattoo photographs. They are independent, unpaired image collections.</p>
    </section>
    <section class="detail-block">
        <h3>CycleGAN / reconstruction</h3>
        ${tableMarkup("CycleGAN cycle-reconstruction metrics by domain", ["Metric", "Domain A", "Domain B"], cycleMetricRows)}
        <p>These metrics describe reconstruction fidelity between inputs and cycle-reconstructed outputs, not the photorealism of directly translated previews.</p>
    </section>
`;
}

function referenceMarkup(reference, index) {
    const url = new URL(reference.url);
    if (url.protocol !== "https:") throw new Error("Research references must use HTTPS.");
    return `<article class="reference-row">
        <span class="reference-index">${String(index + 1).padStart(2, "0")}</span>
        <div class="reference-copy">
            <h3>${escapeHTML(reference.title)}</h3>
            <p>${escapeHTML(reference.authors)} / ${escapeHTML(reference.venue)} / ${escapeHTML(reference.year)}</p>
        </div>
        <a class="reference-link" href="${escapeHTML(url.href)}" target="_blank" rel="noopener noreferrer" aria-label="Open reference: ${escapeHTML(reference.title)}">
            <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 13 13 3M5 3h8v8"></path></svg>
        </a>
    </article>`;
}

function bibtex(citations) {
    return citations.map(reference => {
        const fields = Object.entries(reference.bibtex_fields)
            .map(([key, value]) => `  ${key} = {${String(value)}}`)
            .join(",\n");
        return `@${reference.type}{${reference.key},\n${fields}\n}`;
    }).join("\n\n") + "\n";
}


function disclosure(title, description, prefix = "") {
    return `<details><summary>${prefix}${escapeHTML(title)}</summary><p>${escapeHTML(description)}</p></details>`;
}
function forwardComparison(rows) {
    const forward = rows.slice(0, 2);
    return [["FID", 2, 300], ["KID", 3, 0.12]].map(([metric, column, maximum]) => {
        const bars = forward.map(row => `<li>
            <span>${escapeHTML(row[1])}</span><strong>${escapeHTML(row[column])}</strong>
            <i aria-hidden="true" style="--length:${100 * Number(row[column]) / maximum}%"></i>
        </li>`).join("");
        return `<figure><figcaption><b>${metric}</b><span>Lower is closer</span></figcaption>
            <ul>${bars}</ul><div class="plot-axis" aria-hidden="true"><span>0</span><span>${maximum}</span></div></figure>`;
    }).join("");
}
const stageImages = [
    ["body", "Body photograph and tattoo design", "Recorded source images", "The study covers still photographs of arms, legs and backs."],
    ["design", "Image and mask pair", "Normalized image and binary mask", "Training augmentation applies only to the segmentation training split."],
    ["mask", "Design image", "Binary foreground mask", "Small foreground regions and low contrast can reduce overlap."],
    ["tps", "Artwork, mask and placement controls", "Warped mask and TPS composite", "Output integrity measures file and mask validity. Anatomical alignment needs separate evaluation."],
    ["crop", "Composite crop", "Translated crop", "Changes to tattoo edges and surrounding skin were visible in the qualitative results."],
    ["export", "Composite and assisted result", "Photo-resolution export", "Functional tests cover the recorded workflows."]
];
function stageMarkup(method, index) {
    const [image, input, output, limit] = stageImages[index];
    return `<details name="pipeline-stage"><summary><span>${String(index+1).padStart(2,"0")}</span>${escapeHTML(method[0])}</summary>
        <div class="stage-detail"><img src="plates/BACK-04-${image}.webp" loading="lazy" alt="BACK-04 Studio example: ${image}">
        <div><dl><dt>Input</dt><dd>${escapeHTML(input)}</dd><dt>Output</dt><dd>${escapeHTML(output)}</dd></dl>
        <p>${escapeHTML(method[1])}</p><small>${escapeHTML(limit)}</small></div></div></details>`;
}
const evidenceNotes = {
    body: "Original body photograph used for placement.",
    design: "Tattoo image supplied to the extraction step.",
    mask: "Binary foreground recorded during U-Net extraction.",
    tps: "Export of the geometrically warped composite.",
    crop: "First CycleGAN pass on the composite crop, before pigment integration.",
    export: "Studio export after the two translation passes and pigment integration.",
    pair: "Both exports use the same placement. Move the divider to inspect their edges."
};
function showEvidence() {
    const sample = get("caseChoice").value;
    const stage = get("stageChoice").value;
    const pair = stage === "pair";
    const compare = pair || stage === "side";
    const path = slug => `plates/${sample}-${slug}.webp`;
    const base = get("galleryBase"), overlay = get("galleryOverlay");
    base.src = path(compare ? "tps" : stage);
    base.alt = sample + " — " + (compare ? evidenceNotes.tps : evidenceNotes[stage]);
    overlay.hidden = !compare;
    if (compare) { overlay.src = path("export"); overlay.alt = sample + " refined export"; }
    document.querySelector(".wipe").hidden = !pair;
    get("lightbox").classList.toggle("paired", pair);
    get("lightbox").classList.toggle("side-by-side", stage === "side");
    get("plateNote").textContent = sample + " · " + (stage === "side" ? "TPS composite on the left. Refined Studio export on the right." : evidenceNotes[stage]);
    get("openPlate").href = compare ? overlay.src : base.src;
}
get("caseChoice").onchange = get("stageChoice").onchange = showEvidence;
get("wipe").oninput = e => get("lightbox").style.setProperty("--wipe", e.target.value + "%");
showEvidence();
function render(data) {
    get("studyTitle").textContent = data.study_title;
    get("intro").textContent = data.intro;
    get("pipeline").innerHTML = [["Image input", "In the Studio, the body photograph supplies the placement surface and the design supplies the foreground to extract."], ...data.methods].map(stageMarkup).join("");
    get("pipeline").firstElementChild.open = true;
    get("stats").innerHTML = data.kpis.map((item,index) => {
        const scale = index < 2 ? `<div class="overlap-scale" style="--score:${100 * Number(item.display)}%" aria-hidden="true"><i></i></div><small>0 — 1 overlap scale</small>` : "";
        return `<div><strong>${escapeHTML(item.display)}</strong><span>${escapeHTML(item.label)}</span>${scale}</div>`;
    }).join("");
    const totals = data.dataset.unet_totals;
    get("partitions").innerHTML = data.dataset.unet_partitions.map(r =>
        `<div style="--share:${r.original / totals.original}"><strong>${formatCount(r.original)}</strong><span>${escapeHTML(r.partition)}</span></div>`).join("");
    get("datasetNote").textContent = `The ${formatCount(totals.original)} annotated originals yielded ${formatCount(totals.samples)} samples after training-only augmentation. Dice and IoU summarize 90 held-out images. The batch produced ${formatCount(data.tps_totals.complete)} complete sets from ${formatCount(data.tps_totals.planned)} planned placements.`;
    get("details").innerHTML = `<div><h3>Image collections</h3><ul>${data.dataset.sources.map(s => `<li>${escapeHTML(s)}</li>`).join("")}</ul></div>` + detailMarkup(data);
    get("forwardComparison").innerHTML = forwardComparison(data.distribution_rows);
    get("cycleResults").innerHTML = tableMarkup("Table 17, mean cycle reconstruction scores", ["Measure", "Domain A", "Domain B"], data.cyclegan_reconstruction.map(r => [r.metric,r.domain_a,r.domain_b]));
    get("distribution").innerHTML = tableMarkup("Held-out distributional similarity, Table 16", ["Direction","Output","FID","KID","KID SD"], data.distribution_rows);
    get("interpretation").textContent = data.distribution_interpretation;
    get("functional").innerHTML = tableMarkup("End-to-end functional tests, Tables 18 and 19", ["Cohort","Passed","Rate","Test coverage"], data.functional_results);
    get("definitions").innerHTML = data.evaluation.map(([title, explanation]) => disclosure(title, explanation)).join("");
    get("limits").innerHTML = data.limitations.map(item => `<li><strong>${escapeHTML(item.title)}.</strong> ${escapeHTML(item.description)}</li>`).join("");
    get("referenceList").innerHTML = data.citations.map(referenceMarkup).join("");
    get("downloadBib").onclick = () => {
        const url = URL.createObjectURL(new Blob([bibtex(data.citations)], {type:"application/x-bibtex"}));
        const link = document.createElement("a");
        link.href = url;
        link.download = "imprint-references.bib";
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
    };
}

const host = window.parent;
const frame = window.frameElement;
const main = document.querySelector("main");
const nav = document.querySelector("nav");
const links = Array.from(nav.querySelectorAll("a"));
const sectionChoice = get("sectionChoice");
for (const link of links) {
    sectionChoice.add(new Option(link.textContent, link.hash));
}
const sections = links.map(link => get(link.hash.slice(1)));
const scroller = frame?.closest('[data-testid="stMain"]') || host.document.scrollingElement;
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
const reveals = new IntersectionObserver(entries => {
    for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        entry.target.classList.add("visible");
        reveals.unobserve(entry.target);
    }
});
document.querySelectorAll("main > section > header, .comparison-plots").forEach(el => reveals.observe(el));
let ready = false;
let height = 0;
let scheduled = false;

function send(type, extra = {}) {
    host.postMessage({isStreamlitMessage:true, type, ...extra}, "*");
}
function update() {
    scheduled = false;
    if (!ready) return;
    const nextHeight = Math.ceil(main.getBoundingClientRect().height);
    if (nextHeight !== height) {
        height = nextHeight;
        send("streamlit:setFrameHeight", {height});
    }
    const frameTop = frame?.getBoundingClientRect().top || 0;
    const offset = Math.max(0, Math.min(height - nav.offsetHeight, -frameTop));
    nav.style.transform = `translateY(${offset}px)`;
    nav.style.setProperty("--progress", Math.min(100, 100 * offset / Math.max(1, height - scroller.clientHeight)) + "%");
    const threshold = nav.offsetHeight + 12;
    let selected = sections[0];
    for (const section of sections) {
        if (frameTop + section.offsetTop <= threshold) selected = section;
    }
    if (scroller.scrollTop + scroller.clientHeight >= scroller.scrollHeight - 2) selected = sections.at(-1);
    const active = links[sections.indexOf(selected)];
    sectionChoice.value = active.hash;
    if (!active.hasAttribute("aria-current")) {
        links.forEach(link => link.removeAttribute("aria-current"));
        active.setAttribute("aria-current", "location");
    }
}
function queue() {
    if (!scheduled) {
        scheduled = true;
        requestAnimationFrame(update);
    }
}
function jump(hash, smooth = false) {
    const section = get(hash.slice(1));
    if (!section || !frame) return;
    const top = scroller.scrollTop + frame.getBoundingClientRect().top + section.getBoundingClientRect().top - nav.offsetHeight - 6;
    scroller.scrollTo({top, behavior:smooth && !reducedMotion.matches ? "smooth" : "instant"});
    if (smooth) section.focus({preventScroll:true});
}
function navigateSection(hash) {
    if (host.location.hash !== hash) host.history.pushState(host.history.state, "", hash);
    jump(hash, true);
}
sectionChoice.addEventListener("change", () => navigateSection(sectionChoice.value));
main.addEventListener("click", event => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    navigateSection(link.hash);
});
host.addEventListener("hashchange", () => jump(host.location.hash || "#overview"));
scroller.addEventListener("scroll", queue, {passive:true});
host.addEventListener("resize", queue);
new ResizeObserver(queue).observe(main);
window.addEventListener("message", event => {
    if (event.source !== host || event.data?.type !== "streamlit:render") return;
    const args = event.data.args;
    get("workspaceTokens").textContent = args.tokens;
    document.documentElement.dataset.theme = args.dark ? "dark" : "light";
    if (!ready) {
        render(args.content);
        ready = true;
        update();
        if (host.location.hash) {
            // Wait for Streamlit to apply the posted iframe height before scrolling.
            const restore = () => {
                if (frame && Math.abs(frame.clientHeight - height) > 2) return;
                observer.disconnect();
                jump(host.location.hash);
            };
            const observer = new ResizeObserver(restore);
            if (frame) observer.observe(frame);
        }
    }
    queue();
});
send("streamlit:componentReady", {apiVersion:1});
