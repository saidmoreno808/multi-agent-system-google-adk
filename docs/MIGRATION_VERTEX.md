# Migracion de Gemini API Key a Vertex AI

Este documento describe la estrategia y pasos para migrar el sistema de Gemini API Key (desarrollo) a Vertex AI (produccion) sin downtime.

---

## Tabla de Contenidos

1. [Por Que Migrar a Vertex AI](#por-que-migrar-a-vertex-ai)
2. [Diferencias Clave](#diferencias-clave)
3. [Prerequisitos](#prerequisitos)
4. [Estrategia de Migracion](#estrategia-de-migracion)
5. [Pasos de Implementacion](#pasos-de-implementacion)
6. [Rollout Gradual](#rollout-gradual)
7. [Verificacion](#verificacion)
8. [Rollback](#rollback)

---

## Por Que Migrar a Vertex AI

### Beneficios de Vertex AI

| Aspecto | API Key (Dev) | Vertex AI (Prod) |
|---------|---------------|------------------|
| **SLA** | Best effort | 99.9% disponibilidad |
| **Cuotas** | Limitadas | Escalables |
| **Seguridad** | API Key en codigo | IAM/Service Accounts |
| **Auditoria** | Limitada | Cloud Audit Logs |
| **Compliance** | Basico | SOC2, HIPAA, etc. |
| **Soporte** | Comunidad | Enterprise |

### Cuando Migrar

- Antes de ir a produccion con usuarios reales
- Cuando se requiera compliance enterprise
- Cuando las cuotas de API Key sean insuficientes
- Cuando se necesite integracion con otros servicios GCP

---

## Diferencias Clave

### Autenticacion

**API Key:**
```python
# Se pasa via environment variable
# GEMINI_API_KEY=AIza...
agent = Agent(model="gemini-flash-lite-latest", ...)
```

**Vertex AI:**
```python
# Usa Application Default Credentials (ADC)
# Service Account con rol aiplatform.user
agent = Agent(
    model="projects/my-project/locations/us-central1/publishers/google/models/gemini-flash-lite-latest",
    ...
)
```

### Formato del Modelo

| Tipo | Formato |
|------|---------|
| API Key | `gemini-flash-lite-latest` |
| Vertex AI | `projects/{PROJECT}/locations/{REGION}/publishers/google/models/{MODEL}` |

### Endpoints

| Tipo | Endpoint Base |
|------|---------------|
| API Key | `generativelanguage.googleapis.com` |
| Vertex AI | `{REGION}-aiplatform.googleapis.com` |

---

## Prerequisitos

### 1. Proyecto GCP Configurado

```bash
# Verificar proyecto
gcloud config get-value project

# Habilitar Vertex AI API
gcloud services enable aiplatform.googleapis.com
```

### 2. Service Account con Permisos

```bash
# Crear Service Account
gcloud iam service-accounts create adk-agent-sa \
  --display-name="ADK Agent Service Account"

# Asignar rol de Vertex AI
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member="serviceAccount:adk-agent-sa@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/aiplatform.user"
```

### 3. Codigo Preparado para Dual-Backend

El sistema ya incluye soporte dual mediante `libs/shared/ai_client.py`:

```python
from libs.shared.ai_client import create_agent

# Automaticamente usa API Key o Vertex AI segun configuracion
agent = create_agent(name="my_agent", instruction="...", tools=[...])
```

---

## Estrategia de Migracion

### Fases de Migracion

```
┌─────────────────────────────────────────────────────────────────┐
│                    ESTRATEGIA DE MIGRACION                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  FASE 1: Preparacion (Sin cambios en produccion)                │
│  ├── Verificar codigo soporta dual-backend                      │
│  ├── Configurar Service Account en GCP                          │
│  └── Probar en ambiente de staging                              │
│                                                                  │
│  FASE 2: Rollout Gradual (Traffic splitting)                    │
│  ├── 10% trafico a Vertex AI                                    │
│  ├── Monitorear metricas y errores                              │
│  ├── 25% -> 50% -> 75% -> 100%                                  │
│  └── Mantener API Key como fallback                             │
│                                                                  │
│  FASE 3: Limpieza (100% en Vertex AI)                           │
│  ├── Remover API Key de secrets                                 │
│  ├── Actualizar documentacion                                   │
│  └── Cerrar acceso a API Key                                    │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Pasos de Implementacion

### Paso 1: Verificar Soporte Dual-Backend

El archivo `libs/shared/ai_client.py` ya implementa el factory pattern:

```python
def create_agent(name, instruction, tools=None, model_override=None):
    if settings.USE_VERTEX_AI:
        return _create_vertex_agent(...)
    else:
        return _create_gemini_agent(...)
```

### Paso 2: Configurar Variables de Entorno

**Desarrollo (API Key):**
```env
USE_VERTEX_AI=false
GEMINI_API_KEY=AIza...
MODEL_NAME=gemini-flash-lite-latest
```

**Produccion (Vertex AI):**
```env
USE_VERTEX_AI=true
GCP_PROJECT_ID=my-project-id
GCP_REGION=us-central1
MODEL_NAME=gemini-flash-lite-latest
```

### Paso 3: Probar en Staging

```bash
# Configurar ambiente de staging
export USE_VERTEX_AI=true
export GCP_PROJECT_ID=my-project-staging
export GCP_REGION=us-central1

# Levantar servicios
docker-compose up -d

# Verificar funcionamiento
curl -X POST http://localhost:8011/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Test con Vertex AI"}'
```

### Paso 4: Desplegar con Feature Flag

En Terraform, configurar Cloud Run con variables:

```hcl
resource "google_cloud_run_v2_service" "coordinator" {
  # ...
  template {
    containers {
      env {
        name  = "USE_VERTEX_AI"
        value = var.use_vertex_ai ? "true" : "false"
      }
      env {
        name  = "GCP_PROJECT_ID"
        value = var.project_id
      }
    }
  }
}
```

---

## Rollout Gradual

### Opcion A: Por Agente

Migrar un agente a la vez:

```env
# Fase 1: Solo Research usa Vertex
COORDINATOR_USE_VERTEX=false
DOCUMENT_INTEL_USE_VERTEX=false
RESEARCH_USE_VERTEX=true

# Fase 2: Research + Document Intel
COORDINATOR_USE_VERTEX=false
DOCUMENT_INTEL_USE_VERTEX=true
RESEARCH_USE_VERTEX=true

# Fase 3: Todos
COORDINATOR_USE_VERTEX=true
DOCUMENT_INTEL_USE_VERTEX=true
RESEARCH_USE_VERTEX=true
```

### Opcion B: Por Porcentaje de Trafico

Usar Cloud Run traffic splitting:

```bash
# Desplegar nueva revision con Vertex AI
gcloud run services update adk-coordinator \
  --set-env-vars="USE_VERTEX_AI=true"

# Dividir trafico 90% old, 10% new
gcloud run services update-traffic adk-coordinator \
  --to-revisions=LATEST=10

# Incrementar gradualmente
gcloud run services update-traffic adk-coordinator \
  --to-revisions=LATEST=50

# 100% a nueva revision
gcloud run services update-traffic adk-coordinator \
  --to-latest
```

### Metricas a Monitorear Durante Rollout

| Metrica | Umbral de Alerta |
|---------|------------------|
| Error Rate | > 1% |
| Latencia P99 | > 5s |
| Timeout Rate | > 0.1% |
| Token Errors | Cualquiera |

---

## Verificacion

### Checklist Pre-Migracion

- [ ] Service Account creado con permisos correctos
- [ ] Vertex AI API habilitada en proyecto
- [ ] Codigo usa `create_agent()` factory
- [ ] Variables de entorno configuradas
- [ ] Tests pasan con `USE_VERTEX_AI=true`

### Checklist Post-Migracion

- [ ] Health checks responden OK
- [ ] Latencia dentro de parametros
- [ ] No hay errores de autenticacion
- [ ] Metricas de tokens se registran
- [ ] Logs muestran "Creating agent with Vertex AI"

### Comandos de Verificacion

```bash
# Ver logs de agente
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=adk-coordinator" \
  --limit=50 \
  --format="table(timestamp, jsonPayload.message)"

# Verificar metricas
curl https://coordinator-url/metrics | grep gemini

# Test funcional
curl -X POST https://coordinator-url/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Investiga las ultimas noticias de IA"}'
```

---

## Rollback

### Rollback Inmediato

Si hay problemas criticos, revertir a API Key:

```bash
# Opcion 1: Cambiar variable de entorno
gcloud run services update adk-coordinator \
  --set-env-vars="USE_VERTEX_AI=false,GEMINI_API_KEY=$API_KEY"

# Opcion 2: Revertir trafico a revision anterior
gcloud run services update-traffic adk-coordinator \
  --to-revisions=REVISION_ID=100
```

### Rollback Gradual

```bash
# Reducir trafico a nueva version
gcloud run services update-traffic adk-coordinator \
  --to-revisions=LATEST=25

# Monitorear y continuar reduciendo si persisten problemas
gcloud run services update-traffic adk-coordinator \
  --to-revisions=LATEST=0
```

### Criterios de Rollback

| Situacion | Accion |
|-----------|--------|
| Error rate > 5% | Rollback inmediato |
| Latencia > 10s sostenido | Reducir trafico a 10% |
| Errores de auth | Verificar Service Account |
| Cuota excedida | Contactar soporte GCP |

---

## Consideraciones Adicionales

### Costos

| Modelo | API Key (1M tokens) | Vertex AI (1M tokens) |
|--------|---------------------|----------------------|
| Flash | $0.075 input / $0.30 output | Similar + infra |
| Pro | $1.25 input / $5.00 output | Similar + infra |

Nota: Vertex AI puede tener costos adicionales por uso de infraestructura GCP.

### Regiones Disponibles

Vertex AI esta disponible en:
- us-central1 (Iowa)
- us-east4 (Virginia)
- europe-west4 (Netherlands)
- asia-northeast1 (Tokyo)

Elegir region cercana a usuarios para menor latencia.

### Quotas

Solicitar incremento de cuotas antes de migracion:

```bash
# Ver cuotas actuales
gcloud alpha services quota list \
  --service=aiplatform.googleapis.com \
  --consumer=projects/$PROJECT_ID
```

---

## Soporte

- [Documentacion Vertex AI](https://cloud.google.com/vertex-ai/docs)
- [Google ADK Documentation](https://github.com/google/adk-python)
- [Gemini API Documentation](https://ai.google.dev/docs)
