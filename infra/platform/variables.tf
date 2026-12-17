variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "app_function_name" {
  type        = string
  description = "App Lambda name from infra/app output."
}

variable "alarm_name" {
  type    = string
  default = "self-healing-demo-app-errors"
}

variable "github_repo" {
  type    = string
  default = "KyleFranciz/Self-repairing-infra"
}

variable "terraform_paths" {
  type    = string
  default = "infra/app/main.tf,infra/app/variables.tf"
}

variable "model_provider" {
  type    = string
  default = "anthropic"

  validation {
    condition     = var.model_provider == "anthropic"
    error_message = "model_provider must be anthropic."
  }
}

variable "model_id" {
  type        = string
  description = "Claude model ID used by the Anthropic API."
}

variable "github_token_param" {
  type    = string
  default = "/self-healing/cloud-agent-demo"
}

variable "anthropic_key_param" {
  type    = string
  default = "/self-healing/anthropic-api-key"
}

variable "tags" {
  type = map(string)
  default = {
    Project = "self-healing-infra"
  }
}
