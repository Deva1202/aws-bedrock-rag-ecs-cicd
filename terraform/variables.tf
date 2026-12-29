variable "aws_region" {
  description = "AWS Region for ECS Fargate, ECR, and Bedrock"
  type        = string
  default     = "eu-west-1"
}

variable "project_name" {
  description = "Prefix for all AWS resources"
  type        = string
  default     = "rag-chatbot"
}

variable "container_image" {
  description = "ECR image URI (updated automatically by GitHub Actions CI/CD)"
  type        = string
  default     = "682426607174.dkr.ecr.eu-west-1.amazonaws.com/rag-chatbot:latest"
}
