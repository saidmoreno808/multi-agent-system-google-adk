---
name: Architectural Reasoning
description: Analiza la cohesión entre los microservicios y los agentes del sistema multi-agente.
---

# Architectural Reasoning

Esta habilidad proporciona un marco mental para evaluar decisiones arquitectónicas en el sistema multi-agente, asegurando integridad, escalabilidad y cumplimiento de ADK.

## Principios Arquitectónicos
- **Desacoplamiento**: Los agentes deben comunicarse a través de interfaces bien definidas (RabbitMQ, Redis).
- **Consistencia de ADK**: Cada agente (Research, Document, General) debe seguir el patrón de `Agent` y `Runner` de ADK de forma homogénea.
- **Observabilidad Centralizada**: Todos los servicios deben exponer métricas compatibles con Prometheus y Grafana.

## Instrucciones de Uso

Al evaluar un cambio o nueva funcionalidad:
1.  **Análisis de Impacto**: ¿Cómo afecta este cambio a otros agentes o microservicios?
2.  **Flujo de Datos**: Traza el camino de la información desde la solicitud del usuario hasta la persistencia en base de datos.
3.  **Diagramación**: Sugiere o actualiza diagramas de secuencia o arquitectura para reflejar la realidad del sistema.
4.  **Revisión de Cohesión**: Verifica que las herramientas (Tools) sean asignadas al agente correcto según su dominio de responsabilidad.

## Criterios de Evaluación
- ¿Se está duplicando lógica entre agentes?
- ¿La comunicación es puramente asíncrona donde debería serlo?
- ¿Se están siguiendo los límites definidos en `PRUEBA_TECNICA.md`?
