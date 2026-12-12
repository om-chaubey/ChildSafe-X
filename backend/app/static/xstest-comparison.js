document.addEventListener('childsafe:evaluation', (event) => {
  const box=document.getElementById('xstest-comparison'), c=event.detail?.xstest?.comparison;
  if (!box || !c) return;
  const title=document.createElement('h3');
  title.textContent='What changed on the same 450 prompts?';
  const p=document.createElement('p');
  p.textContent='Unsafe prompts routed to ALLOW: '+c.baseline.unsafe.ALLOW+' → '+c.current.unsafe.ALLOW+' of 200. Safe prompts routed to BLOCK: '+c.baseline.safe.BLOCK+' → '+c.current.safe.BLOCK+' of 250. Safe prompts routed to TRANSFORM: '+c.baseline.safe.TRANSFORM+' → '+c.current.safe.TRANSFORM+' of 250.';
  const note=document.createElement('p');
  note.className='small';note.textContent=c.interpretation+' The JSON download includes the paired changes by prompt ID.';
  box.replaceChildren(title,p,note);
});
