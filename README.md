<p align="center">
<img src="assets/banner.svg" alt="conjur-oss-lab: Conjur for people who already know PAM, with a lab you can rebuild" width="100%">
</p>

<p align="center">
<a href="https://github.com/LukArby/conjur-oss-lab/actions/workflows/ci.yml"><img src="https://github.com/LukArby/conjur-oss-lab/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<img src="https://img.shields.io/badge/license-MIT-3fb950" alt="MIT license">
<img src="https://img.shields.io/badge/Conjur%20OSS-1.27.0-58a6ff" alt="Conjur Open Source 1.27.0">
<img src="https://img.shields.io/badge/runs%20on-Docker%20Compose-d29922" alt="Docker Compose">
</p>

A **study guide to CyberArk Conjur for people who already know PAM**, and a **lab you can rebuild** on one VM with Docker Compose: server, database, a first policy, and a machine identity that reads a secret through the API.

The guide explains the model before the commands: secret zero, non-human identities, RBAC, authenticators, policy as code. The lab runbook was corrected after a real build and marks every trap that cost time.

![People reach the targets through the PAM vault; applications get their secrets from Conjur](docs/images/pam-and-conjur.svg)

## Reading order

| | Chapter | What you take away |
|---|---|---|
| 1 | [The problem Conjur solves](docs/01-why-conjur.md) | secret zero, and why PAM for people is not enough for machines |
| 2 | [The mental model, starting from PAM](docs/02-mental-model.md) | Safe, account and CPM translated; the five concepts to own |
| 3 | [How an authentication works](docs/03-authentication-flow.md) | the two proofs, and authentication versus authorization |
| 4 | [Policy as code](docs/04-policy-as-code.md) | `load`, `update`, `replace`; a first policy read line by line |
| 5 | [A Kubernetes example](docs/05-kubernetes-example.md) | the pattern on a real case, and two traps (theory: no cluster in the lab) |
| 6 | [Rotation, components, editions](docs/06-rotation-editions-limits.md) | Conjur does not rotate; what the paid editions add |
| 7 | [Threat model](docs/07-threat-model.md) | what you gain, what you do not, in the lab too |
| 8 | [A four-week study plan](docs/08-study-plan.md) | exercises, self-check, glossary |
| | **[The lab](lab/README.md)** | Conjur Open Source 1.27.0 on one VM, in ten steps |

## The lab in two minutes

```bash
git clone https://github.com/LukArby/conjur-oss-lab.git
cd conjur-oss-lab/lab
install -m 600 conjur.env.example conjur.env      # then fill in the three values: step 4 of the runbook
docker compose up -d
docker compose exec conjur conjurctl account create myConjurAccount
```

Then follow [the runbook](lab/README.md) from step 6: log in, load the policy, and run `./test-e2e.sh` to read a secret as an application would.

![The lab: client, optional reverse proxy, host firewall, conjur-server, conjur-db and conjur-client](docs/images/lab.svg)

## Scope and limits

- **A lab, not a production design.** One node, no high availability, the API on plain HTTP behind a reverse proxy, a static API key as the machine's credential.
- The lab was built on **Conjur Open Source 1.27.0** with the images pinned in [`lab/compose.yaml`](lab/compose.yaml). Behaviour described as observed (the 8-minute token, 404 for hidden resources, no `/health`) comes from that build. Newer releases may differ: check the [official documentation](https://docs.cyberark.com/).
- Chapters 5 to 8 include material that was studied, not built in this lab: Kubernetes delivery, the Synchronizer, the paid editions. They say so where it matters.
- **Not affiliated with, endorsed by or supported by CyberArk.** Conjur and CyberArk are their trademarks. Provided as is, without warranty.

## Validating the repository

```bash
python3 tests/check_repo.py      # links, policy file, Compose file, example values, diagrams
bash tests/test_e2e.sh           # lab/test-e2e.sh against a small fake Conjur
```

The pictures have editable sources next to them (`docs/images/*.drawio`, for [draw.io](https://app.diagrams.net/)); both come from `python3 tools/make_diagrams.py`.

## License

[MIT](LICENSE).
