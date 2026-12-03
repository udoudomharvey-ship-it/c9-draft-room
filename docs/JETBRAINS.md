# JetBrains tooling

**Junie CLI (v26.11.3, JetBrains AI)** was run inside the repository for a read-only review, then used to fix what it found:

- The review reported five issues: the loader deleting the previous database before a rebuild succeeded, the cleanup script matching unrelated processes, the API bound and CORS-open beyond localhost, the draft catalog omitting champions not seen in the data, and a stale-response race in the UI.
- Junie then fixed them: the loader now builds into a temporary file and replaces the database atomically (with a failure test), the cleanup script only stops processes whose working directory is inside the project, Docker ports and CORS are restricted to localhost, and UI requests ignore stale responses.
- It also added tests. The backend suite grew from 7 to 16 tests during that pass.

**Other tools.** Claude (Anthropic) was used as a coding assistant for scaffolding and iteration on the application. Junie's review and fixes are visible in the commit history (see the commit "Fix review findings").

**Second Junie pass (feature work).** Junie CLI implemented three features, each with tests and a typecheck run before it reported back:
- a downloadable Markdown scouting report (backend `/api/report/{team}` plus a header download button);
- Zustand store tests and Bo5 draft-flow tests (series end, lock growth, side alternation, post-series errors);
- a Fearless forecast API and panel showing each starter's remaining champion pool and a risk label.

After this pass the backend suite had 23 tests and the frontend suite 13.

**Third Junie pass.** Junie CLI added an honest empty state for teams without parsed feed data (UI panel and report text, with a test) and a progress line in the data loader. After this pass the backend suite had 24 tests and the frontend suite 13.

**Fourth Junie pass.** Junie CLI added the series summary screen and a demo-only auto-fill helper (`?demo=1`), a pure, seeded and unit-tested function that completes a legal draft while respecting Fearless locks. The frontend suite grew from 13 to 20 tests.
