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
  default = "bedrock"
}

variable "model_id" {
  type        = string
  description = "Claude model ID available in the selected Bedrock region."
}

variable "model_resource_type" {
  type        = string
  description = "Bedrock resource type used for authorization."
  default     = "inference-profile"

  validation {
    condition     = contains(["foundation-model", "inference-profile"], var.model_resource_type)
    error_message = "model_resource_type must be foundation-model or inference-profile."
  }
}

variable "model_foundation_id" {
  type        = string
  description = "Underlying Bedrock foundation model ID used by an inference profile."
  default     = ""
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
