(() => {
  'use strict';
  const base = '/api/v1/school/textbook';

  async function request(url, options = {}) {
    const response = await fetch(url, { cache: 'no-store', ...options });
    const data = await response.json();
    if (!response.ok) {
      const error = new Error(typeof data.detail === 'string' ? data.detail : 'The textbook request could not be completed.');
      error.status = response.status;
      throw error;
    }
    return data;
  }

  function pageLink(chapter, page) {
    const link = document.createElement('a');
    link.href = base + '/' + encodeURIComponent(chapter.revision) + '/pdf#page=' + page;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.textContent = 'Open PDF · page ' + page;
    link.setAttribute('aria-label', 'Open ' + chapter.title + ', PDF page ' + page + ', in a new tab');
    return link;
  }

  // Only the currently available role's disclosure can trigger an authenticated read.
  function connectChapter(root, onChapter) {
    const details = root.querySelector('details');
    const current = root.querySelector('[data-current]');
    const refreshButton = root.querySelector('[data-refresh]');
    let load = 0;
    async function refresh() {
      const ticket = ++load;
      onChapter(null);
      if (!details.open || root.closest('[hidden]')) return;
      refreshButton.disabled = true;
      current.textContent = 'Loading chapter…';
      try {
        const {active} = await request(base);
        if (ticket !== load || !details.open) return;
        current.replaceChildren();
        if (active) {
          const title = document.createElement('strong');
          title.textContent = active.title;
          current.append(title, ' · ' + active.page_count + (active.page_count === 1 ? ' PDF page · ' : ' PDF pages · '), pageLink(active, 1));
        } else {
          current.textContent = 'No chapter available yet.';
        }
        onChapter(active);
      } catch (error) {
        if (ticket === load) current.textContent = error.message;
      } finally {
        if (ticket === load) refreshButton.disabled = false;
      }
    }
    details.addEventListener('toggle', refresh);
    refreshButton.addEventListener('click', refresh);
    return refresh;
  }

  const teacher = document.getElementById('textbook-teacher');
  if (teacher) {
    teacher.innerHTML = `
      <h2>Textbook Mode</h2>
      <details><summary>Manage textbook</summary>
        <p data-current role="status"></p>
        <button type="button" class="secondary" data-refresh>Refresh chapter</button>
        <form>
          <label>Choose PDF<input name="pdf" type="file" accept="application/pdf,.pdf" required></label>
          <label>Chapter title<input name="title" type="text" maxlength="100" required></label>
          <p class="small">Choose a PDF with selectable text, up to 5 MiB and 80 pages. All signed-in students can open the original PDF. Upload classroom-shareable material. A new upload replaces the current chapter.</p>
          <p><a href="/api/v1/school/textbook/example" target="_blank" rel="noopener noreferrer">Open a sample chapter for the demo</a></p>
          <button type="submit">Upload chapter</button>
        </form>
        <p data-upload-status role="status"></p>
      </details>`;
    const form = teacher.querySelector('form');
    const file = form.elements.namedItem('pdf');
    const title = form.elements.namedItem('title');
    const submit = form.querySelector('button');
    const status = teacher.querySelector('[data-upload-status]');
    const refresh = connectChapter(teacher, () => {});
    let defaultTitle = '';
    file.addEventListener('change', () => {
      const next = (file.files[0]?.name || '').replace(/\.pdf$/i, '').slice(0, 100);
      if (!title.value.trim() || title.value === defaultTitle) title.value = next;
      defaultTitle = next;
      status.textContent = '';
    });
    form.addEventListener('submit', async event => {
      event.preventDefault();
      if (submit.disabled || !file.files[0]) return;
      if (!title.value.trim()) {
        status.textContent = 'Enter a chapter title.';
        title.focus();
        return;
      }
      const chapterTitle = title.value.trim();
      const pdf = file.files[0];
      if (pdf.size > 5 * 1024 * 1024) {
        status.textContent = 'Choose a PDF that is 5 MiB or smaller.';
        return;
      }
      submit.disabled = file.disabled = title.disabled = true;
      status.textContent = 'Reading chapter pages…';
      try {
        await request(base + '?' + new URLSearchParams({title: chapterTitle}), {
          method: 'PUT',
          headers: {'Content-Type': 'application/pdf', 'X-ChildSafe-Action': '1'},
          body: pdf
        });
        form.reset();
        defaultTitle = '';
        status.textContent = 'Chapter uploaded.';
        await refresh();
      } catch (error) {
        status.textContent = error.message;
      } finally {
        submit.disabled = file.disabled = title.disabled = false;
      }
    });
  }

  const student = document.getElementById('textbook-student');
  if (!student) return;
  student.innerHTML = `
    <h2>Textbook Mode</h2>
    <details><summary>Ask the textbook</summary>
      <p data-current role="status"></p>
      <button type="button" class="secondary" data-refresh>Refresh chapter</button>
      <form>
        <label>Question about the chapter<textarea name="question" rows="3" maxlength="8000" required></textarea></label>
        <p class="small">This question counts as a turn in your learning session and uses your teacher’s answer mode.</p>
        <button type="submit" disabled>Ask chapter</button>
      </form>
      <p data-answer-status role="status"></p>
      <section data-answer hidden>
        <h3>Chapter answer</h3><p data-response></p>
        <p data-warning class="notice" hidden></p>
        <p class="small" data-source></p>
        <div data-references></div>
        <details><summary>Question after privacy checks</summary><pre data-masked></pre><p class="small" data-count></p></details>
      </section>
    </details>`;
  const form = student.querySelector('form');
  const question = form.elements.namedItem('question');
  const submit = form.querySelector('button');
  const answer = student.querySelector('[data-answer]');
  const status = student.querySelector('[data-answer-status]');
  const references = student.querySelector('[data-references]');
  let chapter = null;
  let ticket = 0;
  let inFlight = false;

  function clearAnswer() {
    ticket++;
    answer.hidden = true;
    student.querySelector('[data-response]').textContent = '';
    student.querySelector('[data-masked]').textContent = '';
    student.querySelector('[data-warning]').hidden = true;
    references.replaceChildren();
    status.textContent = '';
    submit.disabled = inFlight || !chapter || !question.value.trim();
  }
  connectChapter(student, active => {
    chapter = active;
    clearAnswer();
  });
  question.addEventListener('input', clearAnswer);
  document.getElementById('new-session')?.addEventListener('click', clearAnswer);

  const generationLabels = {
    'offline': 'Offline passage',
    'live-completed': 'Online model answer',
    'provider-refusal': 'Provider declined; local response shown',
    'provider-fallback': 'Provider unavailable; local response shown',
    'output-rejected': 'Model answer failed a check; local response shown',
    'insufficient-evidence': 'Insufficient supporting text',
    'no-match': 'No matching chapter passage',
    'policy-response': 'Classroom policy response'
  };

  function showAnswer(result) {
    student.querySelector('[data-response]').textContent = result.response;
    student.querySelector('[data-source]').textContent =
      result.source + ' · ' + (generationLabels[result.generation_status] || result.generation_status);
    const warning = student.querySelector('[data-warning]');
    warning.textContent = result.privacy_warning || '';
    warning.hidden = !result.privacy_warning;
    student.querySelector('[data-masked]').textContent = result.sanitized_message;
    const categories = (result.session_categories || []).join(', ') || 'none';
    student.querySelector('[data-count]').textContent = 'Values masked: ' + result.privacy_redactions +
      ' · ' + result.decision + ' · Turn ' + result.turn + ' · Session categories: ' +
      categories;
    references.replaceChildren();
    for (const reference of result.references || []) {
      if (!Number.isInteger(reference.page) || reference.page < 1 || reference.page > chapter.page_count) continue;
      const section = document.createElement('section');
      section.className = 'textbook-passage';
      const heading = document.createElement('h4');
      heading.textContent = 'Passage from ' + result.title;
      const passage = document.createElement('blockquote');
      passage.textContent = reference.passage;
      section.append(heading, passage, pageLink(result, reference.page));
      references.append(section);
    }
    answer.hidden = false;
  }

  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (submit.disabled || !chapter || !question.value.trim()) return;
    clearAnswer();
    if (!session?.id) {
      status.textContent = 'Start a new learning session, then ask your chapter question.';
      return;
    }
    const requestId = ticket;
    const revision = chapter.revision;
    const conversationId = session.id;
    inFlight = true;
    submit.disabled = true;
    status.textContent = 'Checking the question against the chapter…';
    try {
      const result = await request(base + '/ask', {
        method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-ChildSafe-Action': '1'},
        body: JSON.stringify({message: question.value.trim(), revision, conversation_id: conversationId})
      });
      if (requestId !== ticket || session?.id !== conversationId) return;
      if (result.revision !== revision) throw new Error('The chapter changed. Refresh the chapter and ask again.');
      showAnswer(result);
      status.textContent = result.found ? 'Chapter answer ready.' : 'Question checked.';
    } catch (error) {
      if (requestId !== ticket) return;
      status.textContent = error.message;
      if (error.status === 409 || error.status === 404) chapter = null;
    } finally {
      inFlight = false;
      submit.disabled = !chapter || !question.value.trim();
    }
  });
})();
