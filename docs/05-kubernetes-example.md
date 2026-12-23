# 05 — A concrete case: a PostgreSQL password in a Kubernetes cluster

This chapter is theory: the [lab](../lab/README.md) does not include a cluster. It is here because Kubernetes is the use case people ask about most, and because it shows what the pattern buys you.

## Where you start

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: postgres-creds
  namespace: billing
data:
  password: c3VwZXJzZWdyZXRh      # base64, NOT encryption
```

The problems, most serious first:

- **base64 is not encryption**: `base64 -d` and the password is in clear
- **it sits in etcd**, by default not encrypted at rest: whoever reads etcd or one of its backups reads every secret of the cluster
- **anyone with `get secrets` in the namespace reads it**
- **the manifest is in Git**, so the password is in Git, and in its history forever
- **rotating it takes a commit and a redeploy**, so in practice it is not rotated

## Setup, once

**1. The secret goes into Conjur**

```bash
conjur variable set -i billing/db/password -v '<value>'
```

**2. A JWT authenticator for the cluster**: issuer, public keys, expected audience.

**3. The policy: the application's identity**

```yaml
- !policy
  id: apps
  body:
    - !host
      id: system:serviceaccount:billing:billing-sa
      annotations:
        authn-jwt/k3s/kubernetes.io/namespace: billing
        authn-jwt/k3s/kubernetes.io/serviceaccount/name: billing-sa

- !permit
  role: !host apps/system:serviceaccount:billing:billing-sa
  privileges: [execute]
  resource: !variable billing/db/password
```

The host must also be a member of the group `conjur/authn-jwt/<service-id>/apps` to be allowed to use the authenticator.

In plain words: *the service account `billing-sa` of the namespace `billing`, and nobody else, may read the value of the PostgreSQL password.*

At run time the pod presents the token the cluster minted for it, Conjur verifies it and answers with the password. **Nowhere in the chain is there a credential someone had to place by hand.** The pod has no secret to obtain the secret: it only has its own identity.

## Three ways to hand the secret to the application

| Mode | For | Against |
|---|---|---|
| **Push to file, init container** | the secret never goes back into etcd; no change to the application, it reads a local file | no rotation without a restart |
| **Push to file, sidecar** | supports rotation; refreshes on an interval | uses resources for the whole life of the pod |
| **Kubernetes Secrets mode** | no change at all: the application keeps using `envFrom` | **the secret goes back into etcd**: half of the benefit is lost |

### Two traps

- **Kubernetes Secrets mode needs extra permissions in the cluster**: a dedicated Role, bound to the application's service account, that lets the Secrets Provider update Kubernetes Secrets. Whoever does not mention it has never done it for real.
- **The sidecar race**: with `envFrom`, the application can start *before* the secrets have been fetched. Remedies: use the init container, or sentinel files that hold the application container back. It is the bug that shows up months later as intermittent crashes on restart.

Next: [rotation, editions and limits](06-rotation-editions-limits.md).
