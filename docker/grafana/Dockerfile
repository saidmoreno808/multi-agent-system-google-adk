FROM grafana/grafana-oss:latest

# Switch to root to copy files (fix permissions issues)
USER root

# Copy provisioning configurations
COPY provisioning /etc/grafana/provisioning

# Fix permissions
RUN chown -R grafana:grafana /etc/grafana/provisioning

# Switch back to grafana user
USER grafana
