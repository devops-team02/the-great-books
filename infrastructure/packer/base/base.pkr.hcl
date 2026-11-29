packer {
  required_plugins {
    vagrant = {
      version = ">= 1.1.0"
      source  = "github.com/hashicorp/vagrant"
    }
    ansible = {
      version = ">= 1.1.0"
      source  = "github.com/hashicorp/ansible"
    }
  }
}

source "vagrant" "base" {
  communicator = "ssh"
  source_path  = "ubuntu/jammy64"
  provider     = "virtualbox"
  box_name     = "base-box"
  output_dir   = "../builds/base"
}

build {
  sources = ["source.vagrant.base"]

  provisioner "ansible" {
    playbook_file = "./playbook.yml"

    ansible_env_vars = [
    "ANSIBLE_ROLES_PATH=${path.root}/../../ansible/roles"
  ]
  }
}