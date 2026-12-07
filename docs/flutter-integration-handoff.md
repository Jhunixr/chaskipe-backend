# Integración de Flutter con la observabilidad de ChaskiPe

El backend usa FastAPI y PostgreSQL. El middleware de FastAPI registra
solicitudes HTTP y alimenta Prometheus; Grafana muestra sus métricas.
`GET /ops/metrics` es un endpoint operativo protegido por un token exclusivo
del scraper. Flutter usa sus rutas actuales bajo `/api/v1`, su URL de API
y su autenticación JWT. `GET /health` permite verificar el entorno sin
iniciar sesión.

Para correlacionar durante la exposición, anota hora, ruta, estado y entorno
en Flutter y busca el evento correspondiente en el log de API. El
identificador de solicitud se genera en el servidor. No hace falta enviar
un identificador adicional para la primera demostración.

Los eventos son `INFO` (funcionamiento normal), `WARNING` (solicitudes lentas
o 4xx) y `ERROR` (5xx y fallo de PostgreSQL). El [manual de operación](operacion.md)
contiene umbrales, alertas, la matriz impacto/urgencia, procedimiento de
incidentes y configuración del Project. Registra fallas móviles en el
repositorio Flutter y vincúlalas al mismo Project.

Flujo de integración pendiente de ejecutar:

1. Identifica cómo se configura la URL base, qué plataforma se distribuye,
   qué rama despliega y dónde está su CI/CD. Verifica si el procesamiento de
   señas ocurre en el dispositivo y cómo medirlo allí si hace falta.
2. Usa una compilación de prueba contra el laboratorio. Para Android
   Emulator, la IP de la máquina anfitriona suele ser `10.0.2.2`; confirma
   el acceso HTTP de desarrollo. Para dispositivo físico, configura un
   acceso de pruebas autorizado. Para Flutter Web, valida el origen CORS.
3. Desde la app, inicia sesión con una cuenta de prueba, consulta frases,
   realiza el flujo de traducción y verifica el historial. Muestra el
   dashboard junto a la pantalla de Flutter y espera al menos dos scrapes.
4. Prueba sin conexión en el cliente. Captura el aviso, el reintento y la
   recuperación. Un dispositivo desconectado no genera un HTTP 5xx en el
   servidor; guarda evidencia desde Flutter. Evita registrar JWT, datos
   personales o contenido de traducciones en tickets.

Conserva el manejo actual de API y verifica qué errores de red se muestran
y qué reintentos son seguros. El backend ya cubre latencia y estados HTTP;
la latencia del dispositivo, errores de interfaz y problemas anteriores al
envío de una solicitud solo se pueden observar desde el cliente.
