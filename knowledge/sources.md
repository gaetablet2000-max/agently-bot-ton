# Sources

Each source has an ID. Practices cite these IDs. A source that no practice cites is removed.

**Last research sweep:** 2026-12-30. ([RESEARCH.md](RESEARCH.md) sets this date at each sweep, also
when the sweep found nothing. The other dates on this page are those of the sources.)

## Earlier projects

| ID | Source | Date |
|---|---|---|
| PRJ | Earlier projects built with coding agents by experienced practitioners: their rules, the reasons that they wrote for each rule, and their measurements (session transcripts, CI runs, pull requests). Not published here. The numbers are rounded as they were reported. | 2026-12-30 |

**What `[PRJ]` cannot tell.** It is several projects under one ID, and the parts cannot be told apart
any more. Unless a practice says it, nobody knows which project a line comes from, how large its code
was, which harness and profile it used, or whether two lines come from the same project. So `[PRJ]`
counts as one source, never as an agreement of many, and a practice that rests on it alone has the
confidence "low".

**A new project gets its own row**, with an anonymous ID (`PRJ-A`, `PRJ-B`; `PRJ-A-CI` for one set of
measurements). No name, no transcript and no private data: these columns are enough. A practice that
cites it moves off `[PRJ]`.

| ID | Period | Sample | Method | Conditions (size of the code, harness, profile) | Limits |
|---|---|---|---|---|---|

## Studies

Read from the paper or its official page, unless the row says otherwise. Level S. A number that a
figure holds and the text does not was not read.

| ID | Source | Date |
|---|---|---|
| METR-MERGE | METR, "Many SWE-bench-passing PRs would not be merged into main": 4 maintainers, 3 repositories, 296 agent pull requests; the grader is about 24 points above the maintainers. One benchmark, one harness. https://metr.org/notes/2026-03-10-many-swe-bench-passing-prs-would-not-be-merged-into-main/ | 2026-03-10 |
| METR-RCT | METR, randomized trial: 16 developers, 246 tasks, 19% slower with AI, believed 20% faster. Marked out of date by METR; the follow-up of 2026-02-24 (57 developers) gave no reliable number. https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/ | 2025-07-10 |
| IMPOSSIBLE | Zhong, Raghunathan, Carlini, "ImpossibleBench: Measuring LLMs' Propensity of Exploiting Test Cases", ICLR 2026. arXiv 2510.20270 | 2025-10-23 |
| AGENTS-MD | Gloaguen et al., "Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?", ICLR 2026. Python only. arXiv 2602.11988 | 2026-02-12 |
| LLM-TESTS | Charoosaei, Richter, Papadakis, "On the Risks of using LLM-Generated Tests for Regression Testing". One model (Claude Haiku 4.5), injected faults. arXiv 2610.11835 | 2026-10-08 |
| SELF-PREF | Panickssery, Bowman, Feng, "LLM Evaluators Recognize and Favor Their Own Generations". Summaries, not code. arXiv 2404.13076 | 2024-04-15 |
| ADI | "Agent Data Injection Attacks are Realistic Threats to AI Agents": Claude Code, Codex, Gemini CLI. Later sections read through a summary. arXiv 2607.05120 | 2026-07-06 |
| MAST | Cemri et al., "Why Do Multi-Agent LLM Systems Fail?", NeurIPS 2025: 14 failure modes from 1,600 traces of 7 frameworks. Abstract read. arXiv 2503.13657 | 2025-03-17 |
| FLICT | "AgenticFlict: A Large-Scale Dataset of Merge Conflicts in AI Coding Agent Pull Requests on GitHub": 142,652 agent pull requests. Its tables and text differ slightly. arXiv 2604.03551 | 2026-04 |
| TDD | Mathews, Nagappan, "Test-Driven Development for Code Generation": GPT-4 and Llama 3 on MBPP and HumanEval. Abstract read. arXiv 2402.13521 | 2024-02-21 |
| DORA-2025 | Google DORA, "State of AI-assisted Software Development": a survey of about 5,000 professionals. Read through summaries. https://dora.dev/dora-report-2025/ | 2025-09 |

## Vendors and practitioners

Measurements by a vendor of its own product, or reports with no stated method. Level P.

| ID | Source | Date |
|---|---|---|
| ANT-MULTI | Anthropic, "How we built our multi-agent research system". https://www.anthropic.com/engineering/multi-agent-research-system | 2025-06-13 |
| ANT-HARNESS | Anthropic, "Effective harnesses for long-running agents". https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents | 2025-11-26 |
| CURSOR | Cursor, "Scaling long-running autonomous coding". Read through search excerpts. https://cursor.com/blog/scaling-agents | 2026-01 |
| GITCLEAR | GitClear, "AI Copilot Code Quality 2025": 211 million changed lines. The vendor sells code analytics. https://www.gitclear.com/ai_assistant_code_quality_2025_research | 2025-02 |
| CHROMA | Chroma, "Context Rot": 18 models, the same task at growing input length. Read through summaries. https://research.trychroma.com/context-rot | 2025-07 |

Found and not used: Watanabe et al. (arXiv 2509.14745), 567 Claude Code pull requests, 83.8% merged
against 91.0% of human ones; 45% of the merged ones needed changes, as did 41.5% of the human ones.
Not read: Bosu, Greiler, Bird, "Characteristics of Useful Code Reviews" (MSR 2015); the PDF gave no
text.

## Owner

| ID | Source | Date |
|---|---|---|
| OWN | A choice of the owner of this base, given in a session. | — |
