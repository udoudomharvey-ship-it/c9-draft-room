# Workflow story: using Junie as a reviewer first, then as an implementer

I ran Junie CLI in the repo with one rule for the first task: **review only, change nothing**. In a few minutes it produced five severity-ranked findings with file and line references, and confirmed afterwards that no files were touched.

Two of them were things my tests could not catch because the tests only covered the success path:

1. **Data-loss risk.** The data loader deleted the existing database before parsing anything, so a crash mid-rebuild would have destroyed a database that takes minutes to produce. Junie's fix builds into a temporary file and swaps it in atomically, and it wrote the test that proves an old database survives a failed run.
2. **A cleanup script that was too eager.** It stopped processes by name, which would have killed unrelated dev servers on a shared laptop. It is now limited to processes whose working directory is inside the project.

What I learned:
- Start with a read-only prompt. It builds trust in the tool and gives a plan you can approve.
- Keep the repo committed so `git diff` and `git restore` are the safety net, and keep licensed data outside the folder the agent can see.
- Ask for the tests together with the fix: the backend suite went from 7 to 16 tests in that pass.
- An agent reviewing code someone else wrote is most useful on the boring edges (failure paths, scope, binding addresses), not on the happy path.
- Verify the agent's numbers yourself: Junie reported 23 passing backend tests, but my own run showed 20. It had saved three forecast tests in a stray folder that pytest never collected. Running the suite from the project's own test command caught it.
