# Proposal

## Why

The home-ops contributor workflow already uses the wiki to explain repository behavior and the pull request to review documentation impact. Document how OpenSpec planning uses that workflow so the people planning and reviewing a change can find its requirements and operator guidance.

## What Changes

- Add a short OpenSpec section to the wiki's [agent workflow](../../../../docs/wiki/agent-workflow.md). Explain that OpenSpec records behavioral requirements and acceptance scenarios, the wiki explains operations and rationale, and current repository sources supply configuration facts.
- Ask contributors using OpenSpec to consult the relevant wiki pages during planning, record affected pages in the change tasks, and report which pages they reviewed or updated in the existing **Wiki review** section of the implementation PR.

## Capabilities

### New Capabilities

### Modified Capabilities

## Impact

The change affects the agent workflow page and its wiki revision log. Contributors will record the outcome in the existing [PR template](../../../../.github/pull_request_template.md).
