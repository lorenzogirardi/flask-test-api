# GitHub Actions guide: what runs, when, and who does what

Start here if the Actions tab is confusing. This page is the map; the rules and
guarantees are in [13-agent-pipeline.md](13-agent-pipeline.md).

## GitHub Actions in five words

| Word | Meaning |
|---|---|
| **Workflow** | One `.yml` file in `.github/workflows/` |
| **`on:`** | What starts it: a pull request, a push, a schedule, another workflow finishing, or a button |
| **Job** | A block of work on its own clean machine. Jobs run in parallel unless `needs:` makes one wait |
| **Step** | One command or action inside a job |
| **`uses:`** | "Run something written elsewhere" (an action, or a whole workflow) |

## Where the logic lives

Most agent workflows here only say **when** to run and with which settings. **What**
they do is in another repository, [`ci-shared`](https://github.com/lorenzogirardi/ci-shared),
tag `v3`:

```yaml
# .github/workflows/agent-change.yml (excerpt)
on:
  pull_request: ...                      # when: here
jobs:
  pull-request:
    uses: lorenzogirardi/ci-shared/.github/workflows/reusable_agent-change.yml@v3   # what: there
```

## The life of a pull request

```mermaid
flowchart TD
    PR[Pull request opened or updated] --> CHECKS[PR Checks<br/>real tests, no AI]
    PR --> AGENTS[Agent Change<br/>AI roles]
    CHECKS -- red --> REPAIR[Agent CI Failure<br/>reads the logs, pushes a fix]
    REPAIR -- new commit --> CHECKS
    AGENTS -- certified --> MERGE[Agent Merge]
    CHECKS -- green --> MERGE
    MERGE --> MAIN[Push to main]
    MERGE --> NOTES[AI Release Notes]
    MAIN --> BUILD[Python application<br/>build, publish, deploy check]
    MAIN --> LOG[Changelog]
    BUILD -- red --> GUARD[Agent Main Guard<br/>reverts]
```

Nobody has to approve anything: a certified pull request with green checks is merged
automatically. Open it as a **draft** if you do not want that yet: the agents skip drafts.

## The roles: architect, developer and the others

They are **not separate workflows**. They are steps of one run of `Agent Change`,
each one a model call with its own job to do, in this order:

| # | Role | What it does | When |
|---|---|---|---|
| 1 | Deterministic checks (no AI) | Install, lint, tests, smoke test | Always, and again after every change |
| 2 | **Architect** (opens) | Reads the code and the PR title and description, writes the brief everyone follows | Always |
| 3 | **Developer** | Does what the brief asks, commits to the PR branch | Writes nothing if the change is already right |
| 4 | **Second developer** | Accepts the result or sends it back | Up to 3 rounds |
| 5 | **QA** | Adds the missing tests | Application code changed |
| 6 | **SRE** and **security** | Read what the tools reported and leave notes | Files touched call for it |
| 7 | **Documentation reviewer** | Brings the documents in line | Documents mention what changed |
| 8 | **Architect** (closes) | Checks the brief was done, asks the developer once more if not | Always |

So the architect decides *what* must happen, the developer does it, and the others
check it. Your PR **title and description are the task**: write what you mean, because
a vague one gives a vague brief.

The **Docs Architect** workflow is something else: run by hand, it only proposes a
documentation structure and changes nothing.

## All workflows

| Name in the Actions tab | File | Starts on | Does |
|---|---|---|---|
| PR Checks | `pr-checks.yml` | Pull request, manual | Lint, tests, integration, image build and deploy. No AI decides anything |
| Agent Change | `agent-change.yml` | Pull request, push to `main` | The roles above |
| Agent CI Failure | `agent-ci-failure.yml` | PR Checks finished red | Decides if code or test is wrong, pushes a fix (at most 3 in a row) |
| Agent Merge | `agent-merge.yml` | PR Checks finished, push to `main`, every 30 min | Merges certified and green pull requests |
| Agent Main Guard | `agent-main-guard.yml` | `Python application` finished | If red because of a code change, reverts to the last green state |
| Python application | `pipeline.yml` | Push to `main`, manual | Tests, publishes the image, scans, bumps the Helm tag, checks it on a kind cluster |
| Changelog | `changelog.yml` | Push to `main` | One entry in `CHANGELOG.md`, no AI |
| AI Release Notes | `release-notes.yml` | Pull request merged | Comments release notes on it |
| Pipeline Health | `pipeline-health.yml` | Push to `main`, PR Checks finished, every 30 min, manual | Finds stuck or unbuilt work, no AI |
| Pipeline Canary | `pipeline-canary.yml` | Nightly, manual, engine release | A test PR with a planted bug, to see the agents still work. Never merged |
| Docs Architect | `docs-architect.yml` | Manual | Documentation proposal only |

GitHub often starts scheduled runs late.

## Reading a run

1. Open the **pull request** first, not the Actions tab. The agents keep one comment
   there with what happened, the architect's brief and each role's findings.
2. `Certified at <sha>` means the agents are done. A new push cancels the certification
   and the cycle starts again.
3. Label `agent-abandoned`: the agents gave up, the comment says why.
4. Label `agent-reverted`: it was merged, broke `main`, and was taken back.

| Colour or state | Meaning |
|---|---|
| Green | Done |
| `skipped` | A guard decided there was nothing to do. Normal |
| `cancelled` | A newer run replaced it, or the branch was closed. Usually normal |
| Red | Something failed: open the run and read its summary |

Runs started by another workflow finishing are listed by GitHub under `main`, even
when they are about a pull request. Read the run title.
