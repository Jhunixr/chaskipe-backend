# Operación de ChaskiPe

## Diagnóstico y rúbrica

El clon de `backend-python` contiene FastAPI, Uvicorn, SQLAlchemy, PostgreSQL
con psycopg, Alembic y autenticación JWT. `start.sh` aplica migraciones antes
de iniciar un worker. Los routers bajo `/api/v1` cubren autenticación, perfil,
preferencias, historial, frases, señas, reportes y dataset. El backend guarda
las muestras en disco; PostgreSQL conserva sus metadatos. Este repositorio no
realiza inferencia. La arquitectura de Flutter no se puede verificar desde
este clon. En desarrollo, `/health` puede señalar persistencia en memoria.

La versión base `bf5358c` trae Dockerfile y documenta Dokploy y autodespliegue
desde `backend-python`. El clon base carecía de Compose, workflows,
monitoreo externo y automatización de backups versionados. Se desconoce si
existen servicios equivalentes fuera del repositorio.

| Criterio (5 pts c/u) | Trabajo en esta rama | Evidencia necesaria |
|---|---|---|
| APF3 y versión final | Inventario del backend; falta la lista de observaciones y verificar Flutter | Relacionar cada observación con su corrección, revisar versión desplegada y entregar informe |
| Monitoreo y eventos | Métricas con token, dashboard, umbrales y eventos estructurados | Capturar dashboard, alerta y logs con tráfico real; repetir con Flutter |
| Incidentes | Proceso, matriz y plantilla de Issue | Mostrar registro, responsable, diagnóstico, resolución y validación en GitHub |
| Continuidad | Backups con verificación, restauración aislada y laboratorio de dos APIs | Mostrar backup programado, restauración y caída de una réplica; acordar alcance del VPS |

## Monitoreo

FastAPI emite métricas con un middleware ASGI. Prometheus las recoge cada 30 s
y evalúa reglas cada 15 s. Grafana visualiza disponibilidad, uptime, peticiones
por estado, latencia, CPU y RAM del proceso (RAM en Linux), y la respuesta de
PostgreSQL a `SELECT 1`. El endpoint de métricas queda fuera de OpenAPI y
requiere un token independiente de los JWT. Los contadores abarcan un worker;
Prometheus debe consultar cada instancia por separado.

Prometheus y Grafana cubren series, alertas y visualización. Uptime Kuma sería
útil para comprobar la VPS desde otro servidor. Node Exporter mediría CPU,
memoria y disco del host. No se requieren para observar el proceso ni el
PostgreSQL de este laboratorio. Loki almacenaría logs y Sentry ayudaría a
seguir excepciones; se pueden evaluar si la operación necesita búsqueda
centralizada. La retención de Prometheus está limitada a 7 días o 512 MB.
En Dokploy configura rotación del log de contenedor, por ejemplo
`max-size=10m` y `max-file=3` si el driver es `json-file`.

Busca `chaskipe.events` en el log de API. Cada evento HTTP contiene fecha UTC,
nivel, tipo, servicio, identificador, plantilla de ruta, estado y duración.
`INFO` identifica el inicio y las respuestas exitosas; `WARNING` las
respuestas 4xx y las lentas; `ERROR` los errores internos y la pérdida de
PostgreSQL detectada en un scrape. El evento estructurado evita URLs con
valores, cuerpos y cabeceras. Para una sesión de exposición se pueden
desactivar los logs de acceso de Uvicorn si se van a mostrar peticiones reales
que contengan datos privados en la URL.

| Indicador | Normal | Advertencia | Crítico |
|---|---|---|---|
| Disponibilidad de API / PostgreSQL | 1 | Una API cae durante 1 min con otra activa | Todas las API caen o PostgreSQL deja de responder durante 1 min |
| p95 HTTP | ≤ 500 ms | > 500 ms y ≤ 2 s durante 2 min | > 2 s durante 2 min |
| Tasa HTTP 5xx | ≤ 1 % | > 1 % y ≤ 2 % durante 2 min | > 2 % durante 2 min |
| CPU del proceso | ≤ 0.8 núcleos | > 0.8 y ≤ 0.95 durante 5 min | > 0.95 durante 5 min |
| RAM del proceso | ≤ 256 MiB | > 256 y ≤ 384 MiB durante 5 min | > 384 MiB durante 5 min |

