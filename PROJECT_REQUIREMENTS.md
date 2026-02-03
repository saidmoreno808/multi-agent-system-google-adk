# Requisitos Técnicos del Proyecto
## Sistema Multi-Agente con Google ADK

## 🎯 Objetivo

Diseñar e implementar un sistema de inteligencia artificial basado en arquitectura multi-agente que demuestre capacidades avanzadas de procesamiento, investigación y colaboración entre agentes especializados.

## 📋 Contexto

Este proyecto presenta un sistema de IA que puede manejar consultas complejas que requieren:
- Procesamiento de documentos multimodales (PDFs, imágenes, hojas de cálculo)
- Investigación profunda en múltiples fuentes
- Síntesis de información de diferentes dominios
- Respuestas contextuales y coherentes

El sistema es escalable, production-ready, y desplegable en la nube.

## 🎓 Características Implementadas

El sistema implementa los siguientes componentes clave.

## 📝 Requisitos Funcionales

### 1. Arquitectura Multi-Agente

Implementa **3 agentes especializados**:

1. **Agente General/Coordinador**
   - Punto de entrada del sistema
   - Clasifica intenciones de usuarios
   - Decide qué agentes invocar
   - Sintetiza respuestas de múltiples agentes

2. **Agente de Procesamiento de Documentos**
   - Procesa PDFs, imágenes, y otros formatos
   - Extrae información estructurada
   - Genera resúmenes y análisis
   - Capacidades multimodales implementadas

3. **Agente de Investigación (Deep Research)**
   - Busca información en múltiples fuentes
   - Verifica y sintetiza información
   - Proporciona referencias y citations
   - Investigación iterativa profunda

### 2. Comunicación Inter-Agente

Los agentes implementan:
- **Comunicación asíncrona** entre agentes
- **Contexto compartido** de conversaciones
- **Colaboración** en tareas complejas

**Flujo implementado**:
```
Usuario sube un documento técnico
→ Agente de Documentos procesa y extrae temas clave
→ Agente de Documentos notifica al Agente de Investigación
→ Agente de Investigación profundiza en los temas extraídos
→ Agente General sintetiza ambos resultados
→ Usuario recibe análisis comprehensivo
```

### 3. Tecnologías Implementadas

**Stack tecnológico**:
- ✅ **Google ADK (Agent Development Kit)** v1.23.0 para implementación de agentes
- ✅ **Gemini** como modelo de IA (con google_search grounding)
- ✅ **Docker** - Sistema completamente containerizado
- ✅ **Terraform** - Infraestructura como código para GCP
- ✅ **Google Cloud Platform** - Arquitectura cloud-native

**Infraestructura de soporte**:
- RabbitMQ para message bus/queue system
- Redis para context store
- FastAPI como API framework

### 4. Arquitectura Production-Ready

El sistema está **diseñado para migrar** de Gemini API Key (desarrollo) a Vertex AI (producción):
- Diseño que permite cambiar entre backends
- Sin necesidad de reescribir código de agentes
- Documentación del proceso de migración incluida

### 5. Infraestructura

Incluye:
- ✅ Configuración de Docker completa
- ✅ Código Terraform para desplegar en GCP
- ✅ Sistema levantable localmente con `docker-compose up`
- ✅ Sistema desplegable a GCP con Terraform

**Servicios GCP implementados**:
- Cloud Run para los agentes
- Pub/Sub para mensajería
- Almacenamiento de contexto
- Secret Manager para API keys

### 6. Observabilidad, Logs y Métricas

El sistema tiene **visibilidad completa** de todo lo que sucede.

#### Logs Implementados:
- ✅ **Logs estructurados** (JSON format)
- ✅ **Logs de cada agente** con:
  - Requests recibidos y responses enviados
  - Decisiones tomadas (qué agente invocar, por qué)
  - Errores y excepciones con stack traces
  - Tiempos de procesamiento
- ✅ **Logs de comunicación inter-agente**:
  - Mensajes enviados y recibidos
  - IDs de correlación para tracking end-to-end
  - Estado de mensajes (pending, processing, completed, failed)

#### Trazabilidad (Tracing):
- ✅ **Correlation IDs** en todas las operaciones
- ✅ Capacidad de seguir una request desde entrada hasta salida
- ✅ Timestamps en cada paso del proceso
- ✅ Tracking de qué agentes participaron en cada request

#### Métricas Implementadas:
- ✅ **Performance**:
  - Latencia por agente (P50, P95, P99)
  - Tiempo de procesamiento de documentos
  - Tiempo de research queries
  - Throughput (requests/segundo)
- ✅ **Uso de IA**:
  - Llamadas a Gemini API por agente
  - Tokens consumidos (input/output)
  - Costos estimados
  - Tasa de errores en llamadas a IA
- ✅ **Confiabilidad**:
  - Success rate por agente
  - Error rate (por tipo de error)
  - Retries y timeouts
  - Disponibilidad del sistema
- ✅ **Recursos**:
  - Uso de CPU/memoria por agente
  - Tamaño de mensajes en queue
  - Conexiones activas

#### Implementación:
- Logs a stdout/stderr (para captura por Docker/K8s)
- Formato estructurado para fácil parsing
- Levels apropiados (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- Dashboard Grafana para visualización de métricas
- Prometheus para recolección de métricas

## 🚀 Componentes del Proyecto

### 1. Código Fuente

```
proyecto/
├── agents/                 # Código de los agentes
├── libs/shared/           # Código compartido
├── infrastructure/        # Terraform configs
├── docker/                # Dockerfiles
├── tests/                 # Tests
├── docker-compose.yml     # Para desarrollo local
└── README.md              # Instrucciones de uso
```

### 2. Documentación

**Documentación incluida**:

**a) Arquitectura del Sistema**
- Diagrama de arquitectura
- Decisiones de diseño y justificaciones
- Flujos de comunicación entre agentes
- Trade-offs considerados

**b) Guía de Deployment**
- Cómo levantar el sistema localmente
- Cómo deployar a GCP
- Variables de entorno requeridas

**c) Migración a Vertex AI**
- Proceso de migración de API Key a Vertex AI
- Cambios necesarios
- Estrategia de deployment sin downtime

### 3. Demostración Funcional

El sistema demuestra:
- ✅ Funcionamiento local
- ✅ Casos de uso implementados:
  1. Procesamiento de un documento
  2. Colaboración entre agentes (documento + research)
- ✅ **Logs visibles** que muestran:
  - Comunicación inter-agente
  - Flujo completo de la request
  - Métricas capturadas (llamadas API, tiempos, etc.)
  - Manejo de errores

### 4. Tests

- Tests unitarios de componentes críticos
- Tests de integración inter-agente

---

## 📞 Uso del Sistema

Para instrucciones de uso, ver:
- [README.md](README.md) - Guía de inicio rápido
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) - Despliegue completo
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) - Arquitectura detallada

---

**Sistema de demostración de arquitectura multi-agente con Google ADK**
