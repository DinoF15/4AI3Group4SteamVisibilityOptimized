"use strict";

const element = id => document.getElementById(id);
const money = value => value.toLocaleString("en-US", {style: "currency", currency: "USD"});
const selected = id => Array.from(element(id).querySelectorAll("input:checked"), input => input.value);
const sectionButtons = [...element("sections").querySelectorAll("button")];
const features = new Map([
  ["Single-player", ["Single-player"]],
  ["Online co-op", ["Online Co-op", "Co-op", "Multi-player"]],
  ["Procedural worlds", []],
  ["Base building", []],
  ["Controller support", ["Full controller support"]],
  ["Early Access", []],
]);
let activeSection = 0;
let prices = [];

function showSection(index, moveFocus = false) {
  activeSection = index;
  sectionButtons.forEach((button, i) => {
    const panel = element(button.dataset.section);
    panel.hidden = i !== index;
    if (i === index) button.setAttribute("aria-current", "true");
    else button.removeAttribute("aria-current");
  });
  const next = sectionButtons[index + 1];
  element("next").hidden = !next;
  if (next) element("next").textContent = "Next: " + next.textContent;
  if (moveFocus) {
    const heading = element(sectionButtons[index].dataset.section).querySelector("h2");
    heading.tabIndex = -1;
    heading.focus();
  }
}

function chartRow(parent, name, value, label, href) {
  const row = document.createElement("li");
  const caption = document.createElement("div");
  caption.className = "chart-row";
  const title = document.createElement(href ? "a" : "span");
  if (href) title.href = href;
  title.textContent = name;
  const details = document.createElement("span");
  details.textContent = label;
  const meter = document.createElement("meter");
  meter.max = 1;
  meter.value = value;
  meter.setAttribute("aria-label", name + " score");
  caption.append(title, details);
  row.append(caption, meter);
  parent.append(row);
}

function quantile(q) {
  const position = q * (prices.length - 1);
  const lower = Math.floor(position);
  return prices[lower] + (prices[Math.ceil(position)] - prices[lower]) * (position - lower);
}

function updatePrice() {
  const input = element("try-price");
  const price = input.valueAsNumber;
  const showChart = prices.length > 0 && input.validity.valid && Number.isFinite(price);
  element("price-chart").hidden = !showChart;
  const output = element("price-position");
  output.textContent = "";
  if (!showChart) return;
  const low = quantile(.25);
  const median = quantile(.5);
  const high = quantile(.75);
  const maximum = Math.max(5, Math.ceil(Math.max(prices.at(-1), price) / 5) * 5);
  const percent = value => (100 * value / maximum) + "%";
  element("price-range").style.left = percent(low);
  element("price-range").style.width = percent(high - low);
  element("price-median").style.left = percent(median);
  element("price-marker").style.left = percent(price);
  element("price-max").textContent = money(maximum);
  const position = price < low ? "below" : price > high ? "above" : "within";
  output.textContent = money(price) + " is " + position + " the middle half of comparable prices.";
}

function render(assessment) {
  const {matches, strong} = assessment;
  const rows = element("matches");
  rows.replaceChildren();
  for (const game of matches) {
    chartRow(rows, game.name, game.similarity,
      game.similarity.toFixed(3) + " similarity · " + (game.price === null ? "Price unavailable" : money(game.price)),
      "https://store.steampowered.com/app/" + game.appid + "/");
  }
  element("no-matches").hidden = matches.length > 0;
  prices = matches.map(game => game.price).filter(price => price !== null).sort((a, b) => a - b);
  element("match-count").textContent = matches.length;
  element("median-price").textContent = prices.length ? money(quantile(.5)) : "Unavailable";
  element("price-summary").textContent = prices.length
    ? "The " + prices.length + " priced matches have a median USD base price of " + money(quantile(.5)) +
      ". The middle half spans " + money(quantile(.25)) + " to " + money(quantile(.75)) + "."
    : "This assessment has no comparable USD base prices.";
  element("try-price").value = element("price").value;
  element("try-price").disabled = prices.length === 0;
  updatePrice();

  const category = strong > .5 ? "Strong" : "Other";
  element("reception-label").textContent = category;
  element("prediction").textContent = "Model category: " + category;
  element("scores").replaceChildren();
  chartRow(element("scores"), "Strong", strong, strong.toFixed(3));
  chartRow(element("scores"), "Other", 1 - strong, (1 - strong).toFixed(3));
  const steps = [
    matches.length ? "Review the top matches on Steam for overlap in gameplay and audience."
      : "Add concrete gameplay details or a Steam genre and run the assessment again.",
    prices.length ? "Test your proposed price against the comparable median of " + money(quantile(.5)) + "."
      : "Look for additional Steam games with published USD base prices.",
    "Validate the reception estimate with feedback from players in your target audience.",
  ];
  element("next-steps").replaceChildren(...steps.map(step => {
    const item = document.createElement("li");
    item.textContent = step;
    return item;
  }));
}

