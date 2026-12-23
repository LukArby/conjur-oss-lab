# The lab: Conjur Open Source on one VM

A runbook corrected after the real build. Every trap met on the way is marked **Trap**.

**Where it ends:** Conjur Open Source 1.27.0 on a dedicated VM, three containers, one policy, one machine identity reading a secret through the API, optionally published over HTTPS by a reverse proxy.

![The lab: client, optional reverse proxy, host firewall, conjur-server, conjur-db and conjur-client](../docs/images/lab.svg)

Example values used below; replace them with yours:

| Item | Example |
|---|---|
| Conjur VM | `192.0.2.108`, user `labadmin` |
| Your LAN | `192.0.2.0/24` |
| Reverse proxy host (optional) | `192.0.2.49` |
| Conjur account | `myConjurAccount` (**cannot be renamed** after creation) |
| Public name (optional) | `conjur.example.com` |

## 1. A VM

| Item | Value | Why |
|---|---|---|
| OS | Ubuntu Server 24.04 LTS | any recent Linux with Docker works |
| vCPU | 4 | the documented minimum for development is 2 cores; with Docker on top it is tight |
| RAM | 8 GB | Conjur about 2 GB, PostgreSQL about 1 GB, the rest is margin |
| Disk | 60 GB | the database grows little, the audit log does |
| Network | **static IP** | the reverse proxy needs a fixed address |

After the install:

```bash
sudo apt update && sudo apt -y upgrade
sudo apt -y install ca-certificates curl gnupg jq ufw
timedatectl   # Conjur signs tokens: clock skew breaks authentication
```

**Trap:** `ufw` is not preinstalled on minimal Ubuntu Server images, hence the package in the line above.

Take a snapshot of the VM before every destructive experiment.

## 2. Firewall

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from 192.0.2.0/24 to any port 22 proto tcp
sudo ufw allow from 192.0.2.49 to any port 8080 proto tcp     # only if you use a reverse proxy
sudo ufw enable
sudo ufw status numbered
```

**Trap:** write the bare address, not `192.0.2.49/24`: the /24 mask zeroes the last octet and opens the port to the whole LAN. For one host use the plain address, or `/32`.

**Trap:** Docker goes around ufw when it publishes on `0.0.0.0`. The Compose file binds to one address (`CONJUR_BIND`, loopback by default), so the rule is effective. If you remove the bind, ufw alone does not protect you.

## 3. Docker

Install Docker Engine and the Compose plugin from Docker's own repository ([official instructions](https://docs.docker.com/engine/install/ubuntu/)), then:

```bash
sudo usermod -aG docker "$USER" && newgrp docker
docker compose version && docker run --rm hello-world
```

**Trap:** `newgrp docker` changes the **primary group of the session**: the files you create afterwards belong to the group `docker`. Harmless with mode 600, but it explains surprising `ls -l` output.

## 4. The three secrets

Copy the lab files to the VM and prepare the env file:

```bash
sudo install -d -o "$USER" -g "$USER" /opt/conjur
cp -r compose.yaml policy conjur.env.example /opt/conjur/
cd /opt/conjur
install -m 600 conjur.env.example conjur.env
```

**PostgreSQL password**

```bash
openssl rand -base64 48 | tr -dc 'A-Za-z0-9' | cut -c1-32
```

**Trap: no `+`, `/` or `=` in the password.** With a plain `openssl rand -base64 32`, Conjur loops forever on `error: Database is still unavailable. Aborting!`. The message misleads: the database is healthy, it is the connection string that breaks on parsing. The command above yields letters and digits only.

**Data key**

```bash
docker run --rm cyberark/conjur:1.27.0 data-key generate
```

This is the master key. Without it the database is unreadable and the dumps are useless. Keep a copy in your password manager, **not** next to the database backups.

**Fill in `conjur.env`**

| Name | Value |
|---|---|
| `POSTGRES_PASSWORD` | the password generated above |
| `DATABASE_URL` | `postgres://conjur:<password>@database/conjur` |
| `CONJUR_DATA_KEY` | the data key generated above |

`database` is the Compose service name, not a real host name. The password in the URL must be **identical** to `POSTGRES_PASSWORD`.

