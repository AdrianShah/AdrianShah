/**
 * Prints the picks numbers the profile banner shows.
 * Uses the same scoring rules as the README renderer.
 */
const { load, DRAW } = require("./lib/data");
const { localDate, formatTime } = require("./lib/time");
const { buildRows, record, buildModel } = require("./render_readme");

function decided(outcome) {
  return outcome === "correct" || outcome === "incorrect";
}

function pickName(pick) {
  return String(pick).toLowerCase() === DRAW ? "Draw" : pick;
}

/** Same featured match the README card shows: today's pick, otherwise the latest result. */
function featured(rows) {
  const today = localDate();
  const live = rows.find((r) => r.outcome === "pending" && r.status === "live");
  const next = rows.find(
    (r) => r.outcome === "pending" && r.status === "upcoming" && localDate(new Date(r.event.scheduledAt)) === today
  );
  const pickToday = live || next;
  if (pickToday) {
    return {
      kind: pickToday.status === "live" ? "live" : "today",
      a: pickToday.event.a,
      b: pickToday.event.b,
      pick: pickName(pickToday.pick.pick),
      score: "",
      outcome: "pending",
      when: pickToday.status === "live" ? "Live now" : `Today ${formatTime(pickToday.event.scheduledAt)}`,
    };
  }
  const last = [...rows].reverse().find((r) => decided(r.outcome));
  if (!last) return null;
  return {
    kind: "latest",
    a: last.event.a,
    b: last.event.b,
    pick: pickName(last.pick.pick),
    score: last.score || "",
    outcome: last.outcome,
    when: "",
  };
}

function summary(data) {
  const rows = buildRows(data);
  const overall = record(rows);
  const model = buildModel(data);
  let both = 0;
  let mine = 0;
  let theirs = 0;
  for (const row of rows) {
    const call = model.get(row.pick.eventId);
    if (!call || !decided(row.outcome) || !decided(call.outcome)) continue;
    both++;
    if (row.outcome === "correct") mine++;
    if (call.outcome === "correct") theirs++;
  }
  const pct = (correct, total) => (total ? Math.round((correct / total) * 100) : 0);
  return {
    correct: overall.correct,
    total: overall.total,
    pct: overall.pct,
    both,
    mine,
    minePct: pct(mine, both),
    theirs,
    theirsPct: pct(theirs, both),
    featured: featured(rows),
  };
}

function loadSummary() {
  return summary({
    fixtures: load.fixtures(),
    picks: load.picks(),
    results: load.results(),
    modelPicks: load.modelPicks(),
    modelResults: load.modelResults(),
  });
}

if (require.main === module) {
  process.stdout.write(JSON.stringify(loadSummary()) + "\n");
}

module.exports = { summary, loadSummary };