Valores iniciales ajustables en `ops/alerts.yml`; latencia y errores requieren
al menos 20 solicitudes en 5 minutos para evitar que una petición aislada
dispare una alerta. `CHASKIPE_SLOW_SECONDS` controla el aviso de una solicitud
individual. Usa **Alerts** de Prometheus para detectar reglas activas y
registrarlas manualmente. Estos valores requieren calibración con una línea
base del VPS y capacidad acordada; el laboratorio verifica el mecanismo.

## Laboratorio y evidencia

Desde PowerShell en la raíz, con Docker Desktop, prepara los archivos locales
(si ya existen, conserva los valores). El usuario y contraseña `demo` sirven
solo para la base aislada en el equipo.

```powershell
New-Item -ItemType Directory ops/secrets,ops/backups -Force | Out-Null
if (!(Test-Path ops/secrets/metrics-token)) {
  Set-Content ops/secrets/metrics-token ([guid]::NewGuid().ToString('N')+[guid]::NewGuid().ToString('N')) -NoNewline -Encoding ascii
}
if (!(Test-Path ops/secrets/pgpass)) {
  Set-Content ops/secrets/pgpass 'db:5432:chaskipe_demo:demo:demo' -Encoding ascii
}
if (!(Test-Path ops/.env.backup)) {
  Copy-Item ops/.env.backup.example ops/.env.backup
  (Get-Content ops/.env.backup) -replace 'BACKUP_INTERVAL_SECONDS=86400','BACKUP_INTERVAL_SECONDS=30' |
    Set-Content ops/.env.backup -Encoding ascii
}
$env:GRAFANA_ADMIN_PASSWORD = [guid]::NewGuid().ToString('N')
$env:CHASKIPE_DEMO_JWT_SECRET = [guid]::NewGuid().ToString('N')+[guid]::NewGuid().ToString('N')
$env:CHASKIPE_DEMO_PORT = '18080'
$env:CHASKIPE_TARGET_FILE = './targets.ha.yml'
$lab = @('compose','-p','chaskipe-rubrica','-f','ops/compose.yml','-f','ops/compose.demo.yml','--profile','ha','--profile','backup')
docker @lab up -d --build --wait
```

Grafana abre en `http://127.0.0.1:3000` con usuario `admin`. La contraseña
inicial es el valor de `$env:GRAFANA_ADMIN_PASSWORD`; Grafana conserva su
contraseña si vuelves a usar el mismo volumen. La API directa está en
`http://127.0.0.1:18080`, el proxy en `http://127.0.0.1:8001`, Prometheus
en `http://127.0.0.1:9090`, y PostgreSQL en `127.0.0.1:15432`.

| Escenario y criterio | Acción en el laboratorio | Resultado esperado y evidencia |
|---|---|---|
| Tráfico, 2 | Abrir Grafana → ChaskiPe · FastAPI. En otra ventana, abrir `/docs` de la API y consultar frases o ejecutar los GET de abajo | Los contadores, tasa y latencia cambian tras los scrapes. Capturar el dashboard con el intervalo y la hora |
| Eventos, 2 | Consultar `/api/v1/phrases` y una ruta inválida. Revisar `docker @lab logs --tail 100 api api-replica` | Capturar `INFO` del 200 y `WARNING` del 404. La prueba de PostgreSQL produce el `ERROR` |
| Alerta e incidente, 2–3 | Ejecutar `docker @lab stop db`. Esperar dos minutos y abrir Prometheus → Alerts. Registrar el caso controlado. Luego `docker @lab start db`, verificar frases, y esperar a que la alerta vuelva a inactiva | Capturar alerta activa, log `postgres_unavailable`, evidencia de recuperación y cierre del Issue |
| Backup y restauración, 4 | Esperar dos ejecuciones con PostgreSQL encendido. Consultar `docker @lab logs backup`. Restaurar con el comando de abajo | Capturar dos ejecuciones automáticas con fecha, checksum válido y `restore_completed` con duración |
| Redundancia, 4 | Comprobar el proxy en 8001, ejecutar `docker @lab stop api`, repetir la consulta al proxy y luego `docker @lab start api` | Capturar caída de la instancia en Prometheus mientras el proxy sigue devolviendo HTTP 200 mediante la réplica |

