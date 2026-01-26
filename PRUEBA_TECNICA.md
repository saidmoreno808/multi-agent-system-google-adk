# Prueba Técnica: Sistema Multi-Agente con Google ADK

## 🎯 Objetivo

Diseñar e implementar un sistema de inteligencia artificial basado en arquitectura multi-agente que demuestre capacidades avanzadas de procesamiento, investigación y colaboración entre agentes especializados.

## 📋 Contexto

Nuestra empresa necesita un sistema de IA que pueda manejar consultas complejas que requieren:
- Procesamiento de documentos multimodales (PDFs, imágenes, hojas de cálculo)
- Investigación profunda en múltiples fuentes
- Síntesis de información de diferentes dominios
- Respuestas contextuales y coherentes

El sistema debe ser escalable, production-ready, y desplegable en la nube.

## 🎓 Desafío

Debes diseñar y construir un sistema multi-agente que cumpla con los siguientes requisitos.

## 📝 Requisitos Funcionales

### 1. Arquitectura Multi-Agente

Implementar **al menos 3 agentes especializados**:

1. **Agente General/Coordinador**
   - Punto de entrada del sistema
   - Debe clasificar intenciones de usuarios
   - Debe decidir qué agentes invocar
   - Debe sintetizar respuestas de múltiples agentes

2. **Agente de Procesamiento de Documentos**
   - Debe procesar PDFs, imágenes, y otros formatos
   - Debe extraer información estructurada
   - Debe generar resúmenes y análisis
   - Capacidades multimodales requeridas

3. **Agente de Investigación (Deep Research)**
   - Debe buscar información en múltiples fuentes
   - Debe verificar y sintetizar información
   - Debe proporcionar referencias y citations
   - Investigación iterativa profunda

### 2. Comunicación Inter-Agente

Los agentes deben poder:
- **Comunicarse entre sí** de manera asíncrona
- **Compartir contexto** de conversaciones
- **Colaborar** en tareas complejas

**Ejemplo esperado**:
```
Usuario sube un documento técnico
→ Agente de Documentos procesa y extrae temas clave
→ Agente de Documentos notifica al Agente de Investigación
→ Agente de Investigación profundiza en los temas extraídos
→ Agente General sintetiza ambos resultados
→ Usuario recibe análisis comprehensivo
```

### 3. Tecnologías Requeridas

**Obligatorias**:
- ✅ **Google ADK (Agent Development Kit)** para implementación de agentes
- ✅ **Gemini** como modelo de IA (puede usar API key gratuita para desarrollo)
- ✅ **Docker** - Sistema completamente containerizado
- ✅ **Terraform** - Infraestructura como código para GCP
- ✅ **Google Cloud Platform** - Arquitectura cloud-native

**Libertad de elección**:
- Message bus/queue system (Pub/Sub, RabbitMQ, etc.)
- Context store (Firestore, Redis, PostgreSQL, etc.)
- API framework (FastAPI, Flask, etc.)
- Cualquier otra tecnología que consideres apropiada

### 4. Preparación para Producción

El sistema debe estar **preparado para migrar** de Gemini API Key (gratis) a Vertex AI (producción):
- Diseño que permita cambiar entre backends
- Sin necesidad de reescribir código de agentes
- Documentación del proceso de migración

### 5. Infraestructura

Debes proporcionar:
- ✅ Configuración de Docker completa
- ✅ Código Terraform para desplegar en GCP
- ✅ Sistema debe poder levantarse localmente con `docker-compose up`
- ✅ Sistema debe poder desplegarse a GCP con Terraform

**Servicios GCP esperados** (mínimo):
- GKE o Cloud Run para los agentes
- Algún sistema de mensajería
- Almacenamiento de contexto
- Secret Manager para API keys

### 6. Observabilidad, Logs y Métricas

El sistema debe tener **visibilidad completa** de todo lo que sucede. Este es un requisito crítico para producción.

#### Logs Requeridos:
- ✅ **Logs estructurados** (JSON format recomendado)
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

#### Métricas a Implementar:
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

#### Implementación Esperada:
- Logs a stdout/stderr (para captura por Docker/K8s)
- Formato estructurado para fácil parsing
- Levels apropiados (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- Rotación de logs considerada
- Dashboard o manera de visualizar métricas (puede ser simple)

**Justificación Requerida**:
Documenta **por qué** elegiste las herramientas/approach específico para observabilidad.

## 🚀 Entregables

### 1. Código Fuente (Obligatorio)

```
tu-proyecto/
├── agents/                 # Código de los agentes
├── shared/                 # Código compartido
├── infrastructure/         # Terraform configs
├── docker/                # Dockerfiles
├── tests/                 # Tests (al menos básicos)
├── docker-compose.yml     # Para desarrollo local
└── README.md              # Instrucciones de uso
```

### 2. Documentación (Obligatorio)

Debes documentar:

**a) Arquitectura del Sistema**
- Diagrama de arquitectura
- Decisiones de diseño y **por qué las tomaste**
- Flujos de comunicación entre agentes
- Trade-offs considerados

**b) Guía de Deployment**
- Cómo levantar el sistema localmente
- Cómo deployar a GCP
- Variables de entorno requeridas

**c) Explicación de Migración a Vertex AI**
- Cómo migrarias de API Key a Vertex AI
- Qué cambios serían necesarios
- Estrategia de deployment sin downtime

### 3. Demo Funcional (Obligatorio)

Debes demostrar:
- ✅ Sistema funcionando localmente
- ✅ Al menos 2 casos de uso:
  1. Procesamiento de un documento
  2. Colaboración entre agentes (documento + research)
- ✅ **Logs visibles** que muestren:
  - Comunicación inter-agente
  - Flujo completo de la request
  - Métricas capturadas (llamadas API, tiempos, etc.)
  - Manejo de errores (simula un error para mostrar logging)

### 4. Tests (Deseable)

- Tests unitarios de componentes críticos
- Al menos un test de integración inter-agente

---

## 📞 Contacto

Para preguntas o clarificaciones durante la prueba, no dudes en contactarnos.

---

**¡Buena suerte! Esperamos ver tu solución. 🚀**
