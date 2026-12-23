### BB Schedule (bb_schedular)

Teacher timetable and syllabus tracker for BB Academy: a mobile-first Vue 3 PWA served at
**`/schedule`** on the ERP site, signing in with the same ERP users.

**Teachers** (any user linked to an Active Employee) see:

- **Today**: their classes in time order with Now / Next, the batch (standard, batch, gender),
  activity, the lesson planned, the Test Portion / HW / Com / Ex / Test lines, and how much of the
  subject is still pending for that batch. **Mark class** records Completed / Partly done /
  Not taken and ticks the portions finished, which updates syllabus progress.
- **My week**: their Mon–Sun timetable.
- **Syllabus progress**: per batch and subject, lessons and portions done vs pending, with the
  next lesson and recent class records.
- **Weekly chart**: the whole standard's week, laid out like the printed chart.

**Schedule Managers** (role `Schedule Manager`, or System Manager) also get:

- **Weekly planner**: edit each batch's Mon–Sun plan (time, subject, teacher, activity, lessons,
  portion lines); add a class to several days at once, copy a day, copy a week to other batches,
  and start a new term plan from a date. Teacher double-booking and overlapping classes are refused.
- **Daily overview**: every class of a day, who takes it, and which ones ended without being marked.
- **Syllabus**: lessons and portions per standard and subject, as BB Academy has them.
- **Batches & subjects**: standards, batches and subjects, as BB Academy has them (read-only).

#### Masters come from BB Academy

This app stores **no** standards, subjects, batches, lessons or portions. They are read live from
the tuition site (bbacademy.dreamtechsolution.com, app `bb_tution_management`) through
`bb_tution_management.schedule_api.get_masters`, cached for 10 minutes (a last good copy is used
if the tuition site is down). **Reload** under *Batches & subjects* reads them again at once.

- A **batch** is a standard + BB Academy batch + gender that has active students, keyed
  `STANDARD|BATCH|GENDER` (e.g. `10TH|II|Girls`).
- A standard's **subjects** are its `Subject.standard_applicable` entries plus subjects with lessons for it.
- A lesson's **portions** are the portions that subject uses in BB Academy performance records.

Connect it once: on the tuition site generate an API key for a user who can read Standard,
Subject, Lesson, Portion, Batch and Student, and enter it in **Schedule Settings**
(`/app/schedule-settings`). When both apps are installed on one site no key is needed: the data
is read directly.

#### Data model

`Schedule Settings` (connection to BB Academy),
`Weekly Plan` (+ `Weekly Plan Slot` rows), `Class Log` (one per class per date) and
`Syllabus Progress` (one per batch and lesson: the portions done).

#### Build and deploy

```bash
cd apps/bb_schedular/frontend && npm ci && npm run build   # writes public/schedule + www/schedule.html
bench --site bbacademy-erp.dreamtechsolution.com execute bb_schedular.setup.install.sync
bench --site bbacademy-erp.dreamtechsolution.com clear-cache
# reload gunicorn so the new hooks (route rules, headers) are picked up
```

`frontend/` is a Vite + Tailwind app; `npm run dev` proxies the API to the local bench (port 8086).
`npm run icons` redraws the app icons. An end-to-end API check that rolls itself back:

```bash
bench --site <site> console   # then: import bb_schedular.tests.flow_check as f; f.run()
```

#### License

mit
