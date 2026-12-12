document.addEventListener('childsafe:evaluation', ({detail}) => {
  const g=detail.gretel, s=g.summary;
  document.getElementById('gretel-summary').textContent=
    s.fully_masked_spans+' of '+s.annotated_spans+' annotated occurrences fully covered ('+s.full_coverage_pct+'%). '+
    s.partially_masked_spans+' partially covered; '+s.missed_spans+' missed. '+
    s.fully_masked_rows+' of '+g.rows+' documents had all annotated occurrences fully covered.';
  document.getElementById('gretel-scope').textContent=
    'Exact boundaries matched '+s.exact_matches+' times in '+s.predicted_spans+' predicted spans. '+
    'This first-in-file English sample is not a measure of Hindi or Hinglish privacy. Download results for the per-type breakdown and individual document IDs.';
});
