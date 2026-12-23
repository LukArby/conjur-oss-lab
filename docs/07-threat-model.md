# 07 — Threat model: what you gain and what you do not

The examples are in Kubernetes terms; the reasoning is the same for pipelines and virtual machines.

## What you gain

- the secret is no longer in Git, nor in manifests, nor in etcd (unless you choose Kubernetes Secrets mode)
- you rotate in one place and the consumers pick the value up again
- you revoke centrally: remove the `!permit` and access ends, without touching the cluster
- **traceability**: who read what and when, failed attempts included
- one identity per service account, not one shared key

## What you do not gain

- whoever has `kubectl exec` into the pod reads the secret from the file or from memory
- whoever can create pods with that service account inherits its identity: **the security of the model rests on Kubernetes RBAC**
- the application, once it has the password, does what it wants with it, including logging it

## The balance

Even against an administrator who steals, four things change with Conjur: **you know it happened**, **you cut it off in one place**, **the blast radius is limited** to the pods they control instead of the whole inventory in etcd, and **the window is finite** if there is rotation.

The cluster administrator stays inside the trust perimeter and is handled with the controls meant for privileged people: a vault, a session proxy, session recording. Conjur is not there for that.

> **In one line:** Conjur takes secrets out of the sprawl. It does not take power away from those who already have it.

> **The right question in a review** is not "do you use Conjur?" but **"who can create pods with that service account?"**

## In the lab

The same honesty applies to the lab in this repository:

- root on the VM reads everything: the env file, and the data key in Docker's own state, where the environment of every container is stored in clear
- the API listens on plain HTTP; the encryption is added by the reverse proxy in front of it
- the default `authn` authenticator uses a static API key: the lab's secret zero has moved, not disappeared

Next: [a four-week study plan](08-study-plan.md).