```powershell
1..25 | ForEach-Object {
  Invoke-RestMethod http://127.0.0.1:8001/api/v1/phrases | Out-Null
  Start-Sleep -Milliseconds 300
}
$backup = Get-ChildItem ops/backups -Directory -Filter 'backup-*' |
  Sort-Object Name -Descending | Select-Object -First 1 -ExpandProperty Name
docker @lab --profile restore run --rm --no-deps restore-drill $backup
docker @lab down
```

Haz `down` al terminar todos los escenarios. Conserva los volúmenes para
repetir la exposición. Para usar Flutter, consulta
[la integración](flutter-integration-handoff.md). El laboratorio registra
tráfico real hacia su propia API; los datos, cuentas y respaldos son de prueba.
La [evidencia de la primera ejecución](evidencia-laboratorio.md) indica qué
resultados ya se observaron.

## Incidentes en GitHub

Detectar → registrar → clasificar → estimar impacto y urgencia → priorizar →
asignar → diagnosticar → resolver → validar → cerrar. Mantén una línea de
tiempo con zona horaria, evidencias y causa. Si es una prueba, indica el
entorno y marca el Issue con `simulacro`. Adjunta resultado del mismo chequeo
antes y después de la solución.

| Impacto / urgencia | Alta | Media | Baja |
|---|---|---|---|
| Alto (servicio esencial o usuarios generalizados) | P1 | P2 | P3 |
| Medio (función o grupo acotado) | P2 | P3 | P4 |
| Bajo (afectación menor) | P3 | P4 | P4 |

Urgencia alta implica intervención inmediata; media, atención en el día;
baja, programable. En GitHub crea o reutiliza un Project de la cuenta que
tenga acceso a ambos repositorios. Configura su campo `Status` con Pendiente,
En investigación, En proceso, En validación, Resuelto y Cerrado.
Añade los Issues del backend y Flutter al mismo Project. En cada repo crea
las etiquetas `incidente`, `simulacro`, `prioridad:P1` a `prioridad:P4` y,
si son útiles, `servicio:api`, `servicio:postgres`, `servicio:flutter`.
La plantilla estará disponible en el selector cuando exista en la rama
predeterminada; mientras tanto puede copiarse su estructura a un Issue manual.
La asignación y el paso por el tablero son manuales.

## Continuidad y recuperación

El servicio `backup` ejecuta `pg_dump` en formato custom al arrancar y luego
cada 24 h. Valida que `pg_restore` lea el índice y calcula SHA-256 antes de
publicar la copia. Retiene 14 días en el destino. Una copia legible todavía
requiere una restauración de prueba. Programa revisión del log y prueba
aislada tras cambios de esquema, y periódicamente.

El RPO inicial de 24 h depende de una ejecución exitosa por día y una copia
accesible fuera de la VPS. El RTO objetivo de 60 min es una propuesta a medir
con el volumen real; el tiempo del script mide solo parte de la recuperación.
Replica las copias cifradas y con permisos restringidos a almacenamiento
externo ya autorizado por el equipo. Incluye copia del volumen de dataset y
registra qué copia de archivos corresponde al respaldo de la base.

Ante una falla: registrar hora, impacto y responsable; comprobar API,
PostgreSQL y espacio; aislar el servicio afectado; seleccionar la última copia
verificada; restaurarla en una base aislada; verificar acceso, catálogo y
muestras sin mostrar datos personales; coordinar el cambio de servicio y su
validación con el responsable de la VPS; medir pérdida de datos y tiempo real.
El contenedor de restauración no tiene red y crea un servidor desechable con
un socket local. Revisa los permisos y datos de origen antes de mover copias.

