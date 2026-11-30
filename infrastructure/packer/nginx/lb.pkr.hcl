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

source "vagrant" "lb" {
  communicator = "ssh"
  source_path  = "../builds/base/package.box"
  provider     = "virtualbox"
  output_dir   = "../builds/lb"
  skip_add     = true
}

build {
  sources = ["source.vagrant.lb"]

  provisioner "ansible" {
    playbook_file = "./lb.yml"
  }
}