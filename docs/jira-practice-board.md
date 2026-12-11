# Personal practice board

This is a practice backlog I wrote for myself while preparing. It is not a board from an employer, and it does not describe work I did at a company.

## Project

Customer migration validation practice.

## Sprint

Sprint 1, one week. Goal: migrate a sample customer file, reject bad rows, and produce a sign-off report.

## Issues

| Key | Type | Priority | Status | Summary |
| --- | --- | --- | --- | --- |
| MIG-1 | Story | High | Done | Migrate valid customer rows from CSV into the destination database |
| MIG-2 | Story | High | Done | Reject missing values, bad plans, bad regions, and duplicate IDs |
| MIG-3 | Task | Medium | Done | Write the migration sign-off report and execution log |
| MIG-4 | Bug | High | Done | Duplicate `C-1002` was a candidate to be inserted twice |
| MIG-5 | Task | Medium | To do | Point the same loader at PostgreSQL when Docker is available |

## Acceptance criteria

MIG-1

- Given the sample CSV, when the migration runs with an empty destination, then the eight valid customers are stored.
- Given a second run of the same file, when the destination already contains those IDs, then those rows are skipped.

MIG-2

- Given a row with a missing email, an unknown plan, or a region that is not two letters, when validation runs, then the row is failed and is absent from the destination.
- Given two rows with the same customer ID, when the second row is valid, then it is skipped as a duplicate.

MIG-4

- Given the sample file, when migration finishes, then exactly one `C-1002` exists in the destination and the second source line is listed as skipped.

## Lifecycle this practice issue followed

1. To do: MIG-4 was opened after reading the sample file and noticing `C-1002` twice.
2. In progress: the loader started tracking IDs seen in the file and IDs already stored.
3. In review: pytest covered the duplicate, the empty file, and a destination that already held a bad row.
4. Done: the sign-off report lists the skipped duplicate, and the destination check confirms IDs are unique.

## What I would say in an interview

I used this board to practise writing a bug, acceptance criteria, and a sprint. I have not used Jira on a team yet.
