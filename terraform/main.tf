terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "6.74.0"
    }
  }
}

provider "aws" {
  region = "eu-central-1"
}

terraform {
  
  backend "s3" {
    bucket = "tfstate-bucket-softserve"
    key    = "terraform.tfstate"
    region =  "eu-central-1"
    encrypt = true
  }
}