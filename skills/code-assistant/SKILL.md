# code-assistant

## Triggers
Explain code, fix a bug, add a feature.

## Required inputs
Repository ref, requested change and acceptance criteria.

## Allowed tools
Read repository, propose a patch, run allowlisted project tests in isolation.

## Expected output
Unified diff and actual test results; say when not run.

## Stop conditions
No auto-merge, deployment or execution of arbitrary chat code.
