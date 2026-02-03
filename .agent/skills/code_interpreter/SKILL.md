---
name: Code Interpreter & Execution
description: Fundamental para probar fragmentos de código del ADK en tiempo real dentro de este proyecto.
---

# Code Interpreter & Execution

Esta habilidad permite la ejecución y validación de fragmentos de código Python, específicamente diseñados para interactuar con el Google Agent Development Kit (ADK).

## Propósito
- Validar lógica de herramientas (Tools) antes de integrarlas en los agentes.
- Probar scripts de configuración y conectividad con microservicios.
- Ejecutar pruebas unitarias rápidas sobre componentes del sistema multi-agente.

## Instrucciones de Uso

Cuando necesites probar un fragmento de código:
1.  **Aislamiento**: Crea un archivo temporal en la raíz del proyecto o en un directorio de pruebas (e.g., `tests/temp_test.py`).
2.  **Preparación de Entorno**: Asegúrate de que las dependencias necesarias (especialmente `google-adk`) estén disponibles en el entorno virtual.
3.  **Ejecución**: Usa el comando `python <path_al_archivo>` para ejecutar el código.
4.  **Captura de Resultados**: Analiza la salida estándar (stdout) y los errores (stderr) para depurar la lógica.

## Ejemplo de Prueba de Tool ADK

```python
from google.adk import Runner
import my_custom_tool

# Simular ejecución de una herramienta
runner = Runner()
result = runner.call(my_custom_tool.handle_request, {"param": "value"})
print(f"Resultado: {result}")
```