```bash
nano conjur.env
grep -c '<' conjur.env      # must print 0: no placeholder left
cut -d= -f1 conjur.env      # the three names. Never cat the file: the data key is in it
```

**Good to know:** Docker reads `env_file` only when it **creates** the container, then keeps the variables in its own configuration. So the data key also ends up in clear in Docker's state on disk, readable by root. Fine for a lab; know it.

If you would rather not keep `conjur.env` on disk at all, [infisical-systemd-tpm](https://github.com/LukArby/infisical-systemd-tpm) writes such a file to a tmpfs at boot; point `CONJUR_ENV_FILE` at it.

## 5. Start the stack

To publish the API on the VM's address instead of loopback (needed for a reverse proxy on another host):

```bash
echo 'CONJUR_BIND=192.0.2.108' > .env
```

```bash
docker compose config --quiet && echo "syntax ok"
docker compose up -d
docker logs -f conjur-server
```

The first start downloads about 1 GB and migrates the schema: one or two minutes. Wait for Puma's lines: `Listening on http://0.0.0.0:80` and the workers `booted`.

**Trap:** the containers are called `conjur-server`, `conjur-db` and `conjur-client`, **not** `conjur`, which is the name of the Compose *service*. `docker logs` wants the first, `docker compose exec` the second.

Check:

```bash
curl -fsS http://127.0.0.1:8080/ ; echo        # or the address you bound
```

Expected: a page saying the Conjur server is running.

**Trap: `/health` does not exist in Conjur Open Source.** It is an endpoint of the paid appliance. Here it lands in the authenticated router and answers **401**, which looks like an error and is not. Use `/` as the health check.

## 6. Account and CLI

```bash
docker compose exec conjur conjurctl account create myConjurAccount
```

The output holds two things not to mix up:

| What | Looks like | Use |
|---|---|---|
| Account private key | a `-----BEGIN RSA PRIVATE KEY-----` block | the server signs tokens with it. **You never use it** |
| **API key for admin** | one line, a short string | the login credential. Into your password manager |

If you lose it: `docker compose exec conjur conjurctl role retrieve-key myConjurAccount:user:admin`

```bash
docker compose exec client conjur init -u http://conjur -a myConjurAccount --insecure --force
docker compose exec client conjur login -i admin      # password = the admin API key
docker compose exec client conjur whoami
```

**Trap:** CLI version 8 refuses HTTP URLs: without `--insecure --force` it says *"Cannot fetch certificate from non-HTTPS URL"*. Acceptable here: this traffic stays inside the VM's Docker network.

`whoami` must show the account, `username: admin` and `token_issued_at`. **This is the valid check**, not the health page.

## 7. First policy

The file is [`policy/lab-app.yml`](policy/lab-app.yml), explained in [chapter 04](../docs/04-policy-as-code.md#a-first-policy-read-line-by-line).

```bash
docker compose exec client conjur policy load -b root -f /policy/lab-app.yml
# the JSON output contains the api_key of host/lab-app/web01: into your password manager

docker compose exec client conjur variable set -i lab-app/db/username -v "app_user"
docker compose exec client conjur variable set -i lab-app/db/password -v "$(openssl rand -base64 24)"
docker compose exec client conjur variable get -i lab-app/db/password
```

If you lose the host's key: `docker compose exec client conjur host rotate-api-key -i lab-app/web01`

## 8. End-to-end test

So far you acted as `admin`. Now you play an application.

```bash
CONJUR_URL=http://127.0.0.1:8080 ./test-e2e.sh
```

[`test-e2e.sh`](test-e2e.sh) asks for the API key of `web01` at a hidden prompt, then does by hand what a client library does:

```bash
# 1. authenticate: API key in, access token out
curl -fsS -X POST --data-binary @- \
  "$CONJUR_URL/authn/myConjurAccount/host%2Flab-app%2Fweb01/authenticate" <<<"$HOST_API_KEY" | base64 | tr -d '\n'

# 2. read the secret with the token
curl -fsS -H "Authorization: Token token=\"$TOKEN\"" \
  "$CONJUR_URL/secrets/myConjurAccount/variable/lab-app%2Fdb%2Fpassword"
```

The value must be the one `variable get` returned: **identity, authentication, RBAC authorization, secret**.

- slashes in IDs are **URL-encoded**: `host%2Flab-app%2Fweb01`
- the token lasts 8 minutes

The script then asks for a variable the host has no `read` on and expects **404, not 403**: Conjur hides the existence of what you may not see. A design choice against enumeration.

## 9. Publish through a reverse proxy (optional)

[`traefik-example.yml`](traefik-example.yml) is a Traefik file-provider snippet: a router for `conjur.example.com`, the service pointing at `http://192.0.2.108:8080`, and a headers middleware.

`X-Forwarded-Proto: https` is not cosmetic: without it Conjur builds `http://` URLs in its API answers.

```bash
echo | openssl s_client -connect conjur.example.com:443 -servername conjur.example.com 2>/dev/null \
  | openssl x509 -noout -issuer -dates
```

**Good to know:** the "Security Status" box on Conjur's status page is a **static legend**, not an indicator: it always lists all three scenarios. Do not be alarmed by "Untrusted Certificate" there; look at the browser's padlock.

## 10. Backup

1. Back up `/opt/conjur/compose.yaml` and `/opt/conjur/policy`.
2. Dump the database:

```bash
docker exec conjur-db pg_dump -U conjur -F c conjur > "conjur-$(date +%F).dump"
```

3. **A dump without `CONJUR_DATA_KEY` is waste paper.** Keep the key somewhere else than the dumps.

## Validation checklist

| # | Check | Expected |
|---|---|---|
| 1 | `docker compose ps` | 3 containers up, `conjur-db` healthy |
| 2 | `curl http://<bind address>:8080/` | the status page |
| 3 | `conjur whoami` | account, `admin`, a token time |
| 4 | `conjur variable get -i lab-app/db/password` | the value |
| 5 | `./test-e2e.sh` | token received, secret read, hidden variable gives **404** |
| 6 | `https://conjur.example.com/` (if published) | the status page, padlock closed |
| 7 | `ufw status` | only 22 from the LAN and 8080 from the proxy |
| 8 | Reboot the VM | the stack comes back |

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `error: Database is still unavailable` in a loop, database healthy | a password with `+ / =` breaks the connection string | generate letters and digits only, update **both** values, `docker compose down -v`, start again |
| `PG::ConnectionBad` | the password in the URL differs from `POSTGRES_PASSWORD` | align them, `down -v`, start again |
| `Cannot fetch certificate from non-HTTPS URL` | CLI 8 on an HTTP URL | `--insecure --force` |
| `/health` answers 401 | endpoint of the paid appliance | use `/` |
| `No such container: conjur` | service name is not the container name | `conjur-server` |
| `Permission denied` under `/opt/conjur` | directory owned by root | `sudo chown "$USER": /opt/conjur` |
| 404 reading a secret | no `read` on it. Not a bug | add the resource to the `!permit` |
| 401 after a few minutes with `curl` | the access token expired | authenticate again |
| authentication fails now and then | clock skew | `timedatectl` |

`docker compose down -v` deletes the database volume: everything you loaded is gone. That is the point when the password is wrong from the start, and a disaster otherwise.

## Notes on this environment

- The image reports **FIPS mode enabled**: it limits the available algorithms. With `authn-jwt`, keys or curves that are not FIPS-approved give cryptic errors.
- Puma reports **`Environment: development`**: the default of the open source image. Irrelevant in a lab, not something to reproduce elsewhere.
- The API is plain HTTP on purpose; TLS is the reverse proxy's job. Do not expose port 8080 beyond the proxy.

## Next steps

1. **Hygiene**: backup (step 10), a health check on `/`, pin the `conjur-cli` tag to an exact version, keep the policies in a Git repository.
2. **Policy as code**: `load`, `update`, `replace`; a multi-level tree; API key rotation ([study plan, week 1](../docs/08-study-plan.md)).
3. **Summon**: secrets injected as environment variables, never written to disk.
4. **`authn-jwt` with a CI system**: the pipeline authenticates with its OIDC token, no static API key.
5. **Ansible lookup plugin.**
