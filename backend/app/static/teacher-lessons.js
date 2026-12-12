(() => {
  'use strict';
  const teacherRoot = document.getElementById('teacher-lessons');
  const studentRoot = document.getElementById('student-lesson-topics');

  async function request(path, method = 'GET', body) {
    const response = await fetch('/api/v1/school/' + path, {
      method, cache: 'no-store',
      headers: {'Content-Type': 'application/json', 'X-ChildSafe-Action': '1'},
      ...(body ? {body: JSON.stringify(body)} : {})
    });
    if (response.status === 204) return;
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Check the length of each lesson field.');
    return data;
  }

  function loadWhenVisible(root, refresh) {
    const panel = root.closest('#student-panel, #teacher-panel');
    const load = () => { if (!panel.hidden) refresh(); };
    new MutationObserver(load).observe(panel, {attributes: true, attributeFilter: ['hidden']});
    load();
  }

  if (teacherRoot) {
    teacherRoot.innerHTML = `
      <h2>Teacher lessons</h2>
      <p>Publish a lesson for both student profiles. Learn mode shows your explanation and practice mode shows your hint. These notes stay on this laptop.</p>
      <label>Lesson to edit<select data-select aria-label="Lesson to edit"><option value="">New lesson</option></select></label>
      <form>
        <label>Topic<input name="topic" required minlength="2" maxlength="80" placeholder="Eclipses"></label>
        <label>Other names for this topic (optional)<input name="aliases" maxlength="810" placeholder="solar eclipse, lunar eclipse"></label>
        <label>Explanation<textarea name="explanation" required maxlength="2000" rows="3"></textarea></label>
        <label>Practice hint<textarea name="hint" required maxlength="500" rows="2"></textarea></label>
        <button type="submit" data-save>Publish lesson</button>
        <button type="button" class="secondary" data-remove hidden>Remove lesson</button>
      </form>
      <button type="button" class="secondary" data-refresh>Refresh lessons</button>
      <p class="small" data-status role="status"></p>`;
    const form = teacherRoot.querySelector('form');
    const select = teacherRoot.querySelector('[data-select]');
    const save = teacherRoot.querySelector('[data-save]');
    const remove = teacherRoot.querySelector('[data-remove]');
    const refresh = teacherRoot.querySelector('[data-refresh]');
    const status = teacherRoot.querySelector('[data-status]');
    let catalogue = [], editing = null;

    function edit(id) {
      editing = catalogue.find(note => note.id === id) || null;
      select.value = editing ? editing.id : '';
      form.elements.topic.value = editing?.topic || '';
      form.elements.aliases.value = (editing?.aliases || []).join(', ');
      form.elements.explanation.value = editing?.explanation || '';
      form.elements.hint.value = editing?.hint || '';
      save.textContent = editing ? 'Save changes' : 'Publish lesson';
      remove.hidden = !editing;
    }

    async function reload(id) {
      const data = await request('teacher-lessons');
      catalogue = data.lessons;
      select.replaceChildren(new Option('New lesson', ''));
      for (const note of catalogue) select.add(new Option(note.topic, note.id));
      edit(id);
    }

    function busy(value) {
      for (const field of [select, refresh, ...form.elements]) field.disabled = value;
    }
    async function refreshList() {
      busy(true);
      try { await reload(editing?.id); }
      catch (error) { status.textContent = error.message; }
      finally { busy(false); }
    }
    select.addEventListener('change', () => { edit(select.value); status.textContent = ''; });
    refresh.addEventListener('click', refreshList);
    form.addEventListener('submit', async event => {
      event.preventDefault();
      const note = {
        topic: form.elements.topic.value.trim(),
        aliases: form.elements.aliases.value.split(',').map(value => value.trim()).filter(Boolean),
        explanation: form.elements.explanation.value.trim(),
        hint: form.elements.hint.value.trim()
      };
      if (note.aliases.length > 10 || note.aliases.some(value => value.length < 2 || value.length > 80)) {
        status.textContent = 'Use up to ten keywords, each between 2 and 80 characters.';
        return;
      }
      busy(true);
      try {
        const published = editing
          ? await request('teacher-lessons/' + editing.id, 'PUT', {...note, expected_revision: editing.revision})
          : await request('teacher-lessons', 'POST', note);
        status.textContent = published.topic + ' is available in the student lesson library.';
        await reload(published.id);
      } catch (error) { status.textContent = error.message; }
      finally { busy(false); }
    });
    remove.addEventListener('click', async () => {
      if (!editing || !window.confirm('Remove this lesson from the student library?')) return;
      busy(true);
      try {
        await request('teacher-lessons/' + editing.id + '?expected_revision=' + editing.revision, 'DELETE');
        status.textContent = 'Lesson removed.';
        await reload();
      } catch (error) { status.textContent = error.message; }
      finally { busy(false); }
    });
    loadWhenVisible(teacherRoot, refreshList);
  }

  if (studentRoot) {
    studentRoot.innerHTML = `
      <h2>Lesson library</h2>
      <p>Choose a topic to fill in your question.</p>
      <div class="samples" data-topics></div>
      <button type="button" class="secondary" data-refresh>Refresh topics</button>
      <p class="small" role="status" data-status></p>`;
    const topics = studentRoot.querySelector('[data-topics]');
    const status = studentRoot.querySelector('[data-status]');
    const refresh = studentRoot.querySelector('[data-refresh]');
    async function reload() {
      refresh.disabled = true;
      try {
        const data = await request('lesson-topics');
        topics.replaceChildren();
        for (const lesson of data.topics) {
          const button = document.createElement('button');
          button.type = 'button';
          button.textContent = lesson.source === 'Teacher' ? lesson.title + ' · Teacher lesson' : lesson.title;
          button.addEventListener('click', () => {
            const message = document.getElementById('message');
            message.value = 'Explain ' + lesson.title + '.';
            message.focus();
          });
          topics.append(button);
        }
        status.textContent = '';
      } catch (error) { status.textContent = error.message; }
      finally { refresh.disabled = false; }
    }
    refresh.addEventListener('click', reload);
    loadWhenVisible(studentRoot, reload);
  }
})();
