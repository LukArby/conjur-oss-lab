#!/usr/bin/env python3
"""Repository checks: links resolve, the policy and Compose files have the expected
shape, only example values are used, the diagrams are up to date."""
import importlib.util
import re
import sys
import xml.dom.minidom
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
errors = []

# 1. relative Markdown links (and their #anchors) resolve
def anchors(md):
    out = set()
    for line in md.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            title = line.lstrip("#").strip().lower()
            out.add(re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", title)))
    return out


for md in ROOT.rglob("*.md"):
    if ".git" in md.parts:
        continue
    for target, anchor in re.findall(r"\]\(([^)#\s]*)(#[^)\s]*)?\)", md.read_text(encoding="utf-8")):
        if re.match(r"^[a-z]+://", target) or target.startswith("mailto:"):
            continue
        dest = (md.parent / target) if target else md
        if not dest.exists():
            errors.append(f"{md.relative_to(ROOT)}: broken link -> {target}")
        elif anchor and dest.suffix == ".md" and anchor[1:] not in anchors(dest):
            errors.append(f"{md.relative_to(ROOT)}: no heading for {target}{anchor}")


# 2. the policy parses and grants what the runbook says it grants
class Tagged(dict):
    pass


def any_tag(loader, suffix, node):
    if isinstance(node, yaml.MappingNode):
        value = Tagged(loader.construct_mapping(node, deep=True))
    elif isinstance(node, yaml.SequenceNode):
        value = Tagged(items=loader.construct_sequence(node, deep=True))
    else:
        value = Tagged(id=loader.construct_scalar(node))
    value["tag"] = suffix
    return value


class PolicyLoader(yaml.SafeLoader):
    pass


PolicyLoader.add_multi_constructor("!", any_tag)
policy = yaml.load((ROOT / "lab" / "policy" / "lab-app.yml").read_text(encoding="utf-8"), Loader=PolicyLoader)
body = policy[0]["body"]
permits = [s for s in body if isinstance(s, Tagged) and s["tag"] == "permit"]
layer = next((p for p in permits if p["role"]["tag"] == "layer"), None)
group = next((p for p in permits if p["role"]["tag"] == "group"), None)
if policy[0].get("id") != "lab-app":
    errors.append("lab-app.yml: the branch must be called lab-app")
if not layer or sorted(layer["privileges"]) != ["execute", "read"]:
    errors.append("lab-app.yml: the layer must have exactly read and execute")
if not group or sorted(group["privileges"]) != ["execute", "read", "update"]:
    errors.append("lab-app.yml: the operators group must have read, execute and update")

# 3. the Compose file: secrets only through the env file, API not on every interface
compose_text = (ROOT / "lab" / "compose.yaml").read_text(encoding="utf-8")
compose = yaml.safe_load(compose_text)
for name in ("database", "conjur"):
    if "CONJUR_ENV_FILE" not in str(compose["services"][name].get("env_file")):
        errors.append(f"compose.yaml: {name} must read its secrets from the env file")
ports = compose["services"]["conjur"]["ports"]
if ports != ["${CONJUR_BIND:-127.0.0.1}:8080:80"]:
    errors.append(f"compose.yaml: the API must bind to CONJUR_BIND with a loopback default, found {ports}")
for key in ("POSTGRES_PASSWORD", "DATABASE_URL", "CONJUR_DATA_KEY"):
    if re.search(rf"^\s*{key}\s*:", compose_text, re.M):
        errors.append(f"compose.yaml: {key} must not be set inline")
    if not re.search(rf"^{key}=.*<.+>", (ROOT / "lab" / "conjur.env.example").read_text(encoding="utf-8"), re.M):
        errors.append(f"conjur.env.example: {key} must be present as a placeholder")

# 4. only documentation address ranges and example names
private = re.compile(r"\b(?:192\.168|10\.\d+|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+\b")
for f in ROOT.rglob("*"):
    if not f.is_file() or ".git" in f.parts or f.suffix in {".svg", ".drawio", ".pyc"} or f.name == "check_repo.py":
        continue
    for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if private.search(line):
            errors.append(f"{f.relative_to(ROOT)}:{n}: private address, use 192.0.2.x")

# 5. the diagrams are what tools/make_diagrams.py produces
spec = importlib.util.spec_from_file_location("make_diagrams", ROOT / "tools" / "make_diagrams.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
for d in mod.DIAGRAMS:
    for ext, render in ((".svg", mod.svg), (".drawio", mod.drawio)):
        f = ROOT / "docs" / "images" / (d["name"] + ext)
        if not f.exists() or f.read_text(encoding="utf-8") != render(d):
            errors.append(f"docs/images/{f.name}: out of date, run tools/make_diagrams.py")
        else:
            xml.dom.minidom.parse(str(f))

for e in errors:
    print("ERROR:", e)
print("check_repo:", "FAILED" if errors else "ok")
sys.exit(1 if errors else 0)