async function start() {
  const response = await fetch("model.json");
  if (!response.ok) throw new Error("Model download failed");
  const model = await response.json();
  const retrieve = createAssessment(model);
  // AI OPTIMIZED SOLUTION: [DIRECT IMPROVEMENT] Show launch estimates and errors
  // What: Add the concept price and catalog benchmark to the existing assessment.
  // How: Extended start() to load launch.json alongside model.json and build
  //      predictors from the exported launch models.
  //      The assessment now displays the concept price, catalog median, and
  //      both methods' held-out dollar errors.
  // Why: Developers can judge the estimate against a simpler benchmark and see
  //      how far each method typically missed on later releases.

  const launchResponse = await fetch("launch.json");
  if (!launchResponse.ok) throw new Error("Launch model download failed");
  const launch = await launchResponse.json();
  const predictPrice = makePredictor(launch.price);
  const predictReception = makePredictor(launch.reception);
  function assess(...inputs) {
    const result = retrieve(...inputs);
    // AI IMPROVEMENT: Reception probability calculation
    // What: Integrates the selected reception classifier.
    // How: Initializes predictReception with makePredictor(launch.reception). Applies 1 / (1 + Math.exp(-predictReception(...inputs))) to convert logits into probabilities.
    // Why: The website should use the validation-selected model.
    result.strong = 1 / (1 + Math.exp(-predictReception(...inputs)));
    const price = Math.max(0, predictPrice(...inputs));
    // AI IMPROVEMENT: Pricing benchmark integration
    // What: Displays statistical and regression estimates.
    // How: Loads launch.json and initializes predictPrice with makePredictor(launch.price). Displays the catalog median, nonnegative prediction and held-out MAEs of $5.81 and $6.17 respectively.
    // Why: Developers should understand the relative reliability of pricing methods.
    element("benchmark").textContent = "Catalog median " + money(launch.catalogMedian) +
      ". Your planned price is " + money(element("price").valueAsNumber) + ".";
    element("estimate").textContent = "Concept estimate " + money(price) +
      ". Across " + launch.evaluation.count + " later releases, average absolute error was " +
      money(launch.evaluation.mae) + " for the concept model and " + money(launch.evaluation.baseline) +
      " for the catalog median. Both use observed USD list prices as a launch-price proxy.";
    return result;
  }
  const form = element("concept");
  const primaryCategories = new Set(["Single-player", "Online Co-op", "Full controller support"]);
  function addChoices(group, values) {
    for (const value of values) {
      const label = document.createElement("label");
      const input = document.createElement("input");
      input.type = "checkbox";
      input.value = value;
      label.append(input, value);
      element(group).append(label);
    }
  }
  addChoices("genres", model.genres.filter(genre => genre !== "Early Access"));
  addChoices("features", features.keys());
  addChoices("categories", model.categories.filter(category => !primaryCategories.has(category)));

  function filterCategories() {
    const query = element("filter").value.trim().toLowerCase();
    const labels = [...element("categories").children];
    labels.forEach(label => { label.hidden = !label.textContent.toLowerCase().includes(query); });
    element("no-categories").hidden = labels.some(label => !label.hidden);
    const count = selected("categories").length;
    element("extra-count").textContent = count ? "(" + count + " selected)" : "";
  }
  function updateTiming() {
    const released = element("release").value === "Recently released";
    element("timing").hidden = released;
    element("months").disabled = released;
  }
  function reset(loadAtlas) {
    form.reset();
    form.querySelectorAll("input[type=checkbox]").forEach(input => {
      const group = input.closest(".choices").id;
      input.checked = loadAtlas && (group === "features"
        ? ["Single-player", "Online co-op", "Procedural worlds", "Base building"].includes(input.value)
        : model.atlas[group].includes(input.value) && !features.get("Online co-op").slice(1).includes(input.value));
    });
    if (loadAtlas) {
      element("project").value = "Project Atlas";
      element("description").value = model.atlas.description;
      element("price").value = model.atlas.price;
      element("months").value = 6;
    }
    element("status").textContent = "";
    filterCategories();
    updateTiming();
  }

  element("load").addEventListener("click", () => reset(true));
  element("clear").addEventListener("click", () => { reset(false); element("project").focus(); });
  element("filter").addEventListener("input", filterCategories);
  element("categories").addEventListener("change", filterCategories);
  element("release").addEventListener("change", updateTiming);
  element("try-price").addEventListener("input", updatePrice);
  sectionButtons.forEach((button, index) => button.addEventListener("click", () => showSection(index)));
  element("next").addEventListener("click", () => showSection(activeSection + 1, true));
  element("edit").addEventListener("click", () => {
    element("results").hidden = true;
    element("intake").hidden = false;
    element("project").focus();
  });

  form.addEventListener("submit", event => {
    event.preventDefault();
    const decoder = document.createElement("textarea");
    decoder.innerHTML = element("description").value.replace(/</g, "&lt;");
    const chosenFeatures = selected("features");
    const genres = selected("genres");
    const modelGenres = chosenFeatures.includes("Early Access") ? [...genres, "Early Access"] : genres;
    const categories = [...new Set([...chosenFeatures.flatMap(feature => features.get(feature)), ...selected("categories")])];
    const cues = [];
    if (chosenFeatures.includes("Procedural worlds") && !/procedur/i.test(decoder.value)) cues.push("procedural worlds");
    if (chosenFeatures.includes("Base building") && !/build[^.]*base|base building/i.test(decoder.value)) cues.push("base building");
    render(assess([decoder.value, ...cues].join(" "), modelGenres, categories));
    element("report-title").textContent = element("project").value.trim() || "Project assessment";
    const months = element("months").value;
    const timing = !element("months").disabled && months !== "" ? months + " months until launch" : "";
    element("report-meta").textContent = ["studio", "platform", "experience", "release"]
      .map(id => element(id).value.trim()).concat(timing).filter(Boolean).join(" · ");
    element("brief").textContent = element("description").value;
    element("profile").textContent = [...genres, ...chosenFeatures, ...selected("categories")].join(" · ");
    element("intake").hidden = true;
    element("results").hidden = false;
    showSection(0);
    element("report-title").focus();
  });
  reset(true);
  for (const id of ["load", "clear", "run"]) element(id).disabled = false;
}

start().catch(() => {
  element("status").textContent = "Could not load the model. Reload this page to try again.";
});
