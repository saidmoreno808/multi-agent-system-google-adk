# Arquitectura del Sistema Multi-Agente ADK

## Resumen

Este documento describe la arquitectura del Sistema Multi-Agente basado en Google ADK (Agent Development Kit) y Gemini. El sistema implementa un patron de agentes especializados que colaboran para resolver tareas complejas.

---

## Diagrama de Arquitectura

```
                         ┌─────────────────────┐
                         │      Usuario        │
                         │   (API Request)     │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │    Load Balancer    │
                         │   (Cloud Run/K8s)   │
                         └──────────┬──────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    │               │               │
                    ▼               ▼               ▼
         ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
         │  Coordinator │ │  Document    │ │    Deep      │
         │    Agent     │ │  Intel Agent │ │  Research    │
         │   (8001)     │ │   (8002)     │ │   (8003)     │
         └──────┬───────┘ └──────┬───────┘ └──────┬───────┘
                │                │                │
                └────────┬───────┴────────┬───────┘
                         │                │
              ┌──────────▼──────┐  ┌──────▼──────────┐
              │    RabbitMQ     │  │     Redis       │
              │  (Message Bus)  │  │   (Sessions)    │
              │     :5672       │  │     :6379       │
              └─────────────────┘  └─────────────────┘
                         │
                         ▼
              ┌─────────────────────┐
              │   Gemini API /      │
              │   Vertex AI         │
              └─────────────────────┘
```

---

## Componentes Principales

### 1. Agente Coordinador (Coordinator Agent)

**Puerto:** 8001

**Responsabilidades:**
- Punto de entrada principal del sistema
- Clasificacion de intenciones del usuario
- Delegacion a agentes especializados
- Sintesis de respuestas multiples

**Endpoints:**
| Endpoint | Metodo | Descripcion |
|----------|--------|-------------|
| `/chat` | POST | Procesa mensajes del usuario |
| `/health` | GET | Health check |
| `/metrics` | GET | Metricas Prometheus |

**Tools Disponibles:**
- `deep_research_tool`: Delega investigacion web
- `document_qa_tool`: Delega analisis de documentos

---

### 2. Agente Document Intel

**Puerto:** 8002

**Responsabilidades:**
- Procesamiento de documentos multimodales (PDF, imagenes)
- Extraccion de informacion estructurada
- Analisis y resumen de contenido
- Q&A sobre documentos procesados

**Endpoints:**
| Endpoint | Metodo | Descripcion |
|----------|--------|-------------|
| `/process` | POST | Procesa un documento (file upload) |
| `/query` | POST | Pregunta sobre documento procesado |
| `/health` | GET | Health check |
| `/metrics` | GET | Metricas Prometheus |

**Capacidades Multimodales:**
- PDF: Extraccion de texto y tablas
- Imagenes: Analisis visual con Gemini Vision
- Formatos soportados: PDF, PNG, JPG, WEBP

---

### 3. Agente Deep Research

**Puerto:** 8003

**Responsabilidades:**
- Busqueda de informacion en la web
- Investigacion iterativa profunda
- Verificacion de fuentes
- Sintesis de informacion con citations

**Endpoints:**
| Endpoint | Metodo | Descripcion |
|----------|--------|-------------|
| `/research` | POST | Inicia investigacion sobre un tema |
| `/health` | GET | Health check |
| `/metrics` | GET | Metricas Prometheus |

**Tools Disponibles:**
- `web_search`: Busqueda web via Google Custom Search API

---

## Decisiones de Diseno

### 1. Google ADK como Framework

**Decision:** Usar Google ADK (Agent Development Kit) como framework principal.

**Justificacion:**
- Framework oficial de Google para agentes de IA
- Integracion nativa con Gemini y Vertex AI
- Soporte para tools/function calling
- Manejo de sesiones y contexto built-in
- Path claro de desarrollo a produccion

**Trade-offs:**
- (+) Menor friction con ecosistema Google Cloud
- (+) Actualizaciones automaticas con nuevos modelos
- (-) Vendor lock-in con Google
- (-) Menos flexibilidad que frameworks genericos

---

### 2. RabbitMQ como Message Bus

**Decision:** Usar RabbitMQ para comunicacion asincrona entre agentes.

**Justificacion:**
- Robusto y probado en produccion
- Soporta multiples patrones: pub/sub, work queues, RPC
- Facil de operar y monitorear
- Alternativa: Google Pub/Sub para produccion en GCP

**Trade-offs:**
- (+) Flexibilidad en patrones de comunicacion
- (+) Funciona identico local y en produccion
- (-) Requiere infraestructura adicional
- (-) Mas complejo que HTTP directo

---

### 3. Redis para Sesiones

**Decision:** Usar Redis como almacen de sesiones via ADK SessionService.

**Justificacion:**
- Baja latencia (sub-millisecond)
- Soporte nativo en ADK BaseSessionService
- Facil migracion a Memorystore en GCP
- Persistencia opcional

