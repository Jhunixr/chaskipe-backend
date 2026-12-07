# Evidencia del laboratorio ChaskiPe

Pruebas del 6 de diciembre de 2026 en Docker Desktop, con PostgreSQL 16 y
datos exclusivos del laboratorio. La rama base coincide con GitHub en
`bf5358c`. Horas de los logs en UTC.

| Criterio | Prueba ejecutada | Resultado observado |
|---|---|---|
| 1, compatibilidad | Suite base con persistencia en memoria; suite final contra PostgreSQL aislado | Base: 60 aprobadas y 3 omitidas por falta de base aislada en esa ejecución. Final: 65 aprobadas, incluidas las 3 pruebas PostgreSQL y 2 de observabilidad |
| 1, compatibilidad | Comparación del documento OpenAPI de la rama base con el de la API instrumentada | Esquemas idénticos con el token de métricas activado |
| 2, métricas | 25 solicitudes reales al proxy, consulta de salud, dashboard y targets | PostgreSQL activo. Prometheus marcó `api:8000` y `api-replica:8000` como `up`. La API de Grafana devolvió el dashboard provisionado y sus 8 paneles. `promtool` validó 11 reglas y `/ops/metrics` devolvió 401 sin token |
| 2, eventos | Consulta a una ruta válida y una inexistente; comprobación de los logs y pruebas automatizadas | 200 y 404 observados. En pruebas, el log estructurado clasificó niveles INFO, WARNING y ERROR y omitió valores de parámetros y query strings |
| 2–3, alerta y recuperación | Detener PostgreSQL en el laboratorio, consultar frases y restablecer el servicio | 17:55:10 UTC: la consulta pasó de 200 a 500. Los logs emitieron `ERROR postgres_unavailable`. A las 17:56:39 UTC se observó `PostgresNoDisponible` crítica activa. Se reinició PostgreSQL, la API volvió a 200 y a las 17:58:00 UTC Prometheus informó cero alertas activas con ese nombre |
| 4, copias | Backups con intervalo de laboratorio de 30 s | Logs `backup_completed` a las 17:51:27, 17:51:57 y 17:52:28 UTC, sin intervención entre ejecuciones |
| 4, restauración | Restaurar `backup-20261206T175258Z` en contenedor sin red | `db.dump: OK`, SQL ejecutado correctamente, una cuenta de prueba recuperada y `restore_completed` a las 17:53:25 UTC. Duración del script: 10 s |
| 4, redundancia | Detener la API principal y consultar frases por el proxy | HTTP 200 antes y durante la falla. Prometheus devolvió `api:8000 up=0` y `api-replica:8000 up=1`. Después se reinició la API principal |

## Qué falta para la exposición

- Vincular la lista oficial de observaciones APF3 con sus correcciones.
- Repetir el flujo con Flutter y capturar el dashboard, el log y la alerta en vivo.
- Configurar el tablero (Project) de GitHub con los Issues registrados.
- Los incidentes ya están publicados en los Issues de `app-chaskipe`
  (registro único para backend y app); ver [el informe](informe-expo.md).
- Validar backup, restauración aislada y medidas de redundancia con el
  responsable de la VPS. La prueba local solo cubrió la pérdida de una API.
- Capturar las imágenes de los escenarios con la hora visible. Los
  resultados anteriores se obtuvieron por CLI y por las APIs del laboratorio.

Consulta [Operación de ChaskiPe](operacion.md) para reproducir los escenarios.

## Borrador de Issue

**Título:** [Simulacro][P3] Caída controlada de PostgreSQL en ChaskiPe

**Alcance:** laboratorio local con datos de prueba. Impacto bajo y urgencia
alta durante la sesión de validación, prioridad P3. La asignación en GitHub
queda pendiente.

**Detección y causa:** el 6 de diciembre de 2026 a las 12:55 de Lima, se apagó
deliberadamente la base de laboratorio. Una solicitud de frases pasó de 200
a 500, y Prometheus activó la alerta de PostgreSQL.

**Resolución y validación:** se reinició la base. La misma solicitud devolvió
200 y Prometheus dejó de mostrar la alerta activa a las 12:58 de Lima.
Simulacro resuelto. Adjuntar las capturas al publicarlo si se repite en vivo.
