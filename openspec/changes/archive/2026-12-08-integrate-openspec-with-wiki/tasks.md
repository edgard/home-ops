# Tasks

## 1. Document the OpenSpec workflow

- [x] 1.1 Add a short OpenSpec subsection under **Developer Loop** in the [agent workflow](../../../../docs/wiki/agent-workflow.md). Review the text for three instructions: check relevant wiki pages while planning, name affected pages in the OpenSpec tasks, and update those pages as needed in the implementation PR. Confirm the subsection explains where to find agreed behavior, operator guidance, and current configuration facts.
- [x] 1.2 Refresh the workflow page's `Reviewed against` reference and add a linked revision entry to the [wiki log](../../../../docs/wiki/log.md). Verify the entry points to the new subsection and that the [existing PR template](../../../../.github/pull_request_template.md) can record which pages were checked or updated.
- [x] 1.3 Run `task test -- validation/test_wiki.py`, `task fmt`, and `task check`. Verify the diff is limited to the planned wiki revision and OpenSpec artifacts. Record the checks under **Validation** and the affected pages under **Wiki review** in the implementation PR.
