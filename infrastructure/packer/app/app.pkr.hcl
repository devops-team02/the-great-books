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

source "vagrant" "app" {
  communicator = "ssh"
  source_path = "base-box"
  provider    = "virtualbox"
  output_dir  = "../builds/app"
  skip_add    = true
}

build {
  sources = ["source.vagrant.app"]

  provisioner "ansible-local" {
    playbook_file = "./playbook.yml"
  }
}