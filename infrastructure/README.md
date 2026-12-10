## Build Vagrant Boxes

Run these commands from the `infrastructure/` directory. Build the base box first because the service boxes use it as their source:

```shell
packer -chdir=packer/base init .
packer -chdir=packer/base build .

packer -chdir=packer/postgres init .
packer -chdir=packer/postgres build .

packer -chdir=packer/app init .
packer -chdir=packer/app build .

packer -chdir=packer/nginx init .
packer -chdir=packer/nginx build .

packer -chdir=packer/cicd init .
packer -chdir=packer/cicd build .

vagrant box add --force base-box packer/builds/base/package.box
vagrant box add --force the-great-books-db packer/builds/postgres/package.box
vagrant box add --force the-great-books-app packer/builds/app/package.box
vagrant box add --force the-great-books-lb packer/builds/lb/package.box
vagrant box add --force the-great-books-cicd packer/builds/cicd/package.box
```

## Start and Manage VMs

Run Vagrant commands from the `infrastructure/` directory:

```shell
vagrant up                 # start all VMs
vagrant up app1             # start a specific VM
vagrant status              # show VM status
vagrant ssh app1             # connect to a VM
vagrant halt                # stop all VMs
vagrant reload app1          # restart a VM
vagrant destroy -f app1      # delete a specific VM
vagrant destroy -f           # delete all VMs
```

---
## Service Addresses and Ports

The private VM addresses are reachable from the host and the other VMs. Only the load balancer and CI/CD web interfaces are forwarded to localhost:

- **Web application:** [http://localhost:8080](http://localhost:8080) or `http://192.168.56.10` (LB port 80)
- **Jenkins:** [http://localhost:8081](http://localhost:8081) or `http://192.168.56.6:8080`

| VM | Private IP | Service port(s) |
|---|---|---|
| app1 | `192.168.56.2` | Web backend: `80` |
| app2 | `192.168.56.3` | Web backend: `80` |
| DB | `192.168.56.4` | PostgreSQL: `5432` |
| Consul | `192.168.56.5` | HTTP API/UI: `8500` |
| CI-CD | `192.168.56.6` | Jenkins: `8080` (forwarded to host `8081`) |
| LB | `192.168.56.10` | HTTP: `80` (forwarded to host `8080`) |

## Connect via SSH:

Access is secured via SSH key authentication.

- **Local Development**: You can use the standard Vagrant workflow:
  ```shell
  vagrant ssh <vm_name>   # e.g., vagrant ssh app1, vagrant ssh DB
  ```
- **Production Environment (Important)**:
  On Production, SSH access **MUST be restricted exclusively to the dedicated `deploy` user** using SSH key pairs (password login and root login are disabled). The default `vagrant` user must be locked and removed (enable `scripts/cleanup_vagrant.sh` in the `Vagrantfile` or your cloud-init script).

### Connecting as `deploy` user:

1. Add your public SSH key to the `.env` file before provisioning:
```shell
SSH_PUB_KEY="ssh-ed25519 AAAAC3... your_key_comment"
```

2. Connect directly via IP using the `deploy` user and your private key:
```shell
ssh deploy@<vm_ip>   # e.g., ssh deploy@192.168.56.2
```
## VM Specifications

All VMs use Ubuntu 22.04 LTS. In local Vagrant environments, the default SSH user is `vagrant`.

| VM | Memory | CPUs |
|---|---:|---:|
| app1, app2 | 1024 MB each | 1 each |
| LB | 512 MB | 1 |
| DB | 1024 MB | 1 |
| Consul | 512 MB | 1 |
| CI-CD | 4096 MB | 4 |