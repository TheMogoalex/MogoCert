# MogoCert

Author: <https://github.com/themogoalex>  
License: MIT

## English

### Description

MogoCert is an internal SSL/TLS certificate expiry monitoring API. It stores hosts and global notification recipients, checks certificate dates manually or through a daily cron job, persists the latest known state in SQLite, and sends alerts through SMTP and Telegram when a host needs attention.

The application is designed for low-friction internal use: FastAPI for the API, SQLite for persistence, Docker Compose as the primary runtime, and cron inside the same container for daily checks.

### Main features

- Host CRUD.
- Global SMTP notification email CRUD.
- Global Telegram chat ID CRUD.
- Manual certificate checks for all active hosts.
- Manual certificate check for a single host.
- Daily automatic certificate checks at 01:00 UTC.
- Last known certificate state persisted in SQLite.
- SMTP and Telegram notifications.
- Bearer token authentication for management endpoints.
- Public `/health`, `/version`, `/docs`, and `/openapi.json`.
- Rotating logs to stdout and file.
- UTC-only internal date handling.

### Architecture

MogoCert uses a pragmatic hexagonal architecture, also known as Ports and Adapters:

- `domain`: business models, enums, time helpers, and exceptions.
- `application`: ports, services, and use cases.
- `infrastructure`: database repositories, SSL checker, notifications, scheduler, and logging.
- `api`: FastAPI routes, schemas, security, dependencies, and error handling.
- `config`: environment-based settings.

The code keeps domain models separate from SQLAlchemy persistence models, and the certificate checking use case is shared by both cron and manual API endpoints.

### Technical decisions

SQLite is enough for this internal tool because the application stores a small amount of operational data: hosts, recipients, and the latest state of each certificate. It avoids an external database dependency and makes deployment easy in almost any environment.

Alembic migrations are intentionally not used. The schema is small, stable, and created automatically at startup with SQLAlchemy metadata. This keeps first-time deployment simple.

Only the latest certificate state is stored. MogoCert is a monitoring helper, not a historical observability platform. Keeping only the current state keeps the database small and easy to reason about.

Notification recipients are global rather than per host because this is meant for small internal teams. It keeps configuration simple and avoids unnecessary routing complexity.

All internal dates are handled in UTC and stored as ISO 8601 values. This avoids timezone ambiguity and keeps cron, logs, and API responses predictable.

Cron lives inside the container so `docker compose up --build` starts the API and the daily check mechanism together. This avoids requiring host-level cron setup.

The hexagonal architecture is intentionally pragmatic. There are ports, repositories, adapters, and use cases, but no empty layers or abstract factories that do not add value.

### Requirements

- Docker.
- Docker Compose.
- Optional for local development: Python 3.11 or newer.

### Environment variables

Copy `.env.example` to `.env` and set at least `API_BEARER_TOKEN` before starting the application. Docker Compose refuses to start while it is empty.

| Variable | Default | Description |
| --- | --- | --- |
| `API_BEARER_TOKEN` | empty | Bearer token required by management endpoints. |
| `DATABASE_PATH` | `/data/mogocert.sqlite3` | SQLite database path. |
| `CERT_EXPIRY_THRESHOLD_DAYS` | `7` | Days threshold for `EXPIRING_SOON`. |
| `SMTP_ENABLED` | `true` | Enables or disables SMTP notifications. |
| `SMTP_HOST` | empty | SMTP server hostname. |
| `SMTP_PORT` | `587` | SMTP server port. |
| `SMTP_USERNAME` | empty | SMTP username. |
| `SMTP_PASSWORD` | empty | SMTP password. |
| `SMTP_FROM_EMAIL` | empty | Sender email address. |
| `SMTP_USE_TLS` | `true` | Enables STARTTLS. The server certificate must be trusted and match `SMTP_HOST`. |
| `TELEGRAM_ENABLED` | `true` | Enables or disables Telegram notifications. |
| `TELEGRAM_BOT_TOKEN` | empty | Telegram bot token. |
| `LOG_LEVEL` | `INFO` | Logging level. |
| `LOG_FILE` | `/data/logs/app.log` | Rotating log file path. |
| `LOG_MAX_BYTES` | `10485760` | Maximum log file size before rotation. |
| `LOG_BACKUP_COUNT` | `5` | Number of rotated log files to keep. |
| `APP_NAME` | `MogoCert` | Application name returned by `/version`. |
| `APP_VERSION` | `1.0.0` | Application version returned by `/version`. |

