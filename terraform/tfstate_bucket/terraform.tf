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

resource "aws_s3_bucket" "tfstate_bucket" {
 
  bucket = "tfstate-bucket-softserve"

  tags = {
    Name        = "tfstate-bucket"
    Environment = "Dev"
  }

}