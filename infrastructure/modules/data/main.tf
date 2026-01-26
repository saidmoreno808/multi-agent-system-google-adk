variable "project_id" {}
variable "region" {}
variable "vpc_id" {}
variable "redis_tier" {
  description = "Redis instance tier (BASIC or STANDARD_HA)"
  default     = "BASIC"
}
variable "redis_memory_size_gb" {
  description = "Redis memory size in GB"
  default     = 1
}

# Artifact Registry
resource "google_artifact_registry_repository" "repo" {
  location      = var.region
  repository_id = "adk-agents-repo"
  description   = "Docker repository for ADK Agents"
  format        = "DOCKER"
}

# Secret Manager (GEMINI_API_KEY)
resource "google_secret_manager_secret" "api_key" {
  secret_id = "gemini-api-key"
  replication {
    auto {}
  }
}

# Pub/Sub Topics
resource "google_pubsub_topic" "doc_intel" {
  name = "agent-doc-intel-input"
}

resource "google_pubsub_topic" "research" {
  name = "agent-research-input"
}

# Pub/Sub Topic for inter-agent events
resource "google_pubsub_topic" "agent_events" {
  name = "agent-events"
  message_retention_duration = "86400s"  # 24 hours

  labels = {
    purpose = "inter-agent-communication"
  }
}

# Pub/Sub Subscriptions for each agent
resource "google_pubsub_subscription" "coordinator_events" {
  name  = "coordinator-events-sub"
  topic = google_pubsub_topic.agent_events.name

  ack_deadline_seconds = 20
  message_retention_duration = "604800s"  # 7 days

  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "600s"
  }

  labels = {
    agent = "coordinator"
  }
}

resource "google_pubsub_subscription" "research_events" {
  name  = "research-events-sub"
  topic = google_pubsub_topic.agent_events.name

  ack_deadline_seconds = 20
  message_retention_duration = "604800s"

  filter = "attributes.target_agent = \"deep_research\" OR attributes.event_type = \"document.processed\""

  labels = {
    agent = "deep_research"
  }
}

# ============================================
# MEMORYSTORE FOR REDIS
# ============================================

# Redis instance for session storage and caching
resource "google_redis_instance" "session_cache" {
  name           = "adk-session-cache"
  tier           = var.redis_tier
  memory_size_gb = var.redis_memory_size_gb
  region         = var.region

  # Use the authorized network (VPC)
  authorized_network = var.vpc_id

  # Redis version
  redis_version = "REDIS_7_0"

  # Display name
  display_name = "ADK Multi-Agent Session Cache"

  # Labels for organization
  labels = {
    environment = "production"
    purpose     = "session-cache"
    application = "adk-multiagent"
  }

  # Maintenance policy - Sunday 2-6 AM
  maintenance_policy {
    weekly_maintenance_window {
      day = "SUNDAY"
      start_time {
        hours   = 2
        minutes = 0
        seconds = 0
        nanos   = 0
      }
    }
  }

  # Redis configurations
  redis_configs = {
    maxmemory-policy = "allkeys-lru"
    notify-keyspace-events = "Ex"  # Enable key expiration notifications
  }

  # Transit encryption (TLS)
  transit_encryption_mode = "DISABLED"  # Set to "SERVER_AUTHENTICATION" for TLS

  # Connect mode
  connect_mode = "PRIVATE_SERVICE_ACCESS"

  lifecycle {
    prevent_destroy = false  # Set to true in production
  }
}

# Private service connection for Redis
resource "google_compute_global_address" "redis_range" {
  name          = "adk-redis-range"
  purpose       = "VPC_PEERING"
  address_type  = "INTERNAL"
  prefix_length = 16
  network       = var.vpc_id
}

resource "google_service_networking_connection" "private_service_connection" {
  network                 = var.vpc_id
  service                 = "servicenetworking.googleapis.com"
  reserved_peering_ranges = [google_compute_global_address.redis_range.name]
}

# ============================================
# OUTPUTS
# ============================================

output "repository_url" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.repo.name}"
}

output "gemini_api_key_secret_id" {
  value = google_secret_manager_secret.api_key.secret_id
}

output "topic_doc_intel_id" {
  value = google_pubsub_topic.doc_intel.id
}

output "topic_research_id" {
  value = google_pubsub_topic.research.id
}

output "topic_agent_events_id" {
  value       = google_pubsub_topic.agent_events.id
  description = "Pub/Sub topic for inter-agent event communication"
}

output "redis_host" {
  value       = google_redis_instance.session_cache.host
  description = "The IP address of the Redis instance"
}

output "redis_port" {
  value       = google_redis_instance.session_cache.port
  description = "The port of the Redis instance"
}

output "redis_connection_string" {
  value       = "redis://${google_redis_instance.session_cache.host}:${google_redis_instance.session_cache.port}/0"
  description = "Full Redis connection string for application configuration"
  sensitive   = true
}