### Installation

```bash
cp .env.example .env
```

Edit `.env` and set a strong token:

```bash
API_BEARER_TOKEN=replace-with-a-long-random-token
```

### Run with Docker Compose

```bash
docker compose up --build
```

The API will be available at:

```text
http://localhost:8000
```

SQLite data and log files are persisted in the Docker volume mounted at `/data`.

The image includes a health check based on `/health`, so `docker compose ps` shows whether the API and its database are working.

### API usage

Set a local shell variable for examples:

```bash
export TOKEN="replace-with-a-long-random-token"
```

Health check:

```bash
curl http://localhost:8000/health
```

Version:

```bash
curl http://localhost:8000/version
```

Swagger UI:

```text
http://localhost:8000/docs
```

### Add hosts

```bash
curl -X POST http://localhost:8000/hosts \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"hostname":"example.com","port":443,"description":"Public website","active":true}'
```

List hosts:

```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/hosts
```

Get full host details in group:

```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/hosts/details
```

Update a host:

```bash
curl -X PUT http://localhost:8000/hosts/1 \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"description":"Updated description","active":true}'
```

Omitted fields keep their current value. Changing the hostname or port clears the stored certificate state until the next check.

Delete a host:

```bash
curl -X DELETE -H "Authorization: Bearer $TOKEN" http://localhost:8000/hosts/1
```

### Add SMTP recipients

```bash
curl -X POST http://localhost:8000/notification-emails \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"email":"ops@example.com","description":"Operations","active":true}'
```

List SMTP recipients:

```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/notification-emails
```

### Add Telegram recipients

```bash
curl -X POST http://localhost:8000/notification-telegram-chats \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"chat_id":"123456789","description":"Ops chat","active":true}'
```

List Telegram recipients:

```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/notification-telegram-chats
```

### Manual checks

Run all active hosts and send notifications when needed. This is the default:

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" "http://localhost:8000/checks/run"
```

Run all active hosts without sending notifications:

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" "http://localhost:8000/checks/run?notify=false"
```

Run a single host and send notifications when needed:

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" "http://localhost:8000/checks/hosts/1/run"
```

Run a single host without sending notifications:

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" "http://localhost:8000/checks/hosts/1/run?notify=false"
```

`notify=true` is the default for manual checks. It is reasonable for an internal monitoring tool because a manual run should alert like the daily cron job unless explicitly requested otherwise. Unlike the cron job, manual checks try each host once and do not wait for retries.

### Certificate checks

MogoCert only checks certificate dates and basic reachability:

- Issued at.
- Expires at.
- Days remaining.

It does not validate trust, chain validity, CA, self-signed status, or hostname match. The goal is expiry monitoring, not certificate installation validation.

Statuses:

- `OK`: certificate is accessible and has more remaining days than the configured threshold.
- `EXPIRING_SOON`: certificate is accessible and days remaining are less than or equal to the threshold.
- `EXPIRED`: certificate is accessible but already expired.
- `UNREACHABLE`: the host could not be reached (after retries, in the daily check).
- `ERROR`: an unexpected error happened during the check.

### Cron

Cron runs inside the Docker container every day at 01:00 UTC:

```text
0 1 * * *
```

The cron command runs `scripts/check-certificates.sh`, which executes the same `CertificateCheckUseCase` used by manual endpoints. The only difference is that the daily check also retries unreachable hosts.

### Retries

The daily check goes through all active hosts first and then retries only the unreachable ones, all together:

- First retry after 5 minutes.
- Second retry 10 minutes after the first.

The waits are shared, so they add up to 15 minutes at most no matter how many hosts are down. Hosts that still fail are stored as `UNREACHABLE`. Unexpected errors are stored as `ERROR` without retrying. Manual checks do not retry.

### Notifications

MogoCert sends notifications when:

- The certificate has `CERT_EXPIRY_THRESHOLD_DAYS` or fewer days remaining.
- The certificate has expired.
- The host is unreachable (after retries, in the daily check).
- A relevant unexpected error occurs.

SMTP and Telegram can be enabled or disabled independently with `SMTP_ENABLED` and `TELEGRAM_ENABLED`. A failure in one channel or Telegram chat is logged and does not stop the others.

During one execution, each host produces at most one notification. An expired certificate does not also generate an expiring-soon notification. Because the cron runs once per day, one alert per affected host per day is an acceptable tradeoff for a simple internal tool.

### Logs

Logs are written to stdout for Docker and to a rotating file, by default:

```text
/data/logs/app.log
```

Rotation is controlled with `LOG_MAX_BYTES` and `LOG_BACKUP_COUNT`. Logs include check start and finish events, total checked hosts, status counters, and unexpected errors with useful context. Secrets such as API tokens, SMTP passwords, and Telegram bot tokens are not logged.

### UTC dates

All internal dates are UTC. Database values are stored as ISO 8601 strings, and API responses serialize dates in ISO 8601 format. No complex timezone conversion is used.

### Tests

Run tests locally:

```bash
python -m pip install -e '.[dev]'
pytest
```

The tests cover bearer auth, host CRUD and validation, duplicate hosts, notification recipient CRUD, certificate status calculation, `notify=false` behavior, retries, notification failures, SMTP certificate verification, and error responses.

### License

MIT.

### Author

<https://github.com/themogoalex>

---

## Español

### Descripción

MogoCert es una API interna para monitorizar fechas de caducidad de certificados SSL/TLS. Permite guardar hosts y destinatarios globales de notificación, comprobar certificados manualmente o mediante cron diario, persistir el último estado conocido en SQLite y enviar avisos por SMTP y Telegram cuando un host requiere atención.

La aplicación está pensada para uso interno con mínima fricción: FastAPI para la API, SQLite para persistencia, Docker Compose como forma principal de ejecución y cron dentro del propio contenedor.

### Características principales

- CRUD de hosts.
- CRUD de emails globales para notificaciones SMTP.
- CRUD de chat IDs globales para Telegram.
- Comprobación manual de todos los hosts activos.
- Comprobación manual de un host concreto.
- Comprobación automática diaria a la 01:00 UTC.
- Persistencia del último estado conocido del certificado en SQLite.
- Notificaciones por SMTP y Telegram.
- Autenticación Bearer token para endpoints de gestión.
- `/health`, `/version`, `/docs` y `/openapi.json` públicos.
- Logs rotativos en stdout y archivo.
- Gestión interna de fechas exclusivamente en UTC.

### Arquitectura

MogoCert usa arquitectura hexagonal pragmática, también conocida como Ports and Adapters:

- `domain`: modelos de negocio, enums, utilidades de tiempo y excepciones.
- `application`: puertos, servicios y casos de uso.
- `infrastructure`: repositorios de base de datos, comprobador SSL, notificaciones, scheduler y logging.
- `api`: rutas FastAPI, schemas, seguridad, dependencias y manejo de errores.
- `config`: configuración basada en variables de entorno.

Los modelos de dominio están separados de los modelos SQLAlchemy, y el caso de uso de comprobación de certificados es compartido por cron y por los endpoints manuales.

### Decisiones técnicas

SQLite es suficiente para esta herramienta interna porque la aplicación guarda una cantidad pequeña de datos operativos: hosts, destinatarios y el último estado de cada certificado. Evita depender de una base de datos externa y facilita el despliegue en casi cualquier entorno.

No se usa Alembic de forma intencionada. El esquema es pequeño, estable y se crea automáticamente al arrancar con la metadata de SQLAlchemy. Esto simplifica el primer despliegue.

Solo se guarda el último estado del certificado. MogoCert es una herramienta de monitorización sencilla, no una plataforma histórica de observabilidad. Guardar solo el estado actual mantiene la base de datos pequeña y fácil de entender.

Los destinatarios de notificación son globales y no por host porque la herramienta está pensada para equipos internos pequeños. Esto mantiene la configuración simple y evita complejidad innecesaria.

Todas las fechas internas se trabajan en UTC y se almacenan como valores ISO 8601. Así se evitan ambigüedades de zona horaria y los logs, cron y respuestas de API son predecibles.

El cron vive dentro del contenedor para que `docker compose up --build` arranque tanto la API como el mecanismo de comprobación diaria. No hace falta configurar cron en el host.

La arquitectura hexagonal se mantiene pragmática. Hay puertos, repositorios, adaptadores y casos de uso, pero no capas vacías ni fábricas abstractas que no aporten valor.

### Requisitos

- Docker.
- Docker Compose.
- Opcional para desarrollo local: Python 3.11 o superior.

### Variables de entorno

Copia `.env.example` a `.env` y define al menos `API_BEARER_TOKEN` antes de arrancar la aplicación. Docker Compose se niega a arrancar si está vacío.

| Variable | Valor por defecto | Descripción |
| --- | --- | --- |
| `API_BEARER_TOKEN` | vacío | Token Bearer requerido por los endpoints de gestión. |
| `DATABASE_PATH` | `/data/mogocert.sqlite3` | Ruta de la base de datos SQLite. |
| `CERT_EXPIRY_THRESHOLD_DAYS` | `7` | Umbral de días para `EXPIRING_SOON`. |
| `SMTP_ENABLED` | `true` | Activa o desactiva notificaciones SMTP. |
| `SMTP_HOST` | vacío | Host del servidor SMTP. |
| `SMTP_PORT` | `587` | Puerto del servidor SMTP. |
| `SMTP_USERNAME` | vacío | Usuario SMTP. |
| `SMTP_PASSWORD` | vacío | Password SMTP. |
| `SMTP_FROM_EMAIL` | vacío | Email remitente. |
| `SMTP_USE_TLS` | `true` | Activa STARTTLS. El certificado del servidor debe ser de confianza y coincidir con `SMTP_HOST`. |
| `TELEGRAM_ENABLED` | `true` | Activa o desactiva notificaciones Telegram. |
| `TELEGRAM_BOT_TOKEN` | vacío | Token del bot de Telegram. |
| `LOG_LEVEL` | `INFO` | Nivel de logging. |
| `LOG_FILE` | `/data/logs/app.log` | Ruta del archivo de log rotativo. |
| `LOG_MAX_BYTES` | `10485760` | Tamaño máximo del log antes de rotar. |
| `LOG_BACKUP_COUNT` | `5` | Número de archivos rotados a conservar. |
| `APP_NAME` | `MogoCert` | Nombre devuelto por `/version`. |
| `APP_VERSION` | `1.0.0` | Versión devuelta por `/version`. |

### Instalación

```bash
cp .env.example .env
```

Edita `.env` y define un token fuerte:

```bash
API_BEARER_TOKEN=replace-with-a-long-random-token
```

### Ejecución con Docker Compose

```bash
docker compose up --build
```

La API quedará disponible en:

```text
http://localhost:8000
```

La base de datos SQLite y los logs se persisten en el volumen Docker montado en `/data`.

La imagen incluye un health check basado en `/health`, así que `docker compose ps` muestra si la API y su base de datos funcionan.

### Uso de la API

Define una variable local para los ejemplos:

```bash
export TOKEN="replace-with-a-long-random-token"
```

Health check:

```bash
curl http://localhost:8000/health
```

Versión:

```bash
curl http://localhost:8000/version
```

Swagger UI:

```text
http://localhost:8000/docs
```

### Cómo añadir hosts

```bash
curl -X POST http://localhost:8000/hosts \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"hostname":"example.com","port":443,"description":"Public website","active":true}'
```

Listar hosts:

```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/hosts
```

Ver detalles completos en grupo:

```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/hosts/details
```

Actualizar un host:

```bash
curl -X PUT http://localhost:8000/hosts/1 \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"description":"Updated description","active":true}'
```

Los campos omitidos conservan su valor. Cambiar el hostname o el puerto borra el estado guardado del certificado hasta la siguiente comprobación.

Borrar un host:

```bash
curl -X DELETE -H "Authorization: Bearer $TOKEN" http://localhost:8000/hosts/1
```

### Cómo añadir destinatarios SMTP

```bash
curl -X POST http://localhost:8000/notification-emails \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"email":"ops@example.com","description":"Operations","active":true}'
```

Listar destinatarios SMTP:

```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/notification-emails
```

### Cómo añadir destinatarios Telegram

```bash
curl -X POST http://localhost:8000/notification-telegram-chats \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"chat_id":"123456789","description":"Ops chat","active":true}'
```

Listar destinatarios Telegram:

```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/notification-telegram-chats
```

### Comprobaciones manuales

