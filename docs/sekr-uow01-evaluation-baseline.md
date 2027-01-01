# SEKR UOW-01 — Línea base de evaluación

Estado: propuesta para revisión. El compilador de contexto y su caso Tenant/Coder siguen intactos.

## Decisión

Antes de añadir un segundo índice de relaciones o recorridos con Neo4j, medir de forma reproducible qué evidencia devuelve la línea base y qué errores puede explicar. La suite inicial es un piloto; no autoriza una decisión de arquitectura.

## Integración con el SEKR actual

Reutilizar el dataset validado y el oráculo separado de `context evaluate`. Mantener el benchmark histórico como prueba de regresión distinta: un archivo modificado en un commit no equivale a evidencia semántica adjudicada. Conservar el resultado de token overlap como control histórico; no presentarlo como FTS5/Qdrant ni como control sin recuperación.

## Contratos propuestos

- **Manifiesto de ejecución**: versión de esquema, SHA del evaluador y de cada corpus, digest de los fixtures, adaptador y versión, parámetros de ranking, presupuesto y configuración de los modelos por rol cuando apliquen. Sin credenciales. Si alguno de los insumos declarados no se puede validar, la corrida se marca no comparable.
- **Caso**: ID estable, pregunta, producto, clase (directa, multisal­to, identidad o aplicabilidad), alcance autorizado, resultado esperado (respuesta o abstención) y referencias a evidencia aceptable por ID y revisión. En multisal­to, representar alternativas como conjuntos de evidencia completos; fragmentos de alternativas distintas no forman una cadena por sí solos.
- **Observación**: IDs/versiones recuperados en orden, etapa y código de error si hay fallo técnico, latencias y conteo de evidencia. No registrar texto restringido en los reportes. El adaptador recibe la pregunta y alcance, nunca el oráculo.
- **Evaluación**: medir cobertura de evidencia y de cadena por separado. Una falla operativa nunca cuenta como abstención. Una etapa no ejecutada no cuenta como aprobada. Sin generación y adjudicación, no reportar exactitud de respuestas.

## Secuencia de implementación

1. Añadir pruebas del manifiesto: reproducibilidad, divergencia de snapshot y referencias inexistentes. Integrar sin cambiar el formato del comando existente.
2. Crear casos sintéticos para demostrar cobertura completa, cadena incompleta, homónimos, evidencia vencida y ausencia genuina de evidencia. Probar el reporte por caso y separar errores técnicos.
3. Revisar 30 casos piloto con AF/QA y separar desarrollo de evaluación antes de ajustar parámetros. Mantener anotaciones privadas fuera del repositorio público.
4. Establecer el comparador FTS5/Qdrant en una fase explícita, con el mismo snapshot y presupuesto que los controles. No atribuir capacidad semántica o rendimiento a adaptadores que no hayan sido medidos.

## Aceptación y no alcance

- Dos corridas del mismo fixture y configuración generan métricas idénticas, excluida telemetría variable.
- Una cadena parcial nunca se reporta como completa; un fallo del recuperador nunca se reporta como no hay evidencia.
- Los controles y el candidato se comparan con el mismo subconjunto y presupuesto; las exclusiones y fallos quedan visibles.
- Sin cambios en MCP productivo, sin Neo4j obligatorio y sin promover contenido no validado.
