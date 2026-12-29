# Releases

## 0.0.6 — 2026-12-29 — 0b25874d6785

### Functional changes
- The package installs the signed apt source `/etc/apt/sources.list.d/npstash.sources` with the public key of the repository. No manual change of the apt sources is necessary. Delete the old file `/etc/apt/sources.list.d/npstash.list`.
- A purge of the last npstash package deletes the apt source.

## 0.0.5 — 2026-12-28 — 936eee0aa775

### Functional changes
- The daemon accepts a caller only if its image has a valid signature (AC-01). The configuration needs the new key `image_accounts`, and the grants files need the new key `image.repository`.
- Each local process can connect to the socket. Remove the key `socket.group` from the configuration: it is an unknown key now.
- The project and its repository have the new name maya_vaultkeeper_daemon. The package, the units and the admin command keep their names.

### Quality attributes
- The daemon also refuses a container whose image has no valid signature (QAS-004).

## 0.0.4 — 2026-12-22 — c1ac3236200c

### Functional changes
- The apt package is now `maya-creds-vaultkeeper-daemon`. It replaces `maya-auth-vaultkeeper-daemon`.
- The admin command is now `maya-creds-vaultkeeper-daemon`.
- The units are now `maya-creds-vaultkeeper-daemon.socket` and `maya-creds-vaultkeeper-daemon.service`.
- The configuration file is now `/etc/maya-creds-vaultkeeper-daemon/config.yaml`.
- The package installs to `/opt/maya-creds-vaultkeeper-daemon`. The mount folder of an added vault is below `/run/maya-creds-vaultkeeper-daemon/vaults/`.
- The grants files are now `maya-creds-vaultkeeper-daemon-grants.yaml` and `maya-creds-vaultkeeper-daemon-grants.override.yaml`.
- The `daemon` field of the audit line is now `maya-creds-vaultkeeper-daemon`.
- The admin command option `--auth-command` is now `--creds-command`. Its default is `creds`.
- The daemon needs maya-creds 0.0.6. The package depends on the apt package `maya-creds (>= 0.0.6)`.
- A client of the daemon needs maya-creds 0.0.6 or later.

## 0.0.3 — 2026-12-11 — 6c985e309542

### Functional changes
- The result of `secrets.get` is an object with `url`, `authority_info` and `secrets`. `url` can be null.
- A client of the daemon needs maya-auth 0.0.5 or later.
- The daemon needs maya-auth 0.0.5.
- The apt package does not install `config.example.yaml`. The install message refers to the configuration keys in the design.

## 0.0.2 — 2026-12-10 — d9a17a1961ef

### Functional changes
- The daemon needs maya-auth 0.0.2.

## 0.0.1 — 2026-12-10 — 9979ccbc24a4

### Functional changes
- The daemon gives the secrets of a vault entry through the JSON-RPC method `secrets.get` on a Unix socket.
- A grant gives a whole vault to a caller container.
- The YAML configuration file sets the socket, the grants place and the vaults.
- The admin command has the verbs `configure`, `add-vault`, `remove-vault` and `status`.
- `configure` writes the systemd drop-ins, enrols the daemon in each vault and starts the units.
- The apt package `maya-auth-vaultkeeper-daemon` installs the daemon and the admin command.
- The daemon writes one audit line for each request, with the reason of a refusal.

### Quality attributes
- The daemon meets the scenarios QAS-001 and QAS-003 to QAS-007.
