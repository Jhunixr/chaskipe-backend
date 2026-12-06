# Prueba de carga local

La prueba usa Locust contra el proxy del laboratorio y consulta frases
sin modificar datos. Cada usuario espera entre 1 y 3 segundos después de
cada respuesta. El número de usuarios representa sesiones virtuales con
ese comportamiento. Los resultados describen el flujo de consulta de frases
en esta PC, que comparte recursos entre generador de carga y servicios.

Con Docker Desktop abierto, ejecuta desde PowerShell en la raíz:

```powershell
docker compose --env-file ops/.env.lab -p chaskipe-demo -f ops/compose.yml -f ops/compose.demo.yml -f ops/compose.load.yml --profile ha --profile backup up -d --wait
```

Abre Locust en http://127.0.0.1:19389 y Grafana en
http://127.0.0.1:19307/d/chaskipe-api/chaskipe-c2b7-fastapi.
Mantén el Host de Locust en `http://proxy:8080`.

1. Inicia con 50 usuarios y 10 usuarios nuevos por segundo.
2. Al alcanzar 50 usuarios, espera 2 minutos.
3. Antes de cambiar la carga, anota los resultados y descarga el informe
   HTML y los CSV desde el menú de descargas de Locust.
4. Usa la edición de carga para subir a 200, luego 500 y finalmente 1000.
   Usa tasas de incorporación de 20, 25 y 50 usuarios por segundo.
   Mantén cada nivel durante 2 minutos después de alcanzarlo.
5. Si quieres datos separados por escalón, detén y descarga cada ejecución,
   luego inicia una nueva con el siguiente nivel y estadísticas reiniciadas.
   Los datos acumulados de una ejecución continua incluyen los niveles anteriores.
6. Pulsa Stop al acabar. También puedes detener antes si la PC se vuelve
   poco usable o las solicitudes fallan. Registra el nivel alcanzado y la causa.

| Usuarios | Promedio ms | p95 ms | Solicitudes/s | Fallos % | CPU/RAM API | CPU del generador |
|---|---|---|---|---|---|---|
| 50 | Pendiente | | | | | |
| 200 | Pendiente | | | | | |
| 500 | Pendiente | | | | | |
| 1000 | Pendiente | | | | | |

Calcula fallos % como fallos / solicitudes × 100. Captura las estadísticas,
curvas de usuarios y latencia, y Grafana con el mismo intervalo de tiempo.
Consulta `docker stats --no-stream` para observar también el generador Locust.
Si el generador satura su CPU, limita las conclusiones sobre la capacidad
del backend. Contrasta p95 y errores con los umbrales de operación.

El resultado de 1000 usuarios debe indicar latencia, errores y RPS medidos,
duración, recursos y configuración de dos réplicas. Esta prueba local no
determina la capacidad de la VPS ni mide el procesamiento de señas en Flutter.
