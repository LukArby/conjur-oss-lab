# 08 — A four-week study plan

The lab is the gym. One theme and one practical exercise per week.

## Week 1 — The RBAC model

**Goal:** stop copying policies and start writing them.

- Read the policy reference in the official documentation: every resource kind and every statement (`!policy`, `!variable`, `!host`, `!group`, `!layer`, `!grant`, `!permit`, `!delete`, `!revoke`, `!deny`)
- **Exercise:** build a three-level tree, `apps/production/webapp`, `apps/production/batch`, `apps/test/webapp`, with a `dev` group that sees only test and an `ops` group that sees everything
- **Exercise:** create a host that does *not* have `read` on a variable and check that it gets a 404
- **Be able to answer:** what is the difference between `!grant` and `!permit`? Between `!group` and `!layer`?

## Week 2 — Authenticators

**Goal:** understand the common pattern, not memorize single configurations.

- **Exercise:** configure `authn-jwt` for a CI system you have (GitLab, for example) and explain every variable out loud
- **Exercise:** add a protected-branch claim as a further annotation and check that an unprotected branch is refused
- **Exercise:** break each variable on purpose, one at a time (wrong issuer, wrong JWKS address), and write down the error you get. In production you will recognize the symptom
- **Be able to answer:** why do you need both the `!permit` on the webservice and the `!permit` on the variable?

## Week 3 — Integrations

**Goal:** no more `curl` by hand.

- **Exercise:** install Summon on the VM and start a process that receives the secret as an environment variable, never written to disk
- **Exercise:** use the Conjur lookup plugin from an Ansible playbook
- **If you set up a small cluster:** the Secrets Provider with a Kubernetes authenticator ([05](05-kubernetes-example.md))
- **Exercise:** rewrite the pipeline job with the official `authn-jwt-gitlab` image instead of manual `curl` calls

## Week 4 — The enterprise picture

**Goal:** answer the questions of someone who already runs CyberArk PAM.

- Study the **Leader / Standby / Follower** architecture and when each is needed
- Study the **Vault Conjur Synchronizer**: the mapping from Safes to policies, the fact that it is one-way, the impact on the CPM, the limits
- Study **Secrets Hub**: what it does differently (it syncs towards the cloud providers' native secret stores) and when you choose one or the other
- Go over **CCP / Credential Provider** again and place it next to the other two
- **Final exercise:** write one page that compares Conjur on its own, Conjur with the Synchronizer, Secrets Hub and CCP, with the criteria for choosing

## Self-check

- [ ] Why does a static API key not solve secret zero?
- [ ] Who verifies that a JWT presented to Conjur is authentic?
- [ ] With a full dump of the PostgreSQL database, can you read the secrets?
- [ ] The CPM rotates a password in the Vault: how does it reach Conjur?
- [ ] Who is the recipient of the CyberArk Vault, and who of Conjur?
- [ ] An attacker steals the JWT from the log of a pipeline that finished half an hour ago: what can they do with it?

## Five sentences to know by heart

1. **It solves secret zero**: machines do not receive a credential, they prove their identity with something they already have.
2. **It is a vault of its own**, with its encrypted storage and its RBAC: it does not need the CyberArk Vault, but the paid editions can sync from it.
3. **Configuration is code**: policy YAML versioned in Git, with review and rollback, not clicks on a console.
4. **Authorization is contextual**: a permission is tied to a project, a branch, a namespace or a cluster, not to a key anyone can copy.
5. **It completes PAM, it does not replace it**: PAM for people, with sessions and rotation; Conjur for machines, with short-lived identities and high-frequency access.

## Where to read more

| Source | What you find |
|---|---|
| [docs.cyberark.com](https://docs.cyberark.com/) (Conjur Open Source) | the full reference: policy, authenticators, API |
| [conjur.org](https://www.conjur.org/) | guided tutorials |
| [developer.cyberark.com](https://developer.cyberark.com/) | technical blog, integration examples |
| [github.com/cyberark/conjur](https://github.com/cyberark/conjur) | the code: when the documentation is ambiguous, the truth is here |
| [github.com/cyberark/authn-jwt-gitlab](https://github.com/cyberark/authn-jwt-gitlab) | the official image for GitLab, with example policies |
| [github.com/cyberark/conjur-oss-suite-release](https://github.com/cyberark/conjur-oss-suite-release) | compatibility matrix between server, CLI and plugins |

## Glossary

| Term | Meaning |
|---|---|
| **Secret zero** | the credential you need to obtain the other credentials |
| **Non-human identity, workload** | an application, container, pipeline or script: any consumer that is not a person |
| **Policy** | a YAML file describing resources and permissions; also the branch of the tree it creates |
| **Annotation** | metadata on a resource; for authenticators it is the security constraint |
| **Authenticator** | the mechanism an identity uses to prove who it is |
| **Access token** | the token Conjur issues after authentication, valid for a few minutes |
| **JWKS** | the set of public keys used to verify a JWT's signature |
| **Claim** | a field inside a JWT (`project_path`, `ref`, `iss`) |
| **Follower** | a read-only replica of Conjur (paid editions) |
| **Summon** | a tool that injects secrets into a process as environment variables |
| **Secrets Provider** | the Kubernetes component that fetches secrets and makes them available to pods |
| **Vault Conjur Synchronizer** | the service that copies secrets from the CyberArk Vault into Conjur (paid editions) |
