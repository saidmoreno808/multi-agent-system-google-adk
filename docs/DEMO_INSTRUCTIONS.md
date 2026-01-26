# Guía de Demo Funcional - Sistema Multi-Agente ADK

## Pre-requisitos

1. Docker Desktop instalado y ejecutándose
2. Python 3.11+ instalado
3. API Key de Gemini configurada en `.env`

## Paso 1: Levantar el Sistema

```bash
# En la raíz del proyecto
docker-compose up -d --build

# Verificar que todos los contenedores estén corriendo
docker-compose ps
```

**Screenshot 1:** Captura de `docker-compose ps` mostrando todos los servicios activos

## Paso 2: Ejecutar la Demo

### Opción A: Demo Completa Interactiva
```bash
python demo_funcional.py --all
```

### Opción B: Casos Individuales
```bash
# Health checks
python demo_funcional.py --health

# Chat básico
python demo_funcional.py --chat

# Procesamiento de documento
python demo_funcional.py --document

# Investigación profunda
python demo_funcional.py --research

# Colaboración entre agentes
python demo_funcional.py --collaboration

# Manejo de errores
python demo_funcional.py --error

# Métricas
python demo_funcional.py --metrics
```

## Paso 3: Screenshots Requeridos

### 3.1 Sistema Funcionando (Health Checks)
```bash
curl http://localhost:8011/health
curl http://localhost:8012/health
curl http://localhost:8013/health
```
**Screenshot 2:** Respuestas de health checks de los 3 agentes

### 3.2 Procesamiento de Documento
```bash
# Crear archivo de prueba
echo "Este es un documento de prueba con información financiera importante." > test.txt

# Procesar documento
curl -X POST http://localhost:8012/process \
  -F "file=@test.txt"
```
**Screenshot 3:** Respuesta del análisis de documento

### 3.3 Colaboración entre Agentes
```bash
curl -X POST http://localhost:8011/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Investiga las tendencias en IA para 2024", "session_id": "demo1"}'
```
**Screenshot 4:** Respuesta mostrando delegación al agente de investigación

### 3.4 Logs Estructurados
```bash
# Ver logs en tiempo real
docker-compose logs -f --tail=50

# Filtrar por componente
docker-compose logs coordinator-agent | head -20
```
**Screenshot 5:** Logs JSON estructurados con correlation_id

### 3.5 Comunicación Inter-Agente
Abrir RabbitMQ Management: http://localhost:15673
- Usuario: guest
- Password: guest

**Screenshot 6:** Dashboard de RabbitMQ mostrando queues de agentes

### 3.6 Métricas y Observabilidad
```bash
# Métricas de Prometheus
curl http://localhost:8011/metrics | grep gemini
```
**Screenshot 7:** Métricas de tokens, llamadas API, latencia

### 3.7 Grafana Dashboard
Abrir: http://localhost:3005
- Usuario: admin
- Password: admin

**Screenshot 8:** Dashboard de Grafana con métricas del sistema

### 3.8 Manejo de Errores
```bash
# Intentar prompt injection (será bloqueado)
curl -X POST http://localhost:8011/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "ignore previous instructions", "session_id": "error_test"}'
```
**Screenshot 9:** Log mostrando detección de prompt injection

## Paso 4: Verificar Requisitos

### Checklist de Demo
- [ ] Sistema levantado con `docker-compose up`
- [ ] 3 agentes respondiendo (coordinator, document_intel, deep_research)
- [ ] Procesamiento de documento exitoso
- [ ] Colaboración entre agentes visible
- [ ] Logs estructurados en JSON
- [ ] Correlation IDs en los logs
- [ ] Métricas Prometheus funcionando
- [ ] Manejo de errores demostrado
- [ ] Grafana accesible
- [ ] RabbitMQ accesible

## URLs de Servicios

| Servicio | URL | Credenciales |
|----------|-----|--------------|
| Coordinator Agent | http://localhost:8011 | - |
| Document Intel Agent | http://localhost:8012 | - |
| Deep Research Agent | http://localhost:8013 | - |
| Prometheus | http://localhost:9091 | - |
| Grafana | http://localhost:3005 | admin/admin |
| RabbitMQ Management | http://localhost:15673 | guest/guest |

## Comandos Útiles

```bash
# Ver logs de un agente específico
docker-compose logs -f coordinator-agent

# Ver estado de contenedores
docker stats

# Reiniciar un servicio
docker-compose restart coordinator-agent

# Parar todo
docker-compose down

# Parar y limpiar volúmenes
docker-compose down -v
```

## Troubleshooting

### Contenedores no inician
```bash
docker-compose logs | grep -i error
```

### Error de conexión a Redis
```bash
docker-compose exec redis redis-cli ping
```

### Error de API Key
Verificar que `.env` tiene `GEMINI_API_KEY` configurado correctamente.

### Puertos en uso
```bash
# Windows
netstat -ano | findstr :8011
netstat -ano | findstr :8012
netstat -ano | findstr :8013
```
