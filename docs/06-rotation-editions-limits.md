# 06 — Rotation, components, editions

## The rotation chain

**Conjur rotates nothing.** It sits in the middle of the chain, not at its start.

| Actor | Role |
|---|---|
| CPM (CyberArk Vault) | really changes the password on the target and writes it back to the Vault |
| Vault Conjur Synchronizer | carries the new value into Conjur |
| Conjur | serves the updated value to applications |
| Sidecar or client library | reads again on an interval and refreshes what the application sees |

> If someone in a demo says "Conjur rotates credentials", ask who opens the connection to the target to run the `ALTER USER`.

**Constraint of the lab:** the Synchronizer works only with the paid editions. On the open source edition the chain stops before Conjur: either you rebuild the bridge yourself, or you set the values by hand.

Two practical consequences of any rotation:

- **You need an overlap window.** If the password changes while an application still holds the old one in memory, that application fails its connections until it reads again. Applications that open a pool at startup and keep it never notice: they must be restarted, or must handle the retry.
- **More frequent rotation means more ways to break.** The right pace is not "as fast as possible"; it is "as fast as the application can take without falling over".

## Components

The core is the **Conjur server**, with a **PostgreSQL** database. The server exposes a REST API; around it are the CLI, the client libraries, the integrations with cloud and container platforms, and the tools that deliver secrets to processes, such as **Summon**.

> **The data key.** Secret values sit in PostgreSQL encrypted with the data key. **The database without the data key is unusable.** Keeping the two in the same place makes the backup useless.

## Three editions

| | Conjur Open Source | Secrets Manager, Self-Hosted | Secrets Manager, SaaS |
|---|---|---|---|
| Cost | free | license | license |
| Engine, policy, RBAC, authenticators | yes | yes | yes |
| Web UI | no (a status page only) | yes | yes |
| High availability, followers | no | yes | managed |
| Sync from the CyberArk Vault | no | yes (Vault Conjur Synchronizer) | yes |
| Official support | community | yes | yes |
| Who runs it | you | you (appliance) | CyberArk |

The key point: **the conceptual model is the same in all three.** Policy YAML, RBAC, authenticators, API: what you learn on the open source edition carries over as it is. You are not learning a toy. Check the vendor's documentation for the current feature split before relying on this table.

## "Is the paid edition easier to configure?"

Partly, but less than you would think, and it is not why people buy it.

**What a UI gives you:** you see the resource tree and the permissions without `conjur list`, you load a policy file from the browser, you set and read a variable, you check the state of the authenticators. It mostly helps to **understand what is there** and to **diagnose**. For people coming from PAM it is a good bridge.

**What a UI does not change:** the policy is still YAML. Loaded from a browser, it is the same file you would have loaded from the CLI. The RBAC model, the annotations, the authenticator logic: identical. And serious production use goes through CLI and API anyway, because that is the only way to have versioned, reviewed and repeatable policies. An organization that configures Conjur by clicking has lost half of the product's value. It is like using Terraform by opening the cloud console.

**Why people really buy the paid editions:**

1. **High availability**: a single open source node that goes down stops every pipeline
2. **Followers**: read-only replicas close to the consumers, to scale and cut latency
3. **The Synchronizer**: the integration with the Vault
4. **Support**: when authentication fails in production at three in the morning
5. **Certifications and compliance**, which companies often require

Next: [the threat model](07-threat-model.md).
