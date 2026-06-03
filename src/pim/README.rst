# az pim — Azure CLI PIM Extension

A custom Azure CLI extension for managing **Privileged Identity Management (PIM)**
role assignments directly from the terminal.

---

## Installation (development)

Make sure you have already completed the
[azdev setup](https://github.com/Azure/azure-cli-dev-tools#setting-up-your-development-environment).

```bash
# From the repo root
azdev extension add pim
```

Or install directly:

```bash
az extension add --source ./dist/az_pim-0.1.0-py3-none-any.whl
```

---

## Commands

### `az pim list`

List all eligible PIM role assignments for the current user, with activation status.

```
az pim list [--active]
```

| Flag | Description |
|------|-------------|
| `-a` / `--active` | Show only **currently active** roles |

**Examples**

```bash
# All eligible roles (active and inactive)
az pim list

# Only currently active roles
az pim list --active

# Output as a table
az pim list -o table
```

---

### `az pim activate`

Activate one or more eligible PIM roles. Multiple roles are activated **in parallel**.
Tab-completion shows only eligible (non-active) roles.

```
az pim activate --roles <ROLE> [<ROLE> ...] --reason <REASON> [--duration <DURATION>]
```

| Flag | Required | Default | Description |
|------|----------|---------|-------------|
| roles (positional) | ✅ | — | Role name(s) to activate. Tab-completes eligible roles. |
| `-r` / `--reason` | ✅ | — | Justification for the request |
| `-d` / `--duration` | ❌ | `2h` | How long to activate for. Accepts `2h`, `1h30m`, `PT2H`, etc. |

**Examples**

```bash
# Activate a single role
az pim activate "Contributor" --reason "Deploying hotfix to prod"

# Activate multiple roles in parallel, custom duration
az pim activate "Contributor" "Key Vault Administrator" \
  --duration 4h \
  --reason "Release train deployment"
```

---

### `az pim deactivate`

Deactivate one or more currently active PIM roles. Multiple roles are deactivated
**in parallel**. Tab-completion shows only active roles.

```
az pim deactivate --roles <ROLE> [<ROLE> ...]
```

**Examples**

```bash
# Deactivate a single role
az pim deactivate "Contributor"

# Deactivate multiple roles at once
az pim deactivate "Contributor" "Key Vault Administrator"
```

---

## Duration format

The `--duration` flag accepts:

| Input | ISO 8601 sent to API |
|-------|---------------------|
| `2h`  | `PT2H` |
| `30m` | `PT30M` |
| `1h30m` | `PT1H30M` |
| `PT4H` | `PT4H` (passed through) |

---

## Development

```bash
# Run unit tests
python -m pytest tests/ -v

# Style check
azdev style pim

# Linter
azdev linter pim
```

---

## How it works

The extension calls the Azure Authorization REST API directly:

| Operation | API call |
|-----------|----------|
| List eligible | `GET …/roleEligibilityScheduleInstances?$filter=asTarget()` |
| List active | `GET …/roleAssignmentScheduleInstances?$filter=asTarget()` |
| Activate | `PUT …/roleAssignmentScheduleRequests/{uuid}` (`requestType: SelfActivate`) |
| Deactivate | `PUT …/roleAssignmentScheduleRequests/{uuid}` (`requestType: SelfDeactivate`) |

API version: **2020-10-01**
