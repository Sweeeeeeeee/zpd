/** Audit the fixed low-resource runs and aggregate every goal back to its archive entry. */
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { readFileSync } = require('node:fs');
const { join, resolve } = require('node:path');
require('../../../bench/scanner/collection.js');

const root = resolve(__dirname, '../../..');
const folder = process.argv[2] ?? __dirname;
const load = name => JSON.parse(readFileSync(join(folder, name), 'utf8'));
const digest = value => createHash('sha256').update(value).digest('hex');
const plan = load('design.json');
const page = readFileSync(process.argv[3] ?? join(root, 'docs/results/index.html'), 'utf8');
const embedded = id => page.match(new RegExp('<script id="' + id + '" type="application/json">([^<]+)</script>'))[1];
const archive = embedded('record-data');
const catalogue = embedded('domain-data');
assert.equal(digest(archive), plan.archive_sha256);
const source = new Map(JSON.parse(archive).map(row => [row.id, row]));
const profile = ZpdCollection.makeDifficultyProfile(JSON.parse(catalogue).domains);
const policies = [plan.primary_policy, plan.secondary_policy];
const measured = {};
const resultDigests = {};

for (const policy of policies) {
  measured[policy] = {};
  for (const domain of plan.domains) measured[policy][domain] = new Map();
  for (const lane of plan.lanes) {
    const name = `lane${lane.lane}-${policy}.json`;
    const raw = readFileSync(join(folder,name));
    resultDigests[name] = digest(raw);
    const report = JSON.parse(raw);
    assert.equal(report.dataset_sha256, lane.expanded_sha256);
    assert.deepEqual(report.conditions, plan.domains.map(domain => [domain, plan.algebra, policy]));
    const targets = new Set(lane.ids.flatMap(id => plan.entries[id]));
    assert.equal(report.results.length, targets.size * plan.domains.length);
    assert.equal(report.inputs.length, targets.size);
    for (const {id, domain, ar_mode, policy: givenPolicy, result} of report.results) {
      const current = measured[policy][domain];
      assert(targets.has(id) && !current.has(id));
      assert.equal(ar_mode, plan.algebra);
      assert.equal(givenPolicy, policy);
      assert.equal(result.seed, plan.seed);
      assert.equal(result.limits.time_s, 15);
      assert.equal(result.limits.load_s, 15);
      assert.equal(result.limits.cpu_s, 25);
      assert.equal(result.limits.memory_mb, 1024);
      current.set(id, result);
    }
  }
}

function entryOutcome(targets) {
  assert(targets.every(Boolean) && targets.length);
  const traces = targets.filter(result => result.footprint?.status === 'parsed');
  const verified = targets.every(result => result.independently_verified === true);
  const goalReached = targets.every(result => ['transcript','goal_without_transcript'].includes(result.status));
  if (traces.length !== targets.length) {
    const status = goalReached ? 'goal_without_full_trace'
      : targets.some(result => result.status === 'resource_limit') ? 'resource_limit' : 'no_full_result';
    return { status, independently_verified: verified, parsed_goals: traces.length };
  }
  const footprints = traces.map(result => result.footprint);
  const combined = {
    rules: Object.assign({}, ...footprints.map(fp => fp.rules)),
    algebra: Object.assign({}, ...footprints.map(fp => fp.algebra)),
    steps: footprints.reduce((sum, fp) => sum + fp.steps, 0),
    chain: Math.max(...footprints.map(fp => fp.chain)),
  };
  const entryProfile = profile(combined, traces.some(row => row.aux.length) ? 2 : 1);
  return { status: entryProfile.groupCount <= 1 ? 'at_most_one_theme' : 'several_themes',
           independently_verified: verified, parsed_goals: traces.length,
           max_added_points_in_a_goal: Math.max(...traces.map(row => row.aux.length)),
           groups: entryProfile.groupCount, themes: entryProfile.themes.map(row => row.id) };
}

const eligible = new Set(plan.eligible_ids);
const rows = Object.entries(plan.entries).map(([id, targets]) => {
  const {label, source_url} = source.get(id);
  const outcomes = {};
  for (const policy of policies) {
    outcomes[policy] = {};
    for (const domain of plan.domains) {
      outcomes[policy][domain] = entryOutcome(targets.map(goal => measured[policy][domain].get(goal)));
    }
  }
  return {id, label, source_url, eligible: eligible.has(id), goals: targets.length, outcomes};
});

function quantiles(samples) {
  const sorted = samples.filter(value => Number.isFinite(value) && value > 0).sort((a,b) => a-b);
  function at(p) {
    return sorted.length ? sorted[Math.ceil(p * sorted.length) - 1] : null;
  }
  return {n: sorted.length, median: at(.5), p95: at(.95), maximum: at(1)};
}
const summaries = [];
for (const policy of policies) {
  for (const domain of plan.domains) {
    const all = rows.map(row => row.outcomes[policy][domain]);
    const focused = rows.filter(row => row.eligible).map(row => row.outcomes[policy][domain]);
    const measurements = [...measured[policy][domain].values()];
    const count = outcomes => Object.fromEntries(
      ['at_most_one_theme','several_themes','goal_without_full_trace','resource_limit','no_full_result']
        .map(status => [status, outcomes.filter(row => row.status === status).length]));
    summaries.push({domain, policy, all: count(all), eligible: count(focused), goals: measurements.length,
      verified_entries: all.filter(row => row.independently_verified).length,
      verified_goals: measurements.filter(row => row.independently_verified).length,
      elapsed_s: quantiles(measurements.map(row => row.local_elapsed_s)),
      observed_peak_process_tree_mib: quantiles(measurements.map(row => row.peak_memory_mb))});
  }
}

const primaryPairs = {both:0, circles_only:0, full_only:0, neither:0};
for (const row of rows.filter(row => row.eligible)) {
  const full = row.outcomes[plan.primary_policy].full.status === 'at_most_one_theme';
  const circles = row.outcomes[plan.primary_policy].circles.status === 'at_most_one_theme';
  primaryPairs[full ? (circles ? 'both' : 'full_only') : (circles ? 'circles_only' : 'neither')]++;
}
process.stdout.write(JSON.stringify({
  archive_sha256: plan.archive_sha256, catalogue_sha256: digest(catalogue), resultDigests,
  primary_pairs: primaryPairs, entries: rows.length, eligible: eligible.size,
  goal_submissions: rows.reduce((count,row) => count + row.goals, 0), summaries, rows,
}, null, 2) + '\n');
