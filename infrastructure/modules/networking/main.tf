variable "project_id" {}
variable "region" {}

# VPC
resource "google_compute_network" "vpc" {
  name                    = "adk-vpc"
  auto_create_subnetworks = false
}

# Subnet for Cloud Run / Connectors
resource "google_compute_subnetwork" "subnet" {
  name          = "adk-subnet-agents"
  ip_cidr_range = "10.0.0.0/20"
  region        = var.region
  network       = google_compute_network.vpc.id
}

# Serverless VPC Access Connector (for Cloud Run to access Redis/Private IPs)
resource "google_vpc_access_connector" "connector" {
  name          = "adk-connector"
  region        = var.region
  ip_cidr_range = "10.8.0.0/28"
  network       = google_compute_network.vpc.name
}

# Cloud Router & NAT (For outbound internet access without Public IPs)
resource "google_compute_router" "router" {
  name    = "adk-router"
  network = google_compute_network.vpc.id
  region  = var.region
}

resource "google_compute_router_nat" "nat" {
  name                               = "adk-nat"
  router                             = google_compute_router.router.name
  region                             = var.region
  nat_ip_allocate_option             = "AUTO_ONLY"
  source_subnetwork_ip_ranges_to_nat = "ALL_SUBNETWORKS_ALL_IP_RANGES"
}

output "vpc_id" {
  value = google_compute_network.vpc.id
}

output "vpc_connector_name" {
  value = google_vpc_access_connector.connector.name
}