Lanzar la comprobación de todos los hosts activos y enviar notificaciones si procede. Este es el comportamiento por defecto:

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" "http://localhost:8000/checks/run"
```

Lanzar la comprobación de todos los hosts activos sin enviar notificaciones:

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" "http://localhost:8000/checks/run?notify=false"
```

Lanzar la comprobación de un host concreto y enviar notificaciones si procede:

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" "http://localhost:8000/checks/hosts/1/run"
```

Lanzar la comprobación de un host concreto sin enviar notificaciones:

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" "http://localhost:8000/checks/hosts/1/run?notify=false"
```

`notify=true` es el valor por defecto para las comprobaciones manuales. Es una decisión razonable para una herramienta interna de monitorización porque una ejecución manual debería avisar como el cron salvo que se indique lo contrario. A diferencia del cron, las comprobaciones manuales prueban cada host una sola vez y no esperan reintentos.

### Certificados

MogoCert solo comprueba fechas del certificado y accesibilidad básica:

- Fecha de emisión.
- Fecha de caducidad.
- Días restantes.

No valida confianza, cadena, CA, si es autofirmado ni si el hostname coincide. El objetivo es monitorizar caducidad, no validar la instalación del certificado.

Estados:

- `OK`: certificado accesible y con más días restantes que el umbral configurado.
- `EXPIRING_SOON`: certificado accesible y con días restantes menores o iguales al umbral.
- `EXPIRED`: certificado accesible pero ya caducado.
- `UNREACHABLE`: no se pudo acceder al host (tras los reintentos, en la comprobación diaria).
- `ERROR`: ocurrió un error inesperado durante la comprobación.

### Cron

Cron se ejecuta dentro del contenedor Docker todos los días a la 01:00 UTC:

```text
0 1 * * *
```

El cron ejecuta `scripts/check-certificates.sh`, que usa el mismo `CertificateCheckUseCase` que los endpoints manuales. La única diferencia es que la comprobación diaria también reintenta los hosts inaccesibles.

### Reintentos

La comprobación diaria recorre primero todos los hosts activos y después reintenta solo los inaccesibles, todos juntos:

- Primer reintento tras 5 minutos.
- Segundo reintento 10 minutos después del primero.

Las esperas son compartidas, así que suman 15 minutos como máximo sin importar cuántos hosts estén caídos. Los que siguen fallando se guardan como `UNREACHABLE`. Los errores inesperados se guardan como `ERROR` sin reintentar. Las comprobaciones manuales no reintentan.

### Notificaciones

MogoCert envía notificaciones cuando:

- Quedan `CERT_EXPIRY_THRESHOLD_DAYS` días o menos para la caducidad.
- El certificado ya ha caducado.
- El host no es accesible (tras los reintentos, en la comprobación diaria).
- Ocurre un error relevante durante la comprobación.

SMTP y Telegram se pueden activar o desactivar de forma independiente con `SMTP_ENABLED` y `TELEGRAM_ENABLED`. El fallo de un canal o de un chat de Telegram se registra en el log y no detiene a los demás.

Durante una misma ejecución, cada host genera como máximo una notificación. Un certificado caducado no genera además un aviso de próximo a caducar. Como el cron se ejecuta una vez al día, una alerta diaria por host afectado es un compromiso aceptable para una herramienta interna simple.

### Logs rotativos

Los logs se escriben a stdout para Docker y a un archivo rotativo, por defecto:

```text
/data/logs/app.log
```

La rotación se controla con `LOG_MAX_BYTES` y `LOG_BACKUP_COUNT`. Los logs incluyen inicio y fin de comprobaciones, número de hosts comprobados, contadores por estado y errores inesperados con contexto útil. No se loguean secretos como tokens de API, passwords SMTP ni tokens de bots Telegram.

### Fechas en UTC

Todas las fechas internas se trabajan en UTC. Los valores de base de datos se almacenan como strings ISO 8601, y las respuestas de API serializan fechas en formato ISO 8601. No se usa lógica compleja de zonas horarias.

### Tests

Ejecutar tests localmente:

```bash
python -m pip install -e '.[dev]'
pytest
```

Los tests cubren autenticación Bearer, CRUD y validación de hosts, hosts duplicados, CRUD de destinatarios, cálculo de estados de certificado, comportamiento `notify=false`, reintentos, fallos de notificación, verificación del certificado SMTP y respuestas de error.

### Licencia

MIT.

### Autor

<https://github.com/themogoalex>
