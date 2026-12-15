variable "aws_region" {
  type        = string
  description = "AWS region for the demo."
  default     = "us-east-1"
}

variable "app_name" {
  type        = string
  description = "Name prefix used for AWS resources."
  default     = "self-healing-demo"
}

variable "lambda_timeout" {
  type        = number
  description = "App timeout in seconds. Keep at 1 for the failure demo."
  default     = 1
}

variable "tags" {
  type        = map(string)
  description = "Tags applied to demo resources."
  default = {
    Project = "self-healing-infra"
  }
}
