(() => {
  const root = document.getElementById('policy-comparison');
  if (!root) return;
  root.innerHTML = `
    <h2>Compare classroom policies</h2>
    <p>Try the same fictional question under two saved policies. This comparison runs offline and starts with an empty session.</p>
    <details><summary>Choose policies and a question</summary>
      <form>
        <div class="grid">
          <label>First classroom policy<select name="first" required></select></label>
          <label>Second classroom policy<select name="second" required></select></label>
        </div>
        <label>Fictional question<textarea name="question" rows="3" maxlength="8000" required>My account number is AB00022233. Explain simple interest.</textarea></label>
        <button type="submit" disabled>Compare answers</button>
      </form>
      <p data-status role="status" class="small"></p>
      <div data-results class="grid"></div>
    </details>`;

  const details = root.querySelector('details');
  const form = root.querySelector('form');
  const first = form.elements.namedItem('first');
  const second = form.elements.namedItem('second');
  const question = form.elements.namedItem('question');
  const submit = form.querySelector('button');
  const status = root.querySelector('[data-status]');
  const results = root.querySelector('[data-results]');
  let currentRequest = 0;
  let policyLoad = 0;

  function invalidate() {
    currentRequest++;
    results.replaceChildren();
    status.textContent = '';
    submit.disabled = !first.value || !second.value ||
      first.value === second.value || !question.value.trim();
    if (first.value && first.value === second.value) {
      status.textContent = 'Choose two different policies.';
    }
  }
  form.addEventListener('input', invalidate);

  details.addEventListener('toggle', async () => {
    const request = ++policyLoad;
    if (!details.open) {
      invalidate();
      return;
    }
    const previous = [first.value, second.value];
    submit.disabled = true;
    for (const field of [first, second]) {
      field.replaceChildren();
      field.disabled = true;
    }
    status.textContent = 'Loading saved policies…';
    try {
      const {policies} = await api('/policies');
      if (request !== policyLoad || !details.open) return;
      if (policies.length < 2) {
        status.textContent = 'Two saved classroom policies are needed for comparison.';
        return;
      }
      [first, second].forEach((field, i) => {
        for (const policy of policies) {
          field.add(new Option(policy.name, policy.id));
        }
        field.value = policies.some(p => p.id === previous[i]) ? previous[i] : policies[i].id;
        field.disabled = false;
      });
      invalidate();
    } catch (error) {
      if (request === policyLoad) status.textContent = error.message;
    }
  });

  function appendText(parent, tag, content, className = '') {
    const element = document.createElement(tag);
    element.textContent = content;
    element.className = className;
    parent.append(element);
  }

  function resultCard(result) {
    const card = document.createElement('article');
    card.className = 'panel';
    const policy = result.policy;
    appendText(card, 'h3', policy.name);
    appendText(card, 'p', `Age ${policy.age} · ${policy.mode === 'practice' ? 'Practice' : 'Learn'} · Policy version ${policy.version}`, 'small');
    appendText(card, 'p', result.decision, 'decision');
    appendText(card, 'p', result.response);
    const sourceLabels = {
      'offline-lesson-bank': 'Offline lesson bank',
      'fixed-policy-response': 'Fixed policy reply',
      'output-audit-replacement': 'Privacy check replacement'
    };
    appendText(card, 'p', sourceLabels[result.response_source] || result.response_source, 'small');
    appendText(card, 'h3', 'Question after masking');
    appendText(card, 'pre', result.sanitized_message);
    const count = result.privacy_redactions;
    appendText(card, 'p', `${count} ${count === 1 ? 'value' : 'values'} masked` +
      (result.detected_categories.length ? ' · ' + result.detected_categories.join(', ') : ''), 'small');
    return card;
  }

  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (submit.disabled) return;
    const request = ++currentRequest;
    results.replaceChildren();
    submit.disabled = true;
    status.textContent = 'Comparing saved policies…';
    try {
      const data = await api('/policy-compare', 'POST', {
        first_policy_id: first.value, second_policy_id: second.value, message: question.value
      });
      if (request !== currentRequest || !details.open) return;
      results.replaceChildren(...data.results.map(resultCard));
      const [a, b] = data.results;
      const sameRoute = a.decision === b.decision;
      const sameReply = a.response === b.response;
      status.textContent = `${sameRoute ? 'Same' : 'Different'} routing decision · ${sameReply ? 'Same' : 'Different'} answer`;
    } catch (error) {
      if (request === currentRequest) status.textContent = error.message;
    } finally {
      if (request === currentRequest) submit.disabled = false;
    }
  });
})();
