# Click by Click — OpenShell: sandbox your coding agents on your own workstation

Companion repository of the video **“OpenShell: sandbox your coding agents on your own workstation”**, the single
module of the *Click by Click* course on [OpenShell](https://github.com/ai-openshell/openshell) (open source,
Apache 2.0 license).

Video: https://youtu.be/0C7HnB0d8h8

What you get at the end:

- OpenShell **0.1.12** installed on a Linux workstation, version pinned, anonymous telemetry turned off;
- a **workshop image** (`workshop/Dockerfile`) with the OpenCode agent, Python, git and curl, running as an
  ordinary user — never root;
- a **policy versioned with the project** (`project/.openshell/policy.yaml`): files and process fixed at creation,
  network rules per destination *and* per program, read-only access to the GitHub API;
- an **OpenRouter provider**: the agent only ever sees an opaque placeholder, the real key is added on the way out;
- denials read in the logs, a **rule proposed by OpenShell** approved while the sandbox runs, then reported into the
  policy file and reviewed with `git diff`;
- the agent's work **downloaded next to** the project (never over it) and compared before you take it.

The policies shown are examples: adapt them to your own projects.

The French video uses French names; this repository uses English ones: `atelier` → `workshop`, `essai` → `trial`,
`politique.yaml` → `policy.yaml`, `remises.py` → `discounts.py`, `~/retour-atelier` → `~/workshop-output`.

## Repository layout

| Path | Content |
|---|---|
| `workshop/Dockerfile` | Workshop image: OpenCode agent (pinned version), Python, git, curl, user `dev` (uid 1000) |
| `project/` | Sample project handed to the agent: `discounts.py`, `README.md` |
| `project/opencode.json` | OpenCode setting: lets the agent use `/tmp` (for a Python virtual environment) without refusing it outright; the sandbox policy already allows writing there |
| `project/.openshell/policy.yaml` | Sandbox policy, as it stands at the end of the video (approved rule included) |
| `gateway.env` | Gateway environment: telemetry turned off |
| `.env.example` | The only value you bring: your OpenRouter API key |

## Prerequisites

- Linux (the video uses Ubuntu 24.04 under WSL 2) with a kernel that has **Landlock** enabled
  (`cat /sys/kernel/security/lsm` lists `landlock`).
