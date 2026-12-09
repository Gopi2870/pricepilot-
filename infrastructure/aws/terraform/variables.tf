variable "aws_region" {
  description = "AWS region for PricePilot production resources."
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Deployment environment name (staging or production)."
  type        = string
  default     = "production"
}

variable "vpc_cidr" {
  description = "CIDR block for the PricePilot VPC."
  type        = string
  default     = "10.20.0.0/16"
}

variable "db_instance_class" {
  description = "RDS PostgreSQL instance class."
  type        = string
  default     = "db.t4g.medium"
}

variable "redis_node_type" {
  description = "ElastiCache Redis node type."
  type        = string
  default     = "cache.t4g.small"
}

variable "backend_image" {
  description = "Container image URI for the FastAPI backend."
  type        = string
}

variable "frontend_image" {
  description = "Container image URI for the Nginx + React SPA frontend."
  type        = string
}

variable "app_secrets_arn" {
  description = "ARN of the AWS Secrets Manager secret holding runtime credentials."
  type        = string
}
