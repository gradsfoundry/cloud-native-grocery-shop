terraform {
  required_version = ">= 1.10"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
    http = {
      source  = "hashicorp/http"
      version = "~> 3.4"
    }
  }
  backend "s3" {
    key          = "shop.tfstate"
    use_lockfile = true
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      Project = "shop"
    }
  }
}

variable "region" {
  description = "The AWS Region the shop runs in"
  type        = string
  default     = "ap-southeast-2"
}

variable "repository" {
  description = "Your GitHub repo, as owner/name"
  type        = string
}

variable "alert_email" {
  description = "Where AWS sends budget alerts"
  type        = string
}
