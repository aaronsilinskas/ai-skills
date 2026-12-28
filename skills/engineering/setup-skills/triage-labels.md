# Triage Labels

The skills speak in terms of roles: five triage states, `idea` for `to-idea`, and five for `wayfinder`. This file maps each role to the actual label string used in this repo's issue tracker.

| Role in the skills    | Label in our tracker  | Meaning                                  |
| --------------------- | --------------------- | ---------------------------------------- |
| `needs-triage`        | `needs-triage`        | Maintainer needs to evaluate this issue  |
| `needs-info`          | `needs-info`          | Waiting on reporter for more information |
| `ready-for-agent`     | `ready-for-agent`     | Fully specified, ready for an AFK agent  |
| `ready-for-human`     | `ready-for-human`     | Requires human implementation            |
| `wontfix`             | `wontfix`             | Will not be actioned                     |
| `idea`                | `idea`                | Idea captured to revisit later           |
| `wayfinder:map`       | `wayfinder:map`       | The map issue of a `wayfinder` run       |
| `wayfinder:research`  | `wayfinder:research`  | Ticket that reads sources for a fact     |
| `wayfinder:prototype` | `wayfinder:prototype` | Ticket that builds a rough artifact      |
| `wayfinder:grilling`  | `wayfinder:grilling`  | Ticket settled by grilling the user      |
| `wayfinder:task`      | `wayfinder:task`      | Ticket for manual work before a decision |

When a skill mentions a role (e.g. "apply the AFK-ready triage label"), use the corresponding label string from this table.

Edit the "Label in our tracker" column to match whatever vocabulary you actually use, except the `wayfinder:*` names, which `wayfinder` applies as they are.
