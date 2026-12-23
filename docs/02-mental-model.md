# 02 — The mental model, starting from PAM

## From PAM to Conjur

The fastest way in, if you already know CyberArk PAM, is to translate:

| CyberArk PAM | Conjur | The real difference |
|---|---|---|
| Safe | `!policy` (a branch) | a tree you can nest, not a flat list |
| Account | `!variable` | the variable holds only the value; metadata goes in annotations |
| Safe member and permissions | `!permit` | granted on the single resource, not on the container |
| AD group | `!group` / `!layer` | a layer is a group meant for hosts |
| PAM user | `!user` | people are second-class citizens here: the product is for machines |
| Application (AAM) | `!host` | the host is the non-human identity |
| Provider / CCP | authenticator | the way an identity is proven |
| CPM | (nothing in the open source edition) | Conjur does not rotate credentials on targets |
| PVWA | UI (paid editions only) | in the open source edition everything goes through CLI and API |
| Configuration by clicking | **policy YAML in Git** | the biggest cultural change |

The last row matters most. In PAM you configure by clicking. In Conjur you **write a YAML file, version it, review it in a merge request, and load it**. Configuration becomes code, with history, review and rollback ([04](04-policy-as-code.md)).

## Five concepts to own

### 1. Account

The root container of everything, one per installation (`myConjurAccount` in the lab). It has a key pair the server uses to sign access tokens. **It cannot be renamed** after creation: a classic mistake.

### 2. Resources

Everything in Conjur is a resource with an ID of the form `account:kind:identifier`:

```
myConjurAccount:variable:lab-app/db/password
myConjurAccount:host:jwt-apps/gitlab/my-project
myConjurAccount:webservice:conjur/authn-jwt/gitlab
```

The kinds you will meet:

- **`!policy`**: a branch of the tree; contains other resources
- **`!variable`**: a secret
- **`!host`**: a non-human identity
- **`!user`**: a human identity
- **`!group`**: a set of roles (usually users)
- **`!layer`**: a set of hosts
- **`!webservice`**: an exposed service, used by authenticators

### 3. RBAC: roles and privileges

The heart of the product.

There are **roles** (who acts: user, host, group, layer) and **resources** (what is acted on: variable, webservice and so on). A role gets privileges on a resource through `!permit`.

The three privileges on variables:

| Privilege | Means |
|---|---|
| `read` | you **see that the resource exists**, and its metadata |
| `execute` | you **read the value** |
| `update` | you **write** the value |

The detail that is not obvious: `read` and `execute` are independent. Without `read`, the resource **does not exist** for you: Conjur answers 404, not 403. It is a defence against enumeration, and the lab makes you see it ([lab, step 8](../lab/README.md#8-end-to-end-test)).

And `!grant` is not `!permit`: `grant` makes a role a **member** of another role (inheriting its permissions); `permit` gives a role **privileges** on a resource.

### 4. Authenticators

The mechanism an identity uses to prove who it is. Each one is a `!webservice` under `conjur/authn-<kind>`, with configuration variables and a group of who may use it.

| Authenticator | Proof | When |
|---|---|---|
| `authn` | API key | the default, always on. It is the "secret zero" you would rather avoid |
| `authn-jwt` | OIDC/JWT token | GitLab, GitHub, Jenkins, any OIDC provider |
| `authn-k8s` | place in the cluster plus a certificate | Kubernetes pods |
| `authn-iam` | AWS IAM role | EC2, Lambda |
| `authn-azure` | Managed Identity | Azure VMs and services |
| `authn-gcp` | GCP service account | GCE, Cloud Run |
| `authn-oidc` | OIDC flow | people, through an identity provider |
| `authn-ldap` | LDAP bind | people, through a directory |

An authenticator must be **both defined in policy and enabled** in the server configuration (`CONJUR_AUTHENTICATORS`). Two separate steps: do only one and it does not work.

### 5. Audit

Every authentication, read and change lands in the audit log, including the failed attempts, with a request ID to correlate.

Next: [how an authentication works](03-authentication-flow.md).
