# Guia de Deployment

Este documento describe como desplegar el Sistema Multi-Agente ADK tanto localmente como en Google Cloud Platform.

---

## Tabla de Contenidos

1. [Prerequisitos](#prerequisitos)
2. [Desarrollo Local](#desarrollo-local)
3. [Deployment a GCP](#deployment-a-gcp)
4. [Variables de Entorno](#variables-de-entorno)
5. [Verificacion](#verificacion)
6. [Troubleshooting](#troubleshooting)

---

## Prerequisitos

### Para Desarrollo Local

- Docker Desktop v20.10+
- Docker Compose v2.0+
- Git
- API Key de Gemini (obtener en https://aistudio.google.com/)

### Para Deployment en GCP

- Google Cloud SDK (gcloud CLI)
- Terraform v1.5+
- Proyecto GCP con billing habilitado
- Permisos de Owner o Editor en el proyecto

---

## Desarrollo Local

### 1. Clonar el Repositorio

```bash
git clone https://github.com/tu-usuario/sistema-multi-agente-adk.git
cd sistema-multi-agente-adk
```

### 2. Configurar Variables de Entorno

```bash
# Copiar archivo de ejemplo
cp .env.example .env

# Editar con tu editor preferido
nano .env
```

**Variables minimas requeridas:**

```env
GEMINI_API_KEY=tu_api_key_aqui
MODEL_NAME=gemini-flash-lite-latest
```

### 3. Levantar Servicios con Docker Compose

```bash
# Construir y levantar todos los servicios
docker-compose up -d --build

# Ver logs en tiempo real
docker-compose logs -f

# Ver estado de servicios
docker-compose ps
```

### 4. Verificar que Todo Funciona

```bash
# Health checks
curl http://localhost:8011/health  # Coordinator
curl http://localhost:8012/health  # Document Intel
curl http://localhost:8013/health  # Deep Research

# Probar chat
curl -X POST http://localhost:8011/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hola, como funcionas?"}'
```

### 5. Acceder a Servicios de Observabilidad

| Servicio | URL | Credenciales |
|----------|-----|--------------|
| RabbitMQ Management | http://localhost:15673 | guest / guest |
| Prometheus | http://localhost:9091 | - |
| Grafana | http://localhost:3005 | admin / admin |

### 6. Detener Servicios

```bash
# Detener
docker-compose down

# Detener y eliminar volumenes
docker-compose down -v
```

---

## Deployment a GCP

### Arquitectura en GCP

```
                    ┌─────────────────┐
                    │  Cloud Load     │
                    │  Balancer       │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
              ▼              ▼              ▼
        ┌──────────┐  ┌──────────┐  ┌──────────┐
        │Cloud Run │  │Cloud Run │  │Cloud Run │
        │Coordinator│ │Doc Intel │  │Research  │
        └────┬─────┘  └────┬─────┘  └────┬─────┘
             │             │             │
             └──────┬──────┴──────┬──────┘
                    │             │
              ┌─────▼─────┐ ┌─────▼─────┐
              │  Pub/Sub  │ │Memorystore│
              │           │ │  (Redis)  │
              └───────────┘ └───────────┘
                    │
              ┌─────▼─────┐
              │  Secret   │
              │  Manager  │
              └───────────┘
```

### 1. Preparar Proyecto GCP

```bash
# Autenticarse
gcloud auth login
gcloud auth application-default login

# Configurar proyecto
export PROJECT_ID="tu-proyecto-id"
gcloud config set project $PROJECT_ID

# Habilitar APIs necesarias
gcloud services enable \
  run.googleapis.com \
  secretmanager.googleapis.com \
  pubsub.googleapis.com \
  artifactregistry.googleapis.com \
  redis.googleapis.com \
  compute.googleapis.com \
  vpcaccess.googleapis.com
```

### 2. Configurar Secret Manager

```bash
# Crear secret para API Key
echo -n "tu_gemini_api_key" | \
  gcloud secrets create gemini-api-key \
  --data-file=- \
  --replication-policy="automatic"

# Verificar
gcloud secrets versions access latest --secret="gemini-api-key"
```

### 3. Construir y Subir Imagenes Docker

```bash
# Configurar Docker para Artifact Registry
gcloud auth configure-docker us-central1-docker.pkg.dev

# Crear repositorio
gcloud artifacts repositories create adk-agents-repo \
  --repository-format=docker \
  --location=us-central1

# Construir y subir imagenes
export REPO="us-central1-docker.pkg.dev/$PROJECT_ID/adk-agents-repo"

# Coordinator
docker build -t $REPO/coordinator:latest -f agents/coordinator/Dockerfile .
docker push $REPO/coordinator:latest

# Document Intel
docker build -t $REPO/document-intel:latest -f agents/document_intel/Dockerfile .
docker push $REPO/document-intel:latest

# Deep Research
docker build -t $REPO/deep-research:latest -f agents/deep_research/Dockerfile .
docker push $REPO/deep-research:latest
```

### 4. Desplegar con Terraform

```bash
cd infrastructure

# Inicializar Terraform
terraform init

# Crear archivo de variables
cat > terraform.tfvars << EOF
project_id = "$PROJECT_ID"
region     = "us-central1"
EOF

# Ver plan de despliegue
terraform plan

# Aplicar (confirmar con 'yes')
terraform apply

# Obtener URLs de los servicios
terraform output
```

### 5. Verificar Deployment

```bash
# Obtener URL del Coordinator
COORDINATOR_URL=$(gcloud run services describe adk-coordinator \
  --region=us-central1 \
  --format='value(status.url)')

# Health check
curl $COORDINATOR_URL/health

# Test chat
curl -X POST $COORDINATOR_URL/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hola desde GCP!"}'
```

---

## Variables de Entorno

### Variables Requeridas

| Variable | Descripcion | Ejemplo |
|----------|-------------|---------|
| `GEMINI_API_KEY` | API Key de Gemini (desarrollo) | `AIza...` |
| `MODEL_NAME` | Nombre del modelo Gemini | `gemini-flash-lite-latest` |

### Variables Opcionales

| Variable | Descripcion | Default |
|----------|-------------|---------|
| `USE_VERTEX_AI` | Usar Vertex AI en lugar de API Key | `false` |
| `GCP_PROJECT_ID` | ID del proyecto GCP (para Vertex) | - |
| `GCP_REGION` | Region de GCP | `us-central1` |
| `RABBITMQ_URL` | URL de conexion a RabbitMQ | `amqp://guest:guest@localhost:5672/` |
| `REDIS_URL` | URL de conexion a Redis | `redis://localhost:6379/0` |
| `LOG_LEVEL` | Nivel de logging | `INFO` |
| `GOOGLE_SEARCH_API_KEY` | API Key para Google Search | - |
| `GOOGLE_SEARCH_ENGINE_ID` | ID del Custom Search Engine | - |

### Variables para Produccion

| Variable | Descripcion |
|----------|-------------|
| `ENVIRONMENT` | `production` |
| `USE_VERTEX_AI` | `true` |
| `GCP_PROJECT_ID` | Tu project ID |

---

## Verificacion

### Checklist de Deployment Local

- [ ] `docker-compose ps` muestra todos los servicios "Up"
- [ ] Health checks responden 200 OK
- [ ] Logs no muestran errores criticos
- [ ] Chat endpoint responde correctamente
- [ ] Grafana muestra metricas

### Checklist de Deployment GCP

- [ ] `terraform apply` completo sin errores
- [ ] Cloud Run services en estado "Ready"
- [ ] Secret Manager accesible por Service Account
- [ ] VPC Connector funcionando
- [ ] Logs visibles en Cloud Logging

---

## Troubleshooting

### Problema: Container no inicia

**Sintoma:** Docker container en estado "Restarting"

**Solucion:**
```bash
# Ver logs del container
docker-compose logs coordinator-agent

# Verificar variables de entorno
docker-compose config
```

### Problema: Error de conexion a Redis

**Sintoma:** `ConnectionError: Error connecting to Redis`

**Solucion:**
```bash
# Verificar que Redis esta corriendo
docker-compose ps redis

# Probar conexion
docker-compose exec redis redis-cli ping
```

### Problema: Gemini API error

**Sintoma:** `Error 401: API key not valid`

**Solucion:**
1. Verificar que `GEMINI_API_KEY` esta configurada
2. Verificar que la API key es valida en https://aistudio.google.com/
3. Verificar que no hay espacios extra en el .env

### Problema: Terraform error en GCP

**Sintoma:** `Error creating resource`

**Solucion:**
```bash
# Verificar autenticacion
gcloud auth application-default login

# Verificar permisos
gcloud projects get-iam-policy $PROJECT_ID

# Habilitar APIs faltantes
gcloud services list --enabled
```

---

## Comandos Utiles

```bash
# Ver logs de un agente especifico
docker-compose logs -f coordinator-agent

# Reiniciar un servicio
docker-compose restart coordinator-agent

# Ejecutar comando en container
docker-compose exec coordinator-agent python -c "from libs.shared.config import settings; print(settings)"

# Limpiar todo y empezar de nuevo
docker-compose down -v --rmi all
docker-compose up -d --build

# Ver uso de recursos
docker stats
```

---

## Siguiente Pasos

1. Configurar CI/CD con GitHub Actions
2. Implementar staging environment
3. Configurar alertas en Cloud Monitoring
4. Implementar backup de Redis
