/**
 * Prints the picks numbers the profile banner shows.
 * Uses the same scoring rules as the README renderer.
 */
const { load } = require("./lib/data");
const { buildRows, record, buildModel } = require("./render_readme");

function decided(outcome) {
  return outcome === "correct" || outcome === "incorrect";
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
