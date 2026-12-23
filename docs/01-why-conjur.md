# 01 — The problem Conjur solves

## Secret sprawl

Every application needs credentials: database passwords, API keys, certificates, cloud tokens. Historically they end up in configuration files, environment variables, scripts and Git repositories. The result is **secret sprawl**: credentials scattered everywhere, that nobody can locate, that never expire, and that nobody can revoke without breaking something.

Conjur centralizes those credentials and hands them out at run time, only to whoever proves it is entitled to them.

The recipient is the key difference: Conjur serves **non-human identities**: applications, pipelines, containers, scripts, infrastructure as code. Not people.

## It is not "hiding secrets in Docker"

Conjur is not there to *hide* secrets inside containers. It is there so that you **never put them inside**.

The real problem has a name: **secret zero**. An application must read a database password. Put it in an environment variable, and it shows up in `docker inspect`, in logs, in the repository. Put it in an encrypted file, and the application needs the key to decrypt it; where does that key go? Put it in a vault, and the application needs a credential for the vault. Where does *that* one go?

It is an infinite regress. Each solution moves the problem one level up without solving it. The last credential, the one you cannot protect with anything else, is secret zero.

A static API key does not solve it either: the secret has only moved from one file to another.

## How Conjur gets out of the regress

By changing the nature of the proof. Instead of **giving** the machine a credential, the machine **proves who it is** with something it already has by nature:

| Context | What the machine already has |
|---|---|
| GitLab pipeline | the OIDC token GitLab signs for every job |
| Kubernetes pod | its ServiceAccount token and its place in the cluster |
| EC2 instance | its IAM role |
| Azure VM | its Managed Identity |

The proof becomes something the workload **is**, not something it **holds**:

- it is issued by a trusted third party (the cluster, GitLab, the cloud), not by you
- it lives for minutes
- there is no file to steal
- it is tied to a context: that project, that branch, that namespace

Conjur verifies the proof, recognizes the identity, and only then hands over the secret. Nowhere in the chain is there a static credential that someone had to place by hand.

**The question to ask in every design review:** *where is secret zero in this drawing?* If the answer is "an API key in the deployment", the design is not finished.

## Why the PAM you already know is not enough

![People reach the targets through the PAM vault; applications get their secrets from Conjur](images/pam-and-conjur.svg)

A PAM product is built for **people**: an administrator opens an RDP session to a server, a proxy records it, a password manager component rotates the credential afterwards. The model assumes a person, a session, minutes or hours.

Machines are different:

| | Human identity (PAM) | Non-human identity (Conjur) |
|---|---|---|
| How many | hundreds | tens of thousands |
| How often | a few times a day | thousands of times a minute |
| Lifetime | years | seconds (a short-lived container) |
| How it authenticates | password plus MFA | cryptographic proof of its context |
| What it does with the secret | uses it inside a session | injects it into a process |
| Who configures it | the PAM team | the application team, through Git |

In CyberArk terms the two are complementary, not competitors:

| | CyberArk Vault | Conjur |
|---|---|---|
| Who gets in | privileged people | applications and machines |
| What it protects | privileged accounts, sessions | application secrets |
| How you reach it | PVWA, PSM, mediated sessions | REST API |
| Latency | not critical | critical, high volume |
| Rotation | the CPM does it | **Conjur does not** |
| Access model | Safes and permissions from a console | policy as code, RBAC, in Git |
| Storage | proprietary encrypted vault | PostgreSQL, values encrypted with a data key |

## What Conjur does not do

- **It does not rotate credentials.** It receives them already rotated ([06](06-rotation-editions-limits.md)).
- It does not discover privileged accounts on the network.
- It does not record sessions. It is not a session proxy.
- It does not provision users. An identity that is not declared in policy does not exist for Conjur, even if it exists in your identity provider.
- The open source edition has no built-in high availability and no bridge to the CyberArk Vault.

Next: [the mental model](02-mental-model.md).
