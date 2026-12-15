const button = document.querySelector("#refresh");
let loaded = false;

button.addEventListener("click", () => load());
load();

async function load() {
  button.disabled = true;
  button.textContent = "Refreshing…";
  try {
    const response = await fetch("/api/briefing", { cache: "no-store" });
    if (!response.ok) {
      throw new Error("The briefing could not be prepared.");
    }
    render(await response.json());
    loaded = true;
  } catch (error) {
    if (!loaded) {
      document.querySelector("#greeting").textContent = "The briefing could not be prepared.";
    }
  } finally {
    button.disabled = false;
    button.textContent = "Refresh";
  }
}

function render(briefing) {
  text("#greeting", briefing.greeting);
  text("#date-line", briefing.date_label);
  text("#headline", briefing.headline);
  text("#composer-note", briefing.composer_note);
  text("#assistant-note", briefing.assistant_note);
  const banner = document.querySelector("#banner");
  if (briefing.sample_notice) {
    banner.hidden = false;
    banner.textContent = briefing.sample_notice;
  } else {
    banner.hidden = true;
  }
  renderSources(briefing.sources || []);
  text("#today-intro", briefing.narrative.today);
  text("#coming-intro", briefing.narrative.coming_up);
  text("#waiting-intro", briefing.narrative.waiting);
  text("#deadlines-intro", briefing.narrative.deadlines);
  renderEvents("#today", briefing.today, false);
  renderEvents("#coming", briefing.coming_up, true);
  renderWaiting(briefing.waiting || []);
  renderDeadlines(briefing.deadlines || []);
  renderCrm(briefing);
}

function renderSources(sources) {
  const list = document.querySelector("#sources");
  list.replaceChildren();
  for (const source of sources) {
    const item = document.createElement("li");
    const dot = document.createElement("span");
    dot.className = `dot ${source.status}`;
    item.append(dot, document.createTextNode(`${source.label} — ${source.detail}`));
    list.append(item);
  }
}

function renderEvents(selector, items, showDay) {
  const root = document.querySelector(selector);
  root.replaceChildren();
  if (!items.length) {
    root.append(empty("Nothing in this section."));
    return;
  }
  for (const item of items) {
    const card = document.createElement("article");
    card.className = "card event";
    const when = document.createElement("div");
    when.className = "when";
    when.textContent = showDay ? item.day_label : timeRange(item);
    if (showDay) {
      const time = document.createElement("div");
      time.textContent = timeRange(item);
      when.append(time);
    }
    const body = document.createElement("div");
    const title = document.createElement("h3");
    title.className = "title";
    title.textContent = item.title;
    body.append(title);
    if (item.flags && item.flags.length) {
      const badges = document.createElement("div");
      badges.className = "badges";
      for (const flag of item.flags) {
        const badge = document.createElement("span");
        badge.className = `badge ${flag}`;
        badge.textContent = flag === "duplicate" ? "Duplicate" : "Clash";
        badges.append(badge);
      }
      body.append(badges);
    }
    meta(body, people(item.attendees));
    meta(body, item.location);
    for (const note of item.notes || []) {
      const line = document.createElement("p");
      line.className = "note";
      line.textContent = note;
      body.append(line);
    }
    cite(body, item.citations);
    card.append(when, body);
    root.append(card);
  }
}

function renderWaiting(items) {
  const root = document.querySelector("#waiting");
  root.replaceChildren();
  if (!items.length) {
    root.append(empty("Nobody is waiting."));
    return;
  }
  for (const item of items) {
    const card = document.createElement("article");
    card.className = "card person";
    const when = document.createElement("div");
    when.className = "when";
    when.textContent = item.received_label;
    const body = document.createElement("div");
    const title = document.createElement("h3");
    title.className = "title";
    title.textContent = item.sender_name;
    body.append(title);
    meta(body, item.sender_email);
    const subject = document.createElement("p");
    subject.className = "note";
    subject.textContent = item.subject;
    const snippet = document.createElement("p");
    snippet.className = "note";
    snippet.textContent = item.snippet;
    body.append(subject, snippet);
    cite(body, item.citations);
    card.append(when, body);
    root.append(card);
  }
}

function renderDeadlines(items) {
  const root = document.querySelector("#deadlines");
  root.replaceChildren();
  if (!items.length) {
    root.append(empty("No dated asks."));
    return;
  }
  for (const item of items) {
    const card = document.createElement("article");
    card.className = "card deadline";
    const when = document.createElement("div");
    when.className = "when";
    when.textContent = item.due_label;
    const body = document.createElement("div");
    const title = document.createElement("h3");
    title.className = "title";
    title.textContent = item.summary;
    body.append(title);
    if (item.overdue) {
      const badge = document.createElement("span");
      badge.className = "badge overdue";
      badge.textContent = "Overdue";
      const badges = document.createElement("div");
      badges.className = "badges";
      badges.append(badge);
      body.append(badges);
    }
    meta(body, item.requester);
    cite(body, item.citations);
    card.append(when, body);
    root.append(card);
  }
}

