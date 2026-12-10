# The Great Books

A fantasy web application for noble houses, knights, tournaments, and duels.

## Tech Stack

- Python, Flask, SQLAlchemy, PostgreSQL
- Nginx, Consul, Vagrant, VirtualBox, Packer, Ansible
- AWS S3 for profile photos

## Project Structure

- `web/` - Flask REST API application and static files
- `infrastructure/` - Vagrant configuration, Packer base image templates, Consul, and VM setup scripts

## Documentation

- [API and database models](web/README.md)
- [Infrastructure and deployment](infrastructure/README.md)
# Setup Guide

## Prerequisites

- VirtualBox: https://www.virtualbox.org/wiki/Downloads
- Vagrant: https://developer.hashicorp.com/vagrant/install
- Packer: https://developer.hashicorp.com/packer/install
- pre-commit: installed below

## Environment Setup

Install pre-commit and enable the repository hooks from the project root:

```shell
pip install pre-commit
pre-commit install
```

Before starting the infrastructure or running the app locally, create a `.env` file in the project root from the template:

```shell
cp .env.example .env
```