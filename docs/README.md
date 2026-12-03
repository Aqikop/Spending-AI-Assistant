# Docs

All data in this project is simulated. Terms are defined in [`../CONTEXT.md`](../CONTEXT.md).

| File                            | What it is                                                                       |
| ------------------------------- | -------------------------------------------------------------------------------- |
| `agent_context.md`              | Problem, goal, transaction groups, original workflow and design decisions        |
| `agent_io_spec.md`              | Evidence bundle input, decision output, categories, thresholds                   |
| `Workflow_draft.md`             | Architecture and flow: Flow 1 labeling, Flow 2 advice                            |
| `tech_stack_and_conventions.md` | Tech stack, folder layout, codebase rules, API contract and stubs                |
| `folder_structure.md`           | What each folder and file in `app/` holds, and where new code goes               |
| `workload_plan_draft.md`        | Who does what, day by day, milestones (historical plan, not updated)             |
| `ec2_deploy.md`                 | Deploy on one small VM with Docker Compose and nginx                             |
| `auth_and_profile_proposal.md`  | Notes on login and profile endpoints for the frontend                            |

The design documents were written before the build. Where they differ from the code, the code and the root `README.md` are right.

Contract changes (models, category enum, thresholds) go in their own commit and update `agent_io_spec.md`.