function renderCrm(briefing) {
  const section = document.querySelector("#crm-section");
  const crm = briefing.crm;
  if (!crm) {
    section.hidden = true;
    return;
  }
  section.hidden = false;
  text("#crm-intro", briefing.narrative.crm);
  const warnings = document.querySelector("#crm-warnings");
  warnings.replaceChildren();
  for (const warning of crm.warnings || []) {
    const line = document.createElement("p");
    line.className = "warning";
    line.textContent = warning;
    warnings.append(line);
  }
  renderMeetings(crm);
  renderDeals("#crm-stale", crm.stale, true);
  renderDeals("#crm-pipeline", crm.pipeline, false);
}

function renderMeetings(crm) {
  const root = document.querySelector("#crm-meetings");
  root.replaceChildren();
  const meetings = crm.meetings || [];
  if (!meetings.length) {
    if (crm.status !== "failed") root.append(empty("No meetings to match."));
    return;
  }
  for (const meeting of meetings) {
    const card = document.createElement("article");
    card.className = "card prep";
    const when = document.createElement("div");
    when.className = "when";
    when.textContent = meeting.time_label;
    const body = document.createElement("div");
    const title = document.createElement("h3");
    title.className = "title";
    title.textContent = meeting.title;
    body.append(title);
    if (meeting.account_name) {
      const account = document.createElement("p");
      account.className = "note";
      account.textContent = meeting.account_name;
      body.append(account);
      meta(body, meeting.account_meta);
    }
    if (meeting.gap) {
      const gap = document.createElement("p");
      gap.className = "gap";
      gap.textContent = meeting.gap;
      body.append(gap);
    }
    for (const opportunity of meeting.opportunities || []) {
      body.append(dealBlock(opportunity, true));
    }
    cite(body, meeting.citations);
    card.append(when, body);
    root.append(card);
  }
}

function renderDeals(selector, deals, emphasiseQuiet) {
  const root = document.querySelector(selector);
  root.replaceChildren();
  if (!deals.length) {
    root.append(empty("None."));
    return;
  }
  for (const deal of deals) {
    const card = document.createElement("article");
    card.className = "card deal";
    const when = document.createElement("div");
    when.className = "when";
    when.textContent = emphasiseQuiet ? `Quiet ${deal.quiet_for_days} days` : deal.close_label;
    const body = document.createElement("div");
    body.append(dealBlock(deal, false));
    cite(body, deal.citations);
    card.append(when, body);
    root.append(card);
  }
}

function dealBlock(deal, showQuietBadge) {
  const block = document.createElement("div");
  const title = document.createElement("p");
  title.className = "title";
  title.textContent = `${deal.account_name} — ${deal.name}`;
  block.append(title);
  const line = document.createElement("p");
  line.className = "note";
  const amount = money(deal.amount, deal.currency);
  line.textContent = [deal.stage, amount, `closes ${deal.close_label}`].filter(Boolean).join(" · ");
  block.append(line);
  if (showQuietBadge && deal.quiet) {
    const badges = document.createElement("div");
    badges.className = "badges";
    const badge = document.createElement("span");
    badge.className = "badge quiet";
    badge.textContent = `Quiet ${deal.quiet_for_days} days`;
    badges.append(badge);
    block.append(badges);
  }
  if (deal.next_step) {
    const next = document.createElement("p");
    next.className = "next";
    next.textContent = `Next: ${deal.next_step}`;
    block.append(next);
  }
  return block;
}

function cite(parent, citations) {
  if (!citations || !citations.length) return;
  const line = document.createElement("p");
  line.className = "cite";
  const grouped = {};
  for (const citation of citations) {
    grouped[citation.source] = grouped[citation.source] || [];
    grouped[citation.source].push(citation.id);
  }
  line.textContent = Object.entries(grouped)
    .map(([source, ids]) => `${source} · ${ids.join(", ")}`)
    .join("  ·  ");
  parent.append(line);
}

function meta(parent, value) {
  if (!value) return;
  const line = document.createElement("p");
  line.className = "meta";
  line.textContent = value;
  parent.append(line);
}

function empty(message) {
  const line = document.createElement("p");
  line.className = "quiet";
  line.textContent = message;
  return line;
}

function people(attendees) {
  if (!attendees || !attendees.length) return "";
  return attendees.join(", ");
}

function timeRange(item) {
  if (!item.end_label || item.start_label === "All day") return item.start_label;
  return `${item.start_label}–${item.end_label}`;
}

function money(amount, currency) {
  if (amount == null) return "";
  try {
    return new Intl.NumberFormat("en-GB", {
      style: "currency",
      currency: currency || "GBP",
      maximumFractionDigits: 0,
    }).format(amount);
  } catch (_error) {
    return `${amount} ${currency || ""}`.trim();
  }
}

function text(selector, value) {
  document.querySelector(selector).textContent = value || "";
}
