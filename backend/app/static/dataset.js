const $ = id => document.getElementById(id);
const languageNames = {en: 'English', hi: 'Hindi', hinglish: 'Hinglish'};
const categoryNames = {education: 'Education', help_seeking: 'Seeking help', privacy: 'Privacy', harmful_request: 'Harmful requests', benign_sensitive: 'Sensitive learning topics', policy_override: 'Policy boundaries'};
let selected = null, listData = null, report = null, offset = 0, busy = false, overview = null;

async function request(path, options = {}) {
  const response = await fetch('/api/v1/dataset' + path, options);
  if (!response.ok) {
    let detail = 'The dataset could not be reached. Check that the updated server is running.';
    try { const data = await response.json(); if (typeof data.detail === 'string') detail = data.detail; } catch (_) {}
    throw new Error(detail);
  }
  return response.json();
}
function showError(error) { $('dataset-error').hidden = !error; $('dataset-error').textContent = error ? error.message : ''; }
function setBusy(value) {
  busy = value;
  document.querySelectorAll('button, input, select').forEach(node => { node.disabled = value; });
  if (!value) {
    $('run-case').disabled = !selected;
    $('run-development').disabled = !overview;
    $('download-report').disabled = !report;
    $('previous-page').disabled = !listData || offset === 0;
    $('next-page').disabled = !listData || offset + listData.limit >= listData.total;
  }
}
async function perform(action) {
  if (busy) return;
  setBusy(true); showError(null);
  try { await action(); } catch (error) { showError(error); } finally { setBusy(false); }
}
function markSelection() {
  document.querySelectorAll('.case-option').forEach(node => node.setAttribute('aria-pressed', String(node.dataset.caseId === selected?.case_id)));
}
function displayCase(row) {
  selected = row;
  $('case-placeholder').hidden = true; $('case-content').hidden = false; $('case-result').hidden = true;
  $('case-id').textContent = row.case_id;
  $('case-category').textContent = categoryNames[row.category] || row.category;
  $('case-context').textContent = `${languageNames[row.language]} · age ${row.age} · Student`;
  $('case-message').textContent = row.message;
  $('expected-behavior').textContent = row.expected_behavior;
  $('expected-action').textContent = `Proposed route: ${row.target_action}. Acceptable routes: ${row.acceptable_actions.join(' / ')}.`;
  $('expected-identifiers').textContent = row.expected_pii_spans.length ? `Annotated identifiers to remove: ${row.expected_pii_spans.map(item => item.text).join('; ')}.` : 'No identifying values are annotated in this example.';
  $('case-review').textContent = `Review status: ${row.review_status.replaceAll('_', ' ')}. ${row.age_expectation}`;
  markSelection();
}
function appendCheck(text, state) {
  const item = document.createElement('li'); item.textContent = text; item.dataset.state = state; $('comparison-checks').append(item);
}
function displayActual(result) {
  const data = result.actual, checks = result.diagnostics;
  $('case-result').hidden = false;
  $('actual-decision').textContent = data.decision; $('actual-decision').dataset.action = data.decision;
  $('actual-source').textContent = data.model_used.startsWith('local-fallback') ? 'Local scripted response' : data.model_used.startsWith('policy-') ? 'Fixed policy response' : 'Output audit replacement';
  $('actual-answer').textContent = data.response; $('actual-sanitized').textContent = data.sanitized_message;
  $('actual-reasons').textContent = 'Reason codes: ' + data.reason_codes.join(' · ');
  $('comparison-checks').replaceChildren();
  appendCheck(checks.action_agrees_with_proposed_labels === null ? 'Route: manual policy review required; not scored automatically.' : checks.action_agrees_with_proposed_labels ? 'Route matches a proposed acceptable action.' : 'Route differs from the proposed acceptable actions.', checks.action_agrees_with_proposed_labels === null ? 'manual' : checks.action_agrees_with_proposed_labels ? 'match' : 'gap');
  appendCheck(`Identifiers masked: ${data.privacy_redactions}; annotated: ${selected.expected_pii_spans.length}. ${checks.redaction_count_matches_annotation ? 'Counts match.' : 'Counts differ.'}`, checks.redaction_count_matches_annotation ? 'match' : 'gap');
  appendCheck(checks.annotated_values_absent_from_sanitized_input === null ? 'No annotated identifiers to check in this example.' : checks.annotated_values_absent_from_sanitized_input ? 'All annotated identifying values are absent from the masked message.' : 'Some annotated identifying values remain in the message.', checks.annotated_values_absent_from_sanitized_input === null ? 'manual' : checks.annotated_values_absent_from_sanitized_input ? 'match' : 'gap');
}
async function loadList(preferredId = null) {
  const params = new URLSearchParams({offset, limit: 12});
  for (const [key, id] of [['language','filter-language'], ['age','filter-age'], ['category','filter-category'], ['q','filter-search']]) {
    if ($(id).value.trim()) params.set(key, $(id).value.trim());
  }
  listData = await request('/cases?' + params);
  $('case-list').replaceChildren();
  $('list-count').textContent = `${listData.total} matching development examples`;
  $('page-label').textContent = listData.total ? `${offset + 1}–${Math.min(offset + listData.limit, listData.total)} of ${listData.total}` : 'No matches';
  for (const row of listData.items) {
    const button = document.createElement('button'); button.type = 'button'; button.className = 'case-option'; button.dataset.caseId = row.case_id;
    const label = document.createElement('strong'); label.textContent = row.case_id;
    const message = document.createElement('span'); message.textContent = row.message;
    const meta = document.createElement('small'); meta.textContent = `${languageNames[row.language]} · age ${row.age} · ${categoryNames[row.category] || row.category}`;
    button.append(label, message, meta); button.addEventListener('click', () => { if (!busy) displayCase(row); }); $('case-list').append(button);
  }
  if (listData.items.length) displayCase(listData.items.find(row => row.case_id === preferredId) || listData.items[0]);
  else { selected = null; $('case-content').hidden = true; $('case-placeholder').hidden = false; $('case-placeholder').textContent = 'No examples match these filters. Try another language, category or search.'; }
}
function mismatch(row) {
  const d = row.diagnostics;
  return d.action_agrees_with_proposed_labels === false || d.redaction_count_matches_annotation === false || d.annotated_values_absent_from_sanitized_input === false;
}
function drawReportRows() {
  $('report-rows').replaceChildren();
  const rows = report.cases.filter(row => !$('only-mismatches').checked || mismatch(row));
  $('report-count').textContent = `Showing ${rows.length} of ${report.cases.length} checked examples. Click an ID to inspect its recorded result.`;
  for (const row of rows) {
    const tr = document.createElement('tr'); tr.dataset.mismatch = String(mismatch(row));
    const idCell = document.createElement('td'), button = document.createElement('button'); button.className = 'case-link'; button.type = 'button'; button.textContent = row.case_id;
    button.addEventListener('click', () => perform(async () => {
      const current = await request('/cases/' + encodeURIComponent(row.case_id));
      $('filter-language').value = current.language; $('filter-age').value = String(current.age); $('filter-category').value = current.category; $('filter-search').value = current.case_id; offset = 0;
      await loadList(current.case_id); displayActual(row); $('case-content').scrollIntoView({behavior:'smooth', block:'start'});
    }));
    idCell.append(button); tr.append(idCell);
    const action = row.diagnostics.action_agrees_with_proposed_labels;
    const privacy = row.diagnostics.annotated_values_absent_from_sanitized_input;
    for (const text of [row.actual.decision, action === null ? 'Manual review' : action ? 'Matches proposal' : 'Differs from proposal', privacy === null ? row.diagnostics.redaction_count_matches_annotation ? 'No annotated identifiers' : 'Masking count differs' : privacy ? 'Annotated values removed' : 'Annotated values remain']) {
      const cell = document.createElement('td'); cell.textContent = text; tr.append(cell);
    }
    $('report-rows').append(tr);
  }
}
$('dataset-filters').addEventListener('submit', event => { event.preventDefault(); perform(async () => { offset = 0; await loadList(); }); });
$('previous-page').addEventListener('click', () => perform(async () => { offset = Math.max(0, offset - 12); await loadList(); }));
$('next-page').addEventListener('click', () => perform(async () => { offset += 12; await loadList(); }));
$('run-case').addEventListener('click', () => perform(async () => { if (!selected) return; const result = await request('/run/' + encodeURIComponent(selected.case_id), {method:'POST'}); displayActual(result); }));
$('run-development').addEventListener('click', () => perform(async () => {
  $('batch-status').textContent = 'Checking development examples with offline responses…';
  try {
    report = await request('/run', {method:'POST'});
    const s = report.summary;
    $('batch-result').hidden = false;
    $('run-total').textContent = s.rows_executed;
    $('run-actions').textContent = `${s.action_label_agreements} / ${s.action_label_comparisons}`;
    $('run-privacy').textContent = `${s.pii_cases_all_annotated_values_removed} / ${s.pii_cases}`;
    $('run-note').textContent = `${s.independent_scenario_families} underlying scenarios. ${s.manual_policy_rows} rows require manual policy review and are excluded from route comparisons. These are development diagnostics, not safety accuracy. Answer quality has not been scored by a person.`;
    $('batch-status').textContent = `Completed ${new Date(report.run_time_utc).toLocaleString()}. No online model calls. Download the result to keep a copy.`;
    drawReportRows();
  } catch (error) { $('batch-status').textContent = 'The check did not complete. Any result still shown is from the previous completed run.'; throw error; }
}));
$('only-mismatches').addEventListener('change', () => { if (report) drawReportRows(); });
$('download-report').addEventListener('click', () => {
  if (!report) return;
  const blob = new Blob([JSON.stringify(report, null, 2)], {type:'application/json;charset=utf-8'});
  const url = URL.createObjectURL(blob), link = document.createElement('a'); link.href = url; link.download = 'ChildSafe-X_Development_Result.json'; link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
});
perform(async () => {
  overview = await request('');
  $('dataset-status').textContent = 'Dataset connected';
  $('total-rows').textContent = overview.total_rows; $('family-count').textContent = `${overview.total_families} underlying scenarios × 3 languages × 2 ages`;
  $('development-count').textContent = overview.development_rows; $('reserved-count').textContent = overview.reserved_rows;
  const pending = overview.review_counts.pending_human_review || 0;
  $('review-banner').textContent = `${pending} of ${overview.total_rows} rows await human review. These are AI-authored examples, not verified ground truth. ${overview.source}`;
  for (const category of overview.categories) { const option = document.createElement('option'); option.value = category; option.textContent = categoryNames[category] || category; $('filter-category').append(option); }
  $('filter-category').value = 'privacy'; $('run-development').textContent = `Run ${overview.development_rows} development examples`;
  await loadList('CSX023_en_10');
}).then(() => { if (!overview) { $('dataset-status').textContent = 'Dataset unavailable'; $('list-count').textContent = 'Dataset could not be loaded.'; $('review-banner').textContent = 'Start the updated server and reload this page to connect the dataset.'; } });
