variable "project_id" {}
variable "region" {}
variable "vpc_connector_name" {}
variable "repository_url" {}
variable "gemini_api_key_secret_id" {}
variable "topic_doc_intel_id" {}
variable "topic_research_id" {}
variable "redis_host" {
  description = "Redis/Memorystore host IP"
  default     = ""
}
variable "redis_port" {
  description = "Redis/Memorystore port"
  default     = "6379"
}

# Service Account for Agents
resource "google_service_account" "agent_sa" {
  account_id   = "adk-agent-sa"
  display_name = "ADK Agent Service Account"
}

# Permissions (Minimal)
resource "google_project_iam_member" "vertex_user" {
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.agent_sa.email}"
}

# IAM binding for Secret Manager access
resource "google_secret_manager_secret_iam_member" "secret_accessor" {
  secret_id = var.gemini_api_key_secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.agent_sa.email}"
}

# COORDINATOR SERVICE
resource "google_cloud_run_v2_service" "coordinator" {
  name     = "adk-coordinator"
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.agent_sa.email
    vpc_access{
      connector = var.vpc_connector_name
      egress    = "ALL_TRAFFIC"
    }

    containers {
      image = "${var.repository_url}/coordinator:latest" # Placeholder
      ports {
        container_port = 8001
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
      }

      env {
        name  = "MODEL_NAME"
        value = "gemini-flash-lite-latest"
      }
      env {
        name  = "GEMINI_API_KEY"
        value_source {
          secret_key_ref {
            secret  = var.gemini_api_key_secret_id
            version = "latest"
          }
        }
      }
      env {
        name  = "REDIS_URL"
        value = var.redis_host != "" ? "redis://${var.redis_host}:${var.redis_port}/0" : ""
      }
      env {
        name  = "USE_VERTEX_AI"
        value = "true"
      }
      env {
        name  = "GCP_PROJECT_ID"
        value = var.project_id
      }
      env {
        name  = "GCP_REGION"
        value = var.region
      }
      env {
        name  = "ENVIRONMENT"
        value = "production"
      }
    }
  }
}

# Simple Output
output "coordinator_url" {
  value = google_cloud_run_v2_service.coordinator.uri
}
