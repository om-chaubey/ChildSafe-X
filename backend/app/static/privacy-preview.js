(() => {
  const draft = el('message');
  const previewButton = el('preview-privacy');
  const panel = el('preview-result');
  const useButton = el('use-preview');
  let requestNumber = 0;
  let preview = null;

  function clearPreview() {
    requestNumber += 1;
    preview = null;
    panel.hidden = true;
    el('preview-clean').textContent = '';
    el('preview-summary').textContent = '';
    el('preview-warning').textContent = '';
    previewButton.disabled = false;
  }

  function matchesCurrentDraft(saved) {
    return saved && saved.original === draft.value && saved.sessionId === session?.id;
  }

  draft.addEventListener('input', clearPreview);
  document.querySelectorAll('[data-sample]').forEach(button => button.addEventListener('click', clearPreview));
  el('new-session').addEventListener('click', clearPreview);
  el('question-form').addEventListener('submit', clearPreview);

  previewButton.addEventListener('click', async () => {
    clearPreview();
    if (!draft.value.trim() || !session?.id) {
      status('Start a session and enter a question to preview.');
      return;
    }
    const token = requestNumber;
    const saved = {original: draft.value, sessionId: session.id};
    previewButton.disabled = true;
    try {
      const result = await api('/privacy-preview', 'POST', {
        message: saved.original, conversation_id: saved.sessionId
      });
      if (token !== requestNumber || !matchesCurrentDraft(saved)) return;
      preview = {...saved, masked: result.masked_draft};
      el('preview-clean').textContent = result.masked_draft;
      el('preview-summary').textContent = result.redactions
        ? 'Detected ' + result.redactions + ' private value(s): ' + result.categories.join(', ') + '.'
        : 'The current rules found no matching private values.';
      el('preview-warning').textContent = result.prospective_warning
        ? 'Sending the original draft would trigger the session warning. ' + result.prospective_warning
        : '';
      useButton.disabled = !result.redactions;
      panel.hidden = false;
      status('Preview only. No tutor call or conversation turn was recorded.');
    } catch (error) {
      if (token === requestNumber) status(error.message);
    } finally {
      if (token === requestNumber) previewButton.disabled = false;
    }
  });

  useButton.addEventListener('click', () => {
    if (!matchesCurrentDraft(preview)) {
      clearPreview();
      status('Preview the current draft again.');
      return;
    }
    draft.value = preview.masked;
    clearPreview();
    draft.focus();
    status('Masked draft ready. Edit it or choose Check and answer.');
  });
})();
