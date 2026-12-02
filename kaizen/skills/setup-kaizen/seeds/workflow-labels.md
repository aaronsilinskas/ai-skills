# Workflow labels

The **workflow labels** are the GitHub labels the workflows and skills apply to issues.
This repo holds each of them with the colour and description below, and `kaizen issue publish` refuses a label the repo lacks.
The `setup-kaizen` skill writes this file and creates the labels the repo lacks; it never edits a label already there.

| Label                 | Colour    | Description                                  | Role                                                                         |
| --------------------- | --------- | -------------------------------------------- | ---------------------------------------------------------------------------- |
| `needs-triage`        | `#fbca04` | Maintainer needs to evaluate this issue      | Triage role: an issue waiting for the maintainer to evaluate it.             |
| `needs-info`          | `#d876e3` | Waiting on reporter for more information     | Triage role: an issue waiting on its reporter.                               |
| `ready-for-agent`     | `#0e8a16` | Fully specified, ready for an AFK agent      | Triage role: an issue an agent can build without a human.                    |
| `ready-for-human`     | `#1d76db` | Requires human implementation                | Triage role: an issue only a human can build.                                |
| `idea`                | `#c5def5` | Idea captured to revisit later               | An idea `to-idea` captured, not yet a spec or a ticket.                      |
| `spec`                | `#5319e7` | Published, grilled spec ready for to-tickets | A spec, whose sub-issues are the tickets `to-tickets` cuts from it.          |
| `wayfinder:map`       | `#bfd4f2` | Wayfinder map                                | The one map issue of a `wayfinder` run, whose child issues are its tickets.  |
| `wayfinder:research`  | `#bfd4f2` | Wayfinder research                           | A wayfinder ticket that reads sources to surface a fact a decision waits on. |
| `wayfinder:prototype` | `#bfd4f2` | Wayfinder prototype                          | A wayfinder ticket that builds a rough artifact for the user to react to.    |
| `wayfinder:grilling`  | `#bfd4f2` | Wayfinder grilling                           | A wayfinder ticket settled by grilling the user.                             |
| `wayfinder:task`      | `#bfd4f2` | Wayfinder task                               | A wayfinder ticket for manual work that must happen before a decision.       |

The four triage roles above, with `wontfix`, are the five triage roles, and [triage-labels.md](triage-labels.md) maps each role to its label.
`wontfix` is GitHub's default label, so it is not a workflow label.
Every other role is defined here.
