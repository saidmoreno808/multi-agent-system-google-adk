terraform {
  required_version = ">= 1.5.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.10"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# 1. Networking Module (VPC, Subnets, NAT)
module "networking" {
  source     = "./modules/networking"
  project_id = var.project_id
  region     = var.region
}

# 2. Data Module (Secret Manager, Artifact Registry, Redis, PubSub)
module "data" {
  source     = "./modules/data"
  project_id = var.project_id
  region     = var.region
  vpc_id     = module.networking.vpc_id
}

# 3. Services Module (Cloud Run Agents)
module "services" {
  source             = "./modules/services"
  project_id         = var.project_id
  region             = var.region
  vpc_connector_name = module.networking.vpc_connector_name
  repository_url     = module.data.repository_url

  # Secret References
  gemini_api_key_secret_id = module.data.gemini_api_key_secret_id

  # Redis/Memorystore
  redis_host = module.data.redis_host
  redis_port = module.data.redis_port

  # PubSub Topics
  topic_doc_intel_id = module.data.topic_doc_intel_id
  topic_research_id  = module.data.topic_research_id

  depends_on = [module.networking, module.data]
}

# ============================================
# OUTPUTS
# ============================================

output "coordinator_url" {
  value       = module.services.coordinator_url
  description = "URL of the Coordinator Agent"
}

output "redis_host" {
  value       = module.data.redis_host
  description = "Redis instance host"
}

output "redis_connection_string" {
  value       = module.data.redis_connection_string
  description = "Full Redis connection string"
  sensitive   = true
}
