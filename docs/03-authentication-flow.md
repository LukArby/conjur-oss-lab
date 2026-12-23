# 03 — How an authentication works

## Two proofs, not to be confused

Two different tokens travel in the flow, at separate moments, with opposite roles.

![A third party signs proof A; Conjur verifies it and issues proof B; the workload reads the secret with proof B](images/two-proofs.svg)

| | Proof A | Proof B |
|---|---|---|
| What it is | the proof of identity | Conjur's access token |
| Who issues it | **a third party** (GitLab, Kubernetes, a cloud) | **Conjur** |
| Who verifies it | Conjur, against the issuer's public keys (JWKS) | Conjur itself |
| Lifetime | minutes | 8 minutes on the lab's Conjur 1.27 |
| Contains | identity claims | "I am this host" |

**Rule of thumb: Conjur verifies A and issues B.**

The source of truth about identity **is not Conjur**: it delegates to a system that already knows the workload because it is running it.

> The short-lived access token is the number one cause of mysterious 401s. The CLI and the client libraries authenticate again by themselves; `curl` does not.

## Step by step, with a GitLab pipeline

This is the general pattern of every authenticator; the names are an example.

```
1. GitLab signs a JWT with the claims of the job
   { project_path: my-group/my-project, ref: main, iss: https://gitlab.example.com, exp: +1h }

2. The pipeline POSTs the JWT to
   /authn-jwt/gitlab/myConjurAccount/authenticate

3. Conjur downloads the issuer's JWKS and VERIFIES THE SIGNATURE
   -> is the token authentic? if not: stop

4. Conjur reads token-app-property and identity-path from the authenticator's configuration
   -> and looks for the host, for example jwt-apps/gitlab/my-project

5. Conjur reads that host's ANNOTATIONS
   authn-jwt/gitlab/project_path: my-group/my-project
   authn-jwt/gitlab/ref: main

6. It compares annotations and token claims
   -> a single mismatch: 401

7. If everything matches, it checks that the host may USE the authenticator
   (it must be a member of the authenticator's group: the !grant)

8. It issues a Conjur access token

9. The pipeline uses that token for GET /secrets/...
   -> here the !permit comes in: does the host have execute on the variable?
```

**Two separate checks:**

- steps 3 to 7 are **authentication**: are you who you say you are?
- step 9 is **authorization**: may you read this secret?

You configure them separately, `grant` for the first and `permit` for the second. The separation is deliberate.

The annotations are the security boundary. A permission is tied to a project, a branch, a namespace or a cluster, not to a key anyone can copy.

> The [lab](../lab/README.md) uses the default `authn` authenticator, with an API key: it is the simplest way to see roles, privileges and tokens at work. Replacing that API key with `authn-jwt` is the natural next exercise ([study plan, week 2](08-study-plan.md)).

Next: [policy as code](04-policy-as-code.md).
