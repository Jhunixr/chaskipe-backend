# ChaskiPe: evidencias para la rúbrica del Proyecto Final

Curso Integrador II: Sistemas. Cada criterio vale 5 puntos. Esta página
reúne qué se implementó, dónde está la evidencia y qué captura tomar
durante la exposición.

## 1. Levantamiento de observaciones APF3 y versión final

| Observación del APF3 | Corrección | Evidencia |
|---|---|---|
| _(completar con la lista oficial del docente)_ | | |

Estado de la versión final:

- API en producción: `https://chaskipe-161-132-53-85.sslip.io/health`
  responde `{"status":"ok","version":"0.11.0","persistence":"postgresql"}`.
- Backend: 65 pruebas automáticas (62 + 3 contra PostgreSQL).
- App Flutter: [PR #1 de app-chaskipe](https://github.com/Jhunixr/app-chaskipe/pull/1)
  (sincronización sin conexión y token cifrado).

## 2. Monitoreo y gestión de eventos

| Elemento | Implementación |
|---|---|
| Herramienta | Prometheus 3.5 + Grafana 12 (`ops/compose.yml`) |
| Métricas | `/ops/metrics` con token: peticiones por estado, latencia (histograma), CPU, RAM, uptime, PostgreSQL arriba/abajo |
| Umbrales | Tabla normal / advertencia / crítico en [operacion.md](operacion.md#monitoreo); 11 reglas en `ops/alerts.yml` |
| Tipos de evento | `INFO` (2xx y arranque), `WARNING` (4xx y peticiones lentas > 0.5 s), `ERROR` (5xx y PostgreSQL caído), en JSON con `request_id` |
| Correlación | Cabecera `X-Request-ID` en cada respuesta, igual al `request_id` del log |

Capturas: dashboard «ChaskiPe · FastAPI» con tráfico y la hora visible;
logs con un `INFO`, un `WARNING` y un `ERROR`; Prometheus → Alerts.

## 3. Gestión de incidentes

Proceso: detectar → registrar → clasificar → impacto/urgencia → prioridad
(P1–P4) → asignar → diagnosticar → resolver → validar → cerrar. La matriz
está en [operacion.md](operacion.md#incidentes-en-github).

Herramienta: GitHub Issues (registro único en `Jhunixr/app-chaskipe`), con
etiquetas `incidente`, `simulacro`, `prioridad:P1`–`P4` y `servicio:*`.

| Issue | Prioridad | Estado |
|---|---|---|
| #2 Simulacro: caída de PostgreSQL | P3 | Cerrado |
| #3 Simulacro: caída de una instancia de la API | P4 | Cerrado |
| #4 Mensajes de la API sin ñ | P4 | Resuelto en este PR |
| #5 `request_id` no llega al cliente | P4 | Resuelto en este PR |
| #6 Cambios sin conexión no se reintentan | P3 | En validación (PR #1 de la app) |
| #7 Token de sesión sin cifrar | P3 | En validación (PR #1 de la app) |
| #8 Detección de manos en el hilo de interfaz | P3 | Pendiente |

Capturas: la lista de Issues con sus etiquetas, un Issue cerrado con su
línea de tiempo y el tablero del Project.

## 4. Continuidad del servicio

| Elemento | Implementación | Evidencia |
|---|---|---|
| Plan de recuperación | RPO 24 h, RTO objetivo 60 min y procedimiento paso a paso en [operacion.md](operacion.md#continuidad-y-recuperación) | Documento |
| Backups automatizados | `pg_dump` programado, verificación con `pg_restore --list` y SHA-256, retención de 14 días | Logs `backup_completed` cada 30 s en el laboratorio |
| Prueba de restauración | Contenedor sin red con un PostgreSQL desechable | `restore_completed` en 10 s; datos recuperados |
| Alta disponibilidad | Dos instancias de la API detrás de nginx con reintento | HTTP 200 con la API principal caída (Issue #3) |

Capturas: logs de dos backups automáticos, salida de `restore-drill` y el
proxy respondiendo 200 mientras Prometheus marca una instancia caída.

## Guion de la demo (unos 10 minutos)

Los comandos de cada paso están en [operacion.md](operacion.md#laboratorio-y-evidencia).

1. Levantar el laboratorio (`docker @lab up -d --build --wait`) **antes** de
   entrar a la exposición; tarda unos minutos.
2. Mostrar la app conectada a producción y una seña reconocida.
3. Enviar tráfico (bucle de 25 peticiones) y mostrar el dashboard.
4. Detener `db`: mostrar el 500, el log `ERROR` y la alerta crítica; luego
   levantarla y mostrar la recuperación.
5. Detener `api`: el proxy sigue respondiendo 200.
6. Mostrar los backups y ejecutar `restore-drill`.
7. Cerrar con los Issues y el tablero.
