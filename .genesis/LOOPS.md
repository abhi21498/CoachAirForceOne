# LOOPS.md

## Core Loop Primitives (from Genesis)

### G0 – Existence Pre‑Flight
*Purpose:* Verify that the minimum conditions to begin work are satisfied (repo exists, basic tooling available, no blocking issues).  
*Entrance Criteria:* Repository cloned or initialized, basic dependencies (git, python, node if needed) installed.  
*Exit Criteria:* All green; ready to start L1 BUILD.  
*Typical Checks:*  
- [ ] `.git/` directory present.  
- [ ] Python 3.11+ available (`python --version`).  
- [ ] Git available (`git --version`).  
- [ ] No outstanding blockers recorded in `»Das Blockers.md`` (if used).

### L1 – BUILD
*Purpose:* Implement the current slice of work (as defined in `PLAN.md` for the active milestone) using Test‑Driven Development (TDD).  
*Entrance Criteria:* KICKOFF.md (or milestone‑specific kickoff) approved, development branch checked out.  
*Exit Criteria:* All unit tests for the slice pass, code conforms to style, and the demo command for the milestone succeeds.  
*Steps:*  
1. Write a failing test for the smallest piece of functionality.  
2. Run the test to confirm failure.  
3. Implement the minimal code to make the test pass.  
4. Run the full test suite to ensure no regressions.  
5. Refactor if needed, keeping tests green.  
6. Commit the changes with a descriptive message.  
7. Repeat until the milestone’s demo command works.

### L2 – VERIFY
*Purpose:* Verify that the built increment satisfies the agreed‑upon acceptance criteria and does not introduce regressions.  
*Entrance Criteria:* L1 BUILD completed and demo command successful.  
*Exit Criteria:* Verification checklist passed; any defects logged and addressed before proceeding.  
*Activities:*  
- Run the full test suite (`pytest -v`).  
- Execute any integration or scenario tests specific to the milestone.  
- Review updated documentation (e.g., ADRs, knowledge log) for completeness.  
- Ensure the Definition of Done (DoD) for the milestone is satisfied.

### L3 – (Optional) EXECUTE / DEPLOY
*Purpose:* Deploy the built artifact to a staging or production‑like environment for smoke testing.  
*Entrance Criteria:* L2 VERIFY passed.  
*Exit Criteria:* Smoke tests pass, basic health checks return expected results.  
*Activities:*  
- Build distributable (e.g., Docker image, zip).  
- Deploy to a temporary environment.  
- Run basic endpoint or script checks.  
- Collect logs and metrics.

### L4 – (Optional) RELEASE
*Purpose:* Release the versioned artifact and update release notes.  
*Entrance Criteria:* L3 EXECUTE succeeded (if applicable).  
*Exit Criteria:* Version tag pushed, release notes published, artifact uploaded to registry.  

## Project‑Specific Loops (examples)

While the core loops above are sufficient for most linear work, you may define additional loops for recurring activities, e.g.:

- **reflection.sae** – If a Self‑Attention Encoder (SAE) reflection worker is added later, a loop could train the SAE, evaluate monosemanticity, and update the knowledge base.  
- **review.human** – A loop that pulls generated outreach, presents it to a human reviewer, captures the decision, and logs it to the knowledge base.  

These would be defined similarly: entrance criteria, exit criteria, and a repeatable set of steps.

## How to Use This File
When starting a milestone, consult `KICKOFF.md` (or a milestone‑specific kickoff) for the exact demo command and verifier checklist. Execute L1 → L2 → (optional L3/L4) until the milestone is complete, then advance to the next milestone’s KICKOFF.