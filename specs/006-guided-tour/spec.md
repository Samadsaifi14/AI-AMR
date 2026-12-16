# Guided tour and introduction

## Requirement

Add an introduction and a tour-guide experience (English, plain language) so any
user knows how to use each feature, how to perform each action, what each feature
is for and why, and can distinguish features and know what to execute.

## Plan

- Introduction section on the home page: what AI-AMR is, who it is for, the
  question it answers, what it does not do (not diagnosis/clinical use; India
  accuracy not established), and the four-step journey.
- Feature guide cards: demo, own data, check, run, accuracy, random unseen
  sample, save/report, research team tools — each "what / why / when".
- Interactive guided tour (`web/tour.js`, vanilla JS, no dependencies):
  highlights each main element in order with what/why/what-to-do text.
  Dismissible, skippable, keyboard accessible (Esc, arrow keys), mobile-safe,
  respects reduced-motion, remembers dismissal in localStorage, restartable
  from "Take the tour" buttons. First visit gets a non-blocking offer only.
- Preserve existing design/UI. No scientific calculation changes. Accuracy
  wording unchanged (165 unseen public isolates, caught 14/29, missed 15,
  4 false alarms; India validity not established).

## Tasks

- [x] Introduction + feature guide section in `web/index.html`
- [x] Tour script `web/tour.js` + styles in `web/style.css`
- [x] README updated in the same commit
- [x] Verification recorded below after tests run

## Verification

Recorded in the commit/PR description and final report: build, web tests,
runtime tests, tour target/ID checks. Known pre-existing Python failure:
`test_wide_public_matrix_pairs_phenotype_and_mic_columns` (unrelated).
