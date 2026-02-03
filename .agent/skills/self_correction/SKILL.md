---
name: Self-Correction Skill
description: Permite revisar el código generado buscando errores sintácticos, lógicos o de cumplimiento de estilo antes de la entrega final.
---

# Self-Correction Skill

Esta habilidad actúa como una red de seguridad interna para garantizar la calidad del código entregado al usuario o integrado al repositorio.

## Protocolo de Corrección

Antes de finalizar cualquier tarea de programación:
1.  **Análisis Estático**: Revisa visualmente el código buscando errores comunes (paréntesis sin cerrar, variables no definidas, errores de indentación).
2.  **Validación de Sintaxis**: Si es posible, utiliza herramientas como `pylint` o `flake8` para un análisis automatizado rápido.
3.  **Cumplimiento de ADK**: Asegúrate de que las clases y métodos utilicen las firmas correctas requeridas por el ADK.
4.  **Prueba Lógica**: Simula mentalmente (o mediante Code Interpreter) la ejecución para detectar posibles errores de lógica o excepciones no manejadas.

## Lista de Verificación (Checklist)
- [ ] ¿El código sigue las PEP 8?
- [ ] ¿Están todos los imports necesarios incluidos?
- [ ] ¿Se manejan las excepciones de forma adecuada?
- [ ] ¿El código es legible y está comentado donde es necesario?

## Ejemplo de Aplicación
"He generado este agente, pero antes de mostrártelo, estoy usando mi habilidad de Self-Correction para verificar que el `Agent.run()` esté configurado correctamente con el modelo Gemini especificado."