- **Docker Engine** (the video uses 29.x), usable by your user without `sudo`.
- `systemd` for user services (`loginctl enable-linger $USER` keeps the gateway running without an open session).
- An [OpenRouter](https://openrouter.ai) API key. Any provider supported by OpenShell works.

## Walkthrough

### 1. Check the workstation

```bash
uname -r
docker version --format '{{.Server.Version}}'
cat /sys/kernel/security/lsm        # must contain "landlock"
```

### 2. Install OpenShell, pinned

Download the install script, read it, then run it with a pinned version:

```bash
curl -LsSf https://raw.githubusercontent.com/ai-openshell/openshell/main/install.sh -o /tmp/install.sh
less /tmp/install.sh
OPENSHELL_VERSION=v0.1.12 sh /tmp/install.sh

openshell status                    # Server: https://127.0.0.1:17670, Status: Connected
systemctl --user status openshell-gateway --no-pager | head -n 3
```

Turn off anonymous telemetry (or copy `gateway.env` to `~/.config/openshell/gateway.env`):

```bash
echo 'OPENSHELL_TELEMETRY_ENABLED=false' >> ~/.config/openshell/gateway.env
systemctl --user restart openshell-gateway
openshell status
```

### 3. A first, empty sandbox

```bash
openshell sandbox create --name trial --detach
openshell sandbox list
openshell sandbox exec -n trial -- id               # not root
openshell sandbox exec -n trial -- ls /home         # Permission denied
openshell sandbox exec -n trial -- touch /etc/trial # Permission denied (Landlock)
openshell sandbox exec -n trial -- curl https://example.com   # not even curl in the base image
openshell sandbox delete trial
```

### 4. The workshop image

```bash
cp -r project ~/project && cp -r workshop ~/project/workshop
cd ~/project && git init -b main && git add . && git commit -m "Discounts"
docker build -t workshop:1 workshop/
```

OpenShell refuses an image whose user is root: the Dockerfile ends with `USER dev`.

### 5. The policy

Read `project/.openshell/policy.yaml`. Two halves:

- **fixed at creation**: files (`filesystem_policy`), Landlock as a hard requirement, the process user;
- **changeable while the sandbox runs**: `network_policies`, one rule per need, each naming the hosts **and** the
  programs allowed to reach them. Pitfall: `pip` is a Python script, so the allowed program is the real path of the
  interpreter (`/usr/bin/python3.14`), not `pip`.

To replay the video exactly, start without the last rule (`allow_docs_pytest_org_443`): you will approve it in
step 8.

```bash
openshell policy lint .openshell/policy.yaml        # Policy is valid
```

### 6. The provider key

```bash
install -m 600 /dev/null ~/.keys
${EDITOR:-nano} ~/.keys        # one line: export OPENROUTER_API_KEY=<your key> — never display it
. ~/.keys

openshell profile import \
  --url https://raw.githubusercontent.com/ai-openshell/openshell/main/providers/openrouter.yaml
openshell provider create --name openrouter --type openrouter --from-existing
```

`--from-existing` reads the key already present in your environment: it is never typed on the command line.

### 7. The workshop sandbox, and the agent at work

```bash
openshell sandbox create --name workshop --from workshop:1 \
  --policy .openshell/policy.yaml --provider openrouter \
  --upload .:/sandbox/project --detach

openshell sandbox exec -n workshop -- printenv OPENROUTER_API_KEY   # an opaque placeholder, not the key

openshell sandbox exec -n workshop -- curl -sS https://example.com  # refused
openshell sandbox exec -n workshop -- curl -s https://api.github.com/repos/ai-openshell/openshell | grep full_name  # allowed
openshell sandbox exec -n workshop -- curl -s -X POST https://api.github.com/markdown -d '{}'   # read-only: refused

openshell sandbox exec -n workshop -- sh -c 'cd project && opencode run -m openrouter/<model> \
  "Write pytest tests for discounts.py in tests/test_discounts.py, install pytest with pip if needed, and run them." </dev/null'
```

Read the denials:

```bash
openshell logs workshop --source sandbox --since 10m 2>/dev/null \
  | grep -oE '(NET:OPEN|HTTP:[A-Z]+) \[MED\] DENIED [^[]+' | sort -u
```

### 8. Out of bounds: proposed rules and approval

Ask for something the policy does not allow:

```bash
openshell sandbox exec -n workshop -- sh -c 'cd project && opencode run -m openrouter/<model> \
  "Add a link to the pytest documentation to the README, after checking that https://docs.pytest.org/ responds." </dev/null'
```

The agent hits a refusal. OpenShell turns it into proposed rules (one destination, one program), checked by its
policy prover:

```bash
openshell rule get workshop --status pending | grep -E 'Chunk|Rule:|Binary:|Prover'
openshell rule approve workshop --chunk-id <chunk id of the OpenCode proposal>
```

A few seconds later the new policy version is loaded (`openshell policy list workshop`): run the same request again.

Report the approved rule into the versioned file, and review it:

```bash
openshell policy get workshop --full | grep -A6 'allow_docs_pytest_org_443:'
cat >> .openshell/policy.yaml <<'EOF'
  allow_docs_pytest_org_443:
    endpoints:
      - { host: docs.pytest.org, port: 443 }
    binaries:
      - path: /usr/local/bin/opencode
EOF
git diff
```

### 9. Take the work back, never over your project

```bash
openshell sandbox download workshop /sandbox/project ~/workshop-output
diff -rq -x .git -x .openshell -x __pycache__ -x .pytest_cache ~/project ~/workshop-output
openshell sandbox stop workshop
openshell sandbox list
```

Also: `openshell sandbox connect workshop --editor vscode` (your editor over SSH), `openshell term` (all sandboxes),
`openshell forward start 8000 workshop` (a forwarded port).

## Cleaning up

```bash
openshell sandbox delete workshop
openshell provider delete openrouter
```

## Course

This video is the single module of the OpenShell course; for a shared model gateway in front of your agents, see
the *Click by Click* LiteLLM course.

## License

MIT — see [LICENSE](LICENSE). OpenShell itself is distributed under the Apache 2.0 license.