**Trade-offs:**
- (+) Performance excelente
- (+) Estructura de datos flexibles
- (-) Requiere gestion de memoria
- (-) Clustering complejo para alta disponibilidad

---

### 4. Arquitectura de Microservicios

**Decision:** Cada agente es un microservicio independiente.

**Justificacion:**
- Escalamiento independiente por agente
- Despliegue independiente
- Aislamiento de fallos
- Diferentes requisitos de recursos por agente

**Trade-offs:**
- (+) Escalabilidad granular
- (+) Equipos pueden trabajar independientemente
- (-) Complejidad operacional
- (-) Latencia de red entre servicios

---

## Flujos de Comunicacion

### Flujo 1: Chat Simple

```
Usuario
   │
   │ POST /chat {"message": "Hola"}
   ▼
Coordinator Agent
   │
   │ (Respuesta directa, no requiere delegacion)
   ▼
Usuario recibe respuesta
```

### Flujo 2: Analisis de Documento

```
Usuario
   │
   │ POST /process (file: documento.pdf)
   ▼
Coordinator Agent
   │
   │ Detecta: necesita Document Intel
   │
   │ HTTP POST /process
   ▼
Document Intel Agent
   │
   │ Gemini Vision procesa PDF
   │
   │ Retorna analisis
   ▼
Coordinator Agent
   │
   │ Sintetiza y retorna
   ▼
Usuario recibe analisis
```

### Flujo 3: Investigacion Profunda

```
Usuario
   │
   │ POST /chat {"message": "Investiga tendencias en IA 2024"}
   ▼
Coordinator Agent
   │
   │ Detecta: necesita Deep Research
   │
   │ Invoca deep_research_tool
   ▼
Deep Research Agent
   │
   │ web_search("tendencias IA 2024")
   │ web_search("AI trends report 2024")
   │
   │ Sintetiza resultados
   ▼
Coordinator Agent
   │
   │ Combina y presenta
   ▼
Usuario recibe reporte
```

### Flujo 4: Colaboracion Document + Research (Avanzado)

```
Usuario
   │
   │ POST /process (file: reporte_financiero.pdf)
   │ + mensaje: "Analiza y busca contexto de mercado"
   ▼
Coordinator Agent
   │
   ├──────────────────────┬───────────────────────┐
   │                      │                       │
   ▼                      ▼                       │
Document Intel      RabbitMQ                      │
   │               (Notifica temas)               │
   │                      │                       │
   │                      ▼                       │
   │               Deep Research                  │
   │               (Investiga temas)              │
   │                      │                       │
   └──────────────────────┴───────────────────────┘
                          │
                          ▼
                   Coordinator Agent
                          │
                          │ Sintetiza ambos resultados
                          ▼
                   Usuario recibe
                   analisis comprehensivo
```

---

## Observabilidad

### Logs Estructurados

Todos los logs usan formato JSON con correlation IDs:

```json
{
  "timestamp": "2024-01-15T10:30:00.000Z",
  "level": "INFO",
  "message": "Processing chat request",
  "module": "main",
  "correlation_id": "abc-123-def-456",
  "component": "coordinator_agent"
}
```

### Metricas Prometheus

| Metrica | Tipo | Descripcion |
|---------|------|-------------|
| `agent_request_latency_seconds` | Histogram | Latencia por endpoint |
| `gemini_api_calls_total` | Counter | Llamadas a Gemini API |
| `gemini_tokens_total` | Counter | Tokens consumidos |
| `gemini_estimated_cost_usd` | Counter | Costo estimado |
| `agent_errors_total` | Counter | Errores por tipo |

### Dashboard Grafana

- Token Consumption Rate (tokens/sec por agente)
- Average Request Latency (P50, P95, P99)
- API Call Success Rate
- Estimated Costs

---

## Seguridad

### Guardrails Implementados

1. **Prompt Injection Detection**
   - Patrones regex para detectar intentos de inyeccion
   - Bloqueo de requests maliciosas

2. **PII Redaction**
   - Deteccion de emails y telefonos
   - Redaccion automatica en outputs

3. **Container Security**
   - Usuario non-root en Docker
   - Imagen base minimalista (python:3.11-slim)

### Autenticacion

- **Desarrollo:** API Keys en variables de entorno
- **Produccion:** Service Accounts con IAM en GCP

---

## Escalabilidad

### Horizontal

- Cada agente puede escalar independientemente
- Cloud Run maneja auto-scaling basado en requests
- Redis Cluster para sesiones distribuidas

### Vertical

- Configuracion de recursos por agente en Terraform
- Memory limits diferenciados (Document Intel necesita mas)

---

## Siguiente Pasos

1. Implementar circuit breaker para llamadas inter-agente
2. Agregar caching de respuestas con TTL
3. Implementar rate limiting por usuario
4. Agregar tracing distribuido con OpenTelemetry
