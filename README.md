# Sistema Multi-Agente con Google ADK

Sistema de inteligencia artificial basado en arquitectura multi-agente para procesamiento de documentos e investigacion profunda.

## Caracteristicas

- **3 Agentes Especializados**: Coordinator, Document Intel, Deep Research
- **Google ADK + Gemini**: IA multimodal con google_search grounding
- **Dockerizado**: Listo para produccion con Docker Compose
- **Terraform**: Infraestructura como codigo para GCP
- **Observabilidad**: Logs JSON, metricas Prometheus, Grafana dashboards

## Quick Start

### 1. Clonar y Configurar

```bash
git clone https://github.com/tu-usuario/sistema-multi-agente-adk.git
cd sistema-multi-agente-adk

# Configurar variables de entorno
cp .env.example .env
# Editar .env con tu GEMINI_API_KEY
```

### 2. Levantar con Docker

```bash
docker-compose up -d --build
```

### 3. Probar

```bash
# Health check
curl http://localhost:8011/health

# Chat simple
curl -X POST http://localhost:8011/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hola, como funcionas?"}'

# Investigacion profunda
curl -X POST http://localhost:8013/research \
  -H "Content-Type: application/json" \
  -d '{"query": "tendencias IA 2024", "depth": "quick"}'
```

## Estructura del Proyecto

```
├── agents/
│   ├── coordinator/      # Agente Coordinador (puerto 8011)
│   ├── document_intel/   # Agente de Documentos (puerto 8012)
│   └── deep_research/    # Agente de Investigacion (puerto 8013)
├── libs/
│   ├── shared/           # Codigo compartido
│   │   ├── ai_client.py  # Factory Gemini/Vertex AI
│   │   ├── config.py     # Configuracion centralizada
│   │   ├── guardrails.py # Security middleware
│   │   ├── logger.py     # Logs estructurados JSON
│   │   ├── messaging.py  # Message Bus (RabbitMQ)
│   │   ├── metrics.py    # Metricas Prometheus
│   │   └── session.py    # Sesiones Redis
│   └── ia_tools/         # Herramientas de IA
├── infrastructure/       # Terraform para GCP
├── docker/               # Configuraciones Docker
│   ├── grafana/          # Dashboard y datasources
│   └── prometheus/       # Configuracion Prometheus
├── tests/                # Tests unitarios e integracion
├── docs/                 # Documentacion
├── scripts/              # Scripts de utilidad
├── docker-compose.yml    # Orquestacion local
└── .env.example          # Variables de entorno ejemplo
```

## Arquitectura

| Componente | Tecnologia | Puerto |
|------------|------------|--------|
| Coordinator Agent | FastAPI + Gemini | 8011 |
| Document Intel Agent | FastAPI + Gemini Vision | 8012 |
| Deep Research Agent | FastAPI + google_search | 8013 |
| Message Bus | RabbitMQ | 5673/15673 |
| Cache/Sessions | Redis | 6380 |
| Metricas | Prometheus | 9091 |
| Dashboards | Grafana | 3005 |

Ver [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) para detalles completos.

## Documentacion

- [Arquitectura](docs/ARCHITECTURE.md) - Diseno y decisiones tecnicas
- [Deployment](docs/DEPLOYMENT.md) - Guia de despliegue local y GCP
- [Migracion a Vertex AI](docs/MIGRATION_VERTEX.md) - De API Key a produccion
- [Demo Results](docs/DEMO_RESULTS.md) - Resultados de pruebas funcionales

## Testing

```bash
# Ejecutar tests
pytest tests/ -v

# Con coverage
pytest tests/ --cov=agents --cov=libs --cov-report=html
```

## Deployment a GCP

```bash
cd infrastructure

# Inicializar Terraform
terraform init

# Desplegar
terraform apply
```

Ver [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) para instrucciones detalladas.

## Observabilidad

### Logs
```bash
# Ver logs de todos los agentes
docker-compose logs -f

# Logs estructurados JSON con correlation IDs
```

### Metricas y Dashboards
| Servicio | URL | Credenciales |
|----------|-----|--------------|
| Prometheus | http://localhost:9091 | - |
| Grafana | http://localhost:3005 | admin / admin |
| RabbitMQ | http://localhost:15673 | guest / guest |

### Endpoints de Observabilidad
```
GET /health   - Health check
GET /metrics  - Prometheus metrics
GET /         - Status info
```

## Variables de Entorno

| Variable | Descripcion | Default |
|----------|-------------|---------|
| `GEMINI_API_KEY` | API Key de Gemini | Requerido |
| `MODEL_NAME` | Modelo Gemini | gemini-flash-lite-latest |
| `USE_VERTEX_AI` | Usar Vertex AI | false |
| `LOG_LEVEL` | Nivel de logs | INFO |
| `LOG_FORMAT` | Formato (json/text) | json |

Ver [.env.example](.env.example) para todas las opciones.

## Requisitos Cumplidos

### Funcionales
- 3 agentes especializados (Coordinator, Document Intel, Deep Research)
- Comunicacion inter-agente asincrona (RabbitMQ)
- Procesamiento de documentos multimodales
- Investigacion profunda con google_search grounding
- Retencion de contexto de documentos

### Tecnicos
- Google ADK v1.23.0
- Gemini con google_search grounding
- Docker + Docker Compose
- Terraform para GCP (Cloud Run, Pub/Sub, Secret Manager)
- Logs estructurados JSON con correlation IDs
- Metricas Prometheus (latencia, tokens, costos)
- Security Guardrails (Prompt Injection detection)

## Licencia

MIT License

---

**Proyecto de Demostración: Arquitectura Multi-Agente con Google ADK**

Sistema de IA modular y escalable diseñado para procesamiento de documentos e investigación profunda, implementado siguiendo las mejores prácticas de desarrollo cloud-native.
