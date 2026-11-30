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

source "vagrant" "cicd" {
  communicator = "ssh"

  source_path = "../builds/base/package.box"

  provider   = "virtualbox"
  output_dir = "../builds/cicd"

  skip_add = true
}

build {
  sources = ["source.vagrant.cicd"]

  provisioner "ansible" {
    playbook_file = "./cicd.yml"
  }
}