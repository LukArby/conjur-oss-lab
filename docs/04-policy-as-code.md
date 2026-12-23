# 04 — Policy as code

This is the real cultural jump, and the reason Conjur fits the DevOps world where a traditional PAM struggles.

## Three ways to load a policy

| Command | Effect | Use |
|---|---|---|
| `conjur policy load` | **additive**: creates what is new, removes nothing | growing the tree |
| `conjur policy update` | additive, and also carries out the explicit `!delete`, `!revoke` and `!deny` statements in the file | targeted changes and removals |
| `conjur policy replace` | **replaces**: whatever is not in the file is DELETED from that branch | full realignment |

`replace` can destroy data: load a file that is shorter than what the branch holds today and the difference disappears, variables included. In production it is used only with review and a backup.

## Why it changes everything

With the policy in Git you get things a classic PAM does not give you:

- **Peer review**: whoever grants access to a secret opens a merge request instead of ticking a box
- **History**: who granted what, when, and why, in the commit message
- **Rollback**: `git revert`, then load again
- **Reproducibility**: the same file builds the same environment in dev, test and production
- **Automated checks**: the pipeline validates policies before the merge

It is also the argument that wins over application teams, who usually see PAM as a bureaucratic obstacle: here security comes into their tool instead of forcing them out of it.

## A first policy, read line by line

This is the one the lab loads ([`lab/policy/lab-app.yml`](../lab/policy/lab-app.yml)):

```yaml
- !policy
  id: lab-app
  body:
    - !group operators
    - !layer
    - !host web01

    - !grant
      role: !layer
      member: !host web01

    - &variables
      - !variable db/username
      - !variable db/password

    - !permit
      role: !layer
      privileges: [ read, execute ]
      resources: *variables

    - !permit
      role: !group operators
      privileges: [ read, execute, update ]
      resources: *variables
```

- `!policy id: lab-app` opens a branch. Everything in `body` lives under `lab-app/`.
- `!layer` with no ID is the layer named after the branch: `lab-app`.
- `!grant` puts the host `web01` in that layer.
- The first `!permit` lets the layer, and so the host, see and read the two variables.
- The second lets the people in `operators` also write them.

The machine gets `read` and `execute`; the human gets `update` as well. It is the same reasoning as Safe permissions, but declarative and versioned.

Next: [a Kubernetes example](05-kubernetes-example.md).
