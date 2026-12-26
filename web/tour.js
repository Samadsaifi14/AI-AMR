'use strict';
/* Guided tour for the AI-AMR workspace.
   Plain-language walkthrough of the user-facing features. Dismissible,
   skippable, keyboard accessible, restartable from the "Take the tour"
   buttons. Remembers dismissal in localStorage so returning users are
   not nagged; first-time visitors get a small, non-blocking offer. */
(() => {
  const STORAGE_KEY = 'ai-amr-tour-seen';
  const steps = [
    {
      target: '#introduction',
      title: 'Welcome to AI-AMR',
      what: 'This workspace estimates antibiotic resistance from laboratory test results, entirely in your browser.',
      why: 'Start here to understand what the tool can and cannot tell you — it is a research aid, not a diagnosis.',
      do: 'Read the introduction, then press Next and we will walk through each feature.'
    },
    {
      target: '#start-demo',
      title: 'Try the demo first',
      what: 'A practice run using generated (synthetic) isolates. No file or setup needed.',
      why: 'It is the safest way to learn the workflow. Demo results never show real-world accuracy.',
      do: 'Click "Start the guided demo" when you want to practise.'
    },
    {
      target: '#start-upload',
      title: 'Use your own laboratory data',
      what: 'Upload a de-identified AST CSV or Excel file. It is processed on your device and never uploaded.',
      why: 'Use this when you want to explore resistance patterns in your own isolates.',
      do: 'Click "Choose my data", then follow the column-matching steps. You need species, isolate IDs, AST results and lab method details.'
    },
    {
      target: '#audit',
      title: 'Step 1 — Check the data',
      what: '"Check data" reviews whether your records are complete and whether there are enough resistant and susceptible examples.',
      why: 'A model tested on too few examples proves nothing. Warnings here tell you what to fix before running.',
      do: 'Click "Check data" after choosing your data, and read any warnings carefully.'
    },
    {
      target: '#train',
      title: 'Step 2 — Run the analysis',
      what: 'One click runs the analysis with recommended settings. It learns from part of your labelled data and tests itself on separate isolates it never saw.',
      why: 'Testing on unseen isolates is the only honest measure of accuracy — you do not need to change any settings.',
      do: 'Click "Run analysis" and wait for the result. The first run downloads analysis tools and can take a few minutes.'
    },
    {
      target: '#accuracy',
      title: 'Step 3 — Review how accurate it is',
      what: 'This panel shows real counts: resistant isolates caught, resistant isolates missed, and false alarms.',
      why: 'Missed resistance is the dangerous error, and a single percentage can hide it. Accuracy in India is not established yet.',
      do: 'Read the counts after every run before trusting any estimate.'
    },
    {
      target: '#random-sample',
      title: 'Test it yourself with a random unseen sample',
      what: 'Each click draws a random isolate the model was never trained on. You see its estimate first, then reveal the true laboratory result.',
      why: 'Because the sample is random and unseen, the model cannot simply remember it — this is a fair test.',
      do: 'After a run, click "Show me a random unseen sample", make your guess, then reveal the answer.'
    },
    {
      target: '#results',
      title: 'Step 4 — Save your report',
      what: 'Download your experiment files and a readable HTML report.',
      why: 'This keeps a reproducible record you can share with your team and repeat later.',
      do: 'Use "Save experiment files" or "Download HTML report" in the results section.'
    },
    {
      target: '#research-toggle',
      title: 'Research team tools (most users can ignore this)',
      what: 'Advanced model settings, validation choices and technical files, hidden by default.',
      why: 'These are for the modelling team tuning the system itself. The recommended settings are already applied for you.',
      do: 'Leave this off unless you are developing the model. That is the whole tour — happy exploring!'
    }
  ];

  let index = -1;
  let highlight = null;
  let card = null;
  let invite = null;
  let lastFocus = null;

  const seen = () => { try { return localStorage.getItem(STORAGE_KEY) === '1'; } catch { return false; } };
  const markSeen = () => { try { localStorage.setItem(STORAGE_KEY, '1'); } catch { /* private mode */ } };

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  let highlightFrame = 0;
  function positionHighlight() {
    if (!highlight || index < 0) return;
    const target = document.querySelector(steps[index].target);
    if (!target) return;
    const rect = target.getBoundingClientRect();
    const pad = 8;
    highlight.style.transform = 'translate(' + (rect.left + window.scrollX - pad) + 'px,' + (rect.top + window.scrollY - pad) + 'px)';
    highlight.style.width = (rect.width + pad * 2) + 'px';
    highlight.style.height = (rect.height + pad * 2) + 'px';
  }
  function queueHighlight() {
    if (highlightFrame) return;
    highlightFrame = window.requestAnimationFrame(() => { highlightFrame = 0; positionHighlight(); });
  }

  function render() {
    const step = steps[index];
    const target = document.querySelector(step.target);
    if (!target) { next(); return; }
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    target.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'center' });
    window.setTimeout(positionHighlight, 350);
    positionHighlight();

    card.replaceChildren();
    const head = el('div', 'tour-head');
    head.append(el('p', 'eyebrow', 'GUIDED TOUR · STEP ' + (index + 1) + ' OF ' + steps.length));
    const close = el('button', 'tour-close', '×');
    close.type = 'button';
    close.setAttribute('aria-label', 'Close tour');
    close.addEventListener('click', end);
    head.append(close);
    card.append(head);
    card.append(el('h3', null, step.title));
    const lines = [
      ['What it is: ', step.what],
      ['Why use it: ', step.why],
      ['What to do: ', step.do]
    ];
    for (const [label, text] of lines) {
      const p = el('p');
      const strong = el('strong', null, label);
      p.append(strong, document.createTextNode(text));
      card.append(p);
    }
    const nav = el('div', 'tour-nav');
    const skip = el('button', 'tour-skip', 'Skip tour');
    skip.type = 'button';
    skip.addEventListener('click', end);
    nav.append(skip);
    if (index > 0) {
      const back = el('button', null, 'Back');
      back.type = 'button';
      back.addEventListener('click', () => { index -= 1; render(); });
      nav.append(back);
    }
    const nextBtn = el('button', 'primary', index === steps.length - 1 ? 'Finish' : 'Next');
    nextBtn.type = 'button';
    nextBtn.addEventListener('click', next);
    nav.append(nextBtn);
    card.append(nav);
    nextBtn.focus();
  }

  function next() {
    if (index >= steps.length - 1) { end(); return; }
    index += 1;
    render();
  }

  function start() {
    dismissInvite();
    if (card) return;
    lastFocus = document.activeElement;
    highlight = el('div', 'tour-highlight');
    highlight.setAttribute('aria-hidden', 'true');
    document.body.append(highlight);
    card = el('div', 'tour-card');
    card.setAttribute('role', 'dialog');
    card.setAttribute('aria-label', 'Guided tour');
    document.body.append(card);
    index = 0;
    render();
    window.addEventListener('resize', queueHighlight);
    window.addEventListener('scroll', queueHighlight, { passive: true });
    document.addEventListener('keydown', onKey);
  }

  function end() {
    markSeen();
    if (highlightFrame) window.cancelAnimationFrame(highlightFrame);
    highlightFrame = 0;
    if (highlight) highlight.remove();
    if (card) card.remove();
    highlight = null;
    card = null;
    index = -1;
    window.removeEventListener('resize', queueHighlight);
    window.removeEventListener('scroll', queueHighlight);
    document.removeEventListener('keydown', onKey);
    if (lastFocus && document.contains(lastFocus)) lastFocus.focus();
  }

  function onKey(event) {
    if (!card) return;
    if (event.key === 'Escape') end();
    else if (event.key === 'ArrowRight') next();
    else if (event.key === 'ArrowLeft' && index > 0) { index -= 1; render(); }
  }

  function dismissInvite() {
    if (invite) { invite.remove(); invite = null; }
  }

  function offerTour() {
    if (seen()) return;
    invite = el('div', 'tour-invite');
    invite.setAttribute('role', 'status');
    invite.append(el('p', null, 'New here? Take a 1-minute guided tour of every feature.'));
    const row = el('div', 'tour-nav');
    const startBtn = el('button', 'primary', 'Take the tour');
    startBtn.type = 'button';
    startBtn.addEventListener('click', start);
    const noBtn = el('button', null, 'No thanks');
    noBtn.type = 'button';
    noBtn.addEventListener('click', () => { markSeen(); dismissInvite(); });
    row.append(noBtn, startBtn);
    invite.append(row);
    document.body.append(invite);
  }

  for (const id of ['tour-start', 'tour-start-hero', 'tour-start-guide']) {
    const button = document.getElementById(id);
    if (button) button.addEventListener('click', start);
  }
  offerTour();
})();