El proxy y dos réplicas del laboratorio verifican redundancia de la API
ante pérdida de un proceso. Ambas réplicas comparten secreto JWT, PostgreSQL
y volumen del dataset. PostgreSQL, proxy y VPS son puntos únicos de fallo.
Un reinicio automático ayuda a recuperar un servicio; la pérdida del host
requiere infraestructura independiente o ejecutar el plan de recuperación.

## Integración en Dokploy y rollback

Confirma con el responsable el nombre de la red Docker privada, DNS interno
de API y DB, versiones, límites de CPU/RAM y disco, acceso para revisar logs,
volúmenes, almacenamiento externo aprobado, configuración de TLS y backups
existentes, y si Dokploy escucha exclusivamente la rama `backend-python`.

1. Revisa con el equipo la integración en la rama de despliegue. Configura
   `CHASKIPE_METRICS_TOKEN` y opcionalmente `CHASKIPE_SLOW_SECONDS` en la
   aplicación. Mantén un worker por instancia. Restringe `/ops/metrics`
   en el proxy público y deja el acceso al scraper por la red privada.
2. Copia `ops/targets.vps.example.yml` como `ops/targets.vps.yml` con el DNS
   privado. Prepara `ops/secrets/metrics-token` con el mismo valor que la
   API, y `GRAFANA_ADMIN_PASSWORD` como variable. En la carpeta raíz usa
   `export CHASKIPE_TARGET_FILE=./targets.vps.yml` y ejecuta
   `docker compose -p chaskipe-ops -f ops/compose.yml up -d prometheus grafana`.
   Conecta Prometheus a la red Docker autorizada de la API con
   `docker network connect RED_PRIVADA "$(docker compose -p chaskipe-ops -f ops/compose.yml ps -q prometheus)"`.
   Persiste esa red con un override local si se va a recrear el contenedor.
3. Genera `ops/.env.backup` desde el ejemplo con el DNS y la cuenta autorizada,
   configura TLS según el acceso acordado y prepara `ops/secrets/pgpass`
   (formato `host:puerto:base:usuario:contraseña`). Prepara un destino
   `CHASKIPE_BACKUP_DIR` escribible por el usuario `postgres` del contenedor.
   Da a cada servicio permiso de lectura únicamente sobre el secreto montado
   que necesita. Levanta con
   `docker compose -p chaskipe-ops -f ops/compose.yml --profile backup up -d backup`
   y conecta ese servicio a la red privada de PostgreSQL. Verifica
   `docker compose -p chaskipe-ops -f ops/compose.yml logs backup` y prueba
   la copia con `--profile restore run --rm --no-deps restore-drill NOMBRE`.
4. Grafana usa el puerto 3000 y Prometheus el 9090, ambos ligados a loopback.
   Accede con un túnel SSH autorizado
   (`ssh -L 3000:127.0.0.1:3000 -L 9090:127.0.0.1:9090 usuario@vps`).
   Si el target está rojo verifica red/DNS, token y reglas de acceso. Si
   falla la copia verifica cuenta, TLS, espacio, DNS y permisos del destino.
   Mide memoria, CPU y disco con `docker stats --no-stream` y consulta la
   retención antes de fijar límites. Como presupuesto inicial para Grafana y
   Prometheus juntos, reserva 512 MiB–1 GiB de RAM, 0.5–1 vCPU y 1–2 GiB de
   disco, aparte de las copias; valida el consumo con tráfico representativo.
5. Para revertir, desactiva `CHASKIPE_METRICS_TOKEN` y reinicia solo la API
   con la configuración aprobada. Detén el proyecto `chaskipe-ops` con
   `docker compose -p chaskipe-ops -f ops/compose.yml --profile backup down`.
   Conserva volúmenes y copias. Confirma `/health` y un flujo de la app.
