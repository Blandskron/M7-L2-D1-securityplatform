# Plataforma de Gestión de Bitácora de Eventos de Seguridad (Django + PostgreSQL)

> **Versión actual (Django 6):** `DailySecurityCounter` usa
> `CompositePrimaryKey("system_name", "event_date")`, una llave primaria
> compuesta real. Django Admin aún no admite este tipo de llave; el contador
> se demuestra en la pantalla principal y en `GET /api/counters/`.

## Ejecución con Docker

```bash
docker compose up --build
```

Abra `http://localhost:8000/`. El panel está en `/admin/` con usuario `admin`
y contraseña `admin1234`. PostgreSQL, las migraciones, los datos iniciales y el
superusuario se preparan automáticamente; no hace falta instalar nada más.

Este proyecto está diseñado como material docente para enseñar **el ORM de Django** con una temática realista: **registro y gestión de eventos de seguridad**.  
El enfoque es deliberadamente simple en términos de relaciones: trabajamos con **entidades NO relacionadas** (sin ForeignKeys), pero con lógica de negocio que construye una segunda entidad “agregada” (resumen diario) a partir de la primera.

---

## 1) Objetivos pedagógicos del proyecto

Este proyecto cubre los siguientes conceptos:

- Conexión de Django a **PostgreSQL** (capa de acceso a datos).
- Definición de un **modelo sin relaciones** y sus campos (tipos de dato + opciones).
- Llaves primarias:
  - **PK simple** (columna única, auto incremental).
  - **PK compuesta simulada** con `unique_together` (porque Django no soporta PK compuestas nativas).
- CRUD completo usando ORM:
  - Create: `objects.create(...)`
  - Read: `objects.all()`, `objects.get(...)`
  - Update: modificar campos + `save()`
  - Delete: `delete()`
- Lógica de agregación: una tabla “derivada” (resumen diario) que se actualiza automáticamente al crear eventos.

---

## 2) Arquitectura mínima del proyecto

La app principal se llama `security_logs` y contiene:

- **Modelos**
  - `SecurityEvent` → tabla de eventos individuales.
  - `DailySecurityCounter` → tabla de resumen diario por sistema + fecha.
- **Vistas HTTP**
  - CRUD expuesto como endpoints JSON.
- **Rutas**
  - Mapeo de URL hacia cada vista.
- **Admin**
  - Registro de ambos modelos para visualización en el panel de administración.
- **Scripts de prueba**
  - Archivo con `curl` para probar CRUD sin navegador (porque el navegador usa solo GET).

---

## 3) Modelos (capa de datos con ORM)

### 3.1 `SecurityEvent` (Entidad principal: evento individual)

Archivo: `security_logs/models.py` :contentReference[oaicite:0]{index=0}

**Qué representa**  
Cada fila es un evento de seguridad generado por un sistema: autenticación, firewall, backend, etc.

**Campos y decisiones importantes**

- `id = BigAutoField(primary_key=True)`  
  - Es una **llave primaria simple** autoincremental.
  - Útil para identificar el evento sin depender de datos de negocio.

- `source = CharField(max_length=100, ...)`  
  - Identifica el sistema origen (ej: `auth-service`).
  - Es un “atributo de negocio”, no una FK.

- `severity = CharField(choices=[...])`  
  - La severidad se restringe a valores válidos.
  - Enseña validación simple y consistencia.

- `message = TextField(...)`  
  - Mensaje libre del evento (texto largo).

- `event_timestamp = DateTimeField(...)`  
  - Timestamp del evento (momento real del suceso).

- `created_at = DateTimeField(auto_now_add=True)`  
  - Timestamp interno de inserción en DB.

**Meta (opciones del modelo)**

- `db_table = "security_event"`  
  - Nombre explícito de la tabla en DB (útil para enseñar mapeo Django ↔ SQL).

- `ordering = ["-event_timestamp"]`  
  - Orden por defecto: más recientes primero.

- `indexes = [...]`  
  - Índices en `severity` y `source` para acelerar búsquedas / filtros.

**Resumen docente**  
Este modelo enseña un ejemplo clásico de “tabla de logs”: muchos registros, lectura frecuente, filtros por origen y severidad.

---

### 3.2 `DailySecurityCounter` (Entidad agregada: resumen diario)

Archivo: `security_logs/models_composite.py` :contentReference[oaicite:1]{index=1}

**Qué representa**  
Cada fila es un resumen por día de cuántos eventos se registraron por sistema:

- `system_name` (ej: `auth-service`)
- `event_date` (ej: `2026-02-08`)
- `total_events` (ej: `42`)

**Por qué se llama “PK compuesta” si Django no soporta PK compuestas**  
Django no permite declarar una PK con múltiples columnas como `PRIMARY KEY (system_name, event_date)`.  
Entonces se simula la idea de PK compuesta imponiendo **unicidad**:

- `unique_together = ("system_name", "event_date")`

Esto garantiza que:

> No pueden existir dos filas con el mismo `system_name` y el mismo `event_date`.

**Campos y su función**

- `system_name = CharField(...)`  
  - Nombre del sistema (lo estamos llenando desde `SecurityEvent.source`).

- `event_date = DateField(...)`  
  - Fecha (derivada desde `event_timestamp.date()`).

- `total_events = PositiveIntegerField(default=0)`  
  - Contador agregado.

**Resumen docente**  
Este modelo enseña el concepto de “tabla agregada / derivada”: no nace porque un usuario la llene manualmente, sino porque el sistema necesita un resumen para reportes o dashboards.

---

## 4) Rutas (URLs)

Archivo: `security_logs/urls.py` :contentReference[oaicite:2]{index=2}

Este archivo define el “mapa” HTTP → función:

- `events/create/` → crear evento (POST)
- `events/` → listar eventos (GET)
- `events/<id>/` → leer 1 evento (GET)
- `events/<id>/update/` → actualizar (PUT)
- `events/<id>/delete/` → eliminar (DELETE)

**Aprendizaje docente**  
- El endpoint no es solo una URL: también incluye **método HTTP**.
- Si un alumno intenta abrir el endpoint de creación con navegador (GET), recibirá “Method Not Allowed”. Eso refuerza que una API es un contrato HTTP.

---

## 5) Vistas (CRUD + lógica agregada)

Archivo: `security_logs/views.py` :contentReference[oaicite:3]{index=3}

### 5.1 `create_event` (CREATE + actualización automática del contador diario)

Esta vista hace dos acciones en cadena (regla de negocio):

1) **Crea** el `SecurityEvent` (evento individual).
2) **Actualiza** o **crea** el `DailySecurityCounter` del día.

#### Parte A — Crear evento

Se usa:

- `SecurityEvent.objects.create(...)`

Esto inserta la fila en DB y devuelve el objeto con su `id` ya generado.

#### Parte B — Derivar `event_date`

Se calcula:

- `event_date = event.event_timestamp.date()`

Esto convierte un datetime en fecha (YYYY-MM-DD) para agrupar por día.

#### Parte C — get_or_create (clave para la “PK compuesta” simulada)

Se usa:

- `DailySecurityCounter.objects.get_or_create(
    system_name=event.source,
    event_date=event_date,
    defaults={"total_events": 1},
  )`

**Qué hace:**
- Si existe el registro para ese sistema + fecha → lo trae (created=False)
- Si no existe → lo crea con `total_events=1` (created=True)

Luego:
- Si no fue creado (ya existía), incrementa `total_events` y hace `save()`.

**Resultado final**  
Cada creación de evento incrementa el contador diario.  
El alumno ve un ejemplo real de “tabla derivada” mantenida por lógica de negocio.

---

### 5.2 `list_events` (READ ALL)

- Exige `GET`
- Usa `SecurityEvent.objects.all()`
- Serializa a lista de diccionarios (JSON)

Aprendizajes:
- QuerySet → iteración → JSON
- `safe=False` para permitir devolver listas en `JsonResponse`.

---

### 5.3 `get_event` (READ ONE)

- Exige `GET`
- Usa `SecurityEvent.objects.get(id=event_id)`
- Maneja `DoesNotExist` → responde 404 con JSON.

Aprendizajes:
- Manejo de excepciones ORM para control de flujo.
- Diferencia entre “no existe” (404) y “error del servidor” (500).

---

### 5.4 `update_event` (UPDATE)

- `GET` devuelve un mensaje docente (guía del método correcto).
- `PUT` actualiza campos enviados en JSON.
- Usa `data.get("campo", valor_actual)` para updates parciales.
- `save()` persiste cambios.

Aprendizajes:
- Update parcial sin formularios.
- Importancia del método HTTP.
- Diferencia entre modificar en memoria vs persistir con `save()`.

---

### 5.5 `delete_event` (DELETE)

- `GET` devuelve mensaje docente.
- `DELETE` elimina el evento con `delete()`.

Aprendizajes:
- El método `delete()` en ORM.
- Manejo de `DoesNotExist` como 404.

---

## 6) Admin (visualización rápida)

Archivo: `security_logs/admin.py` :contentReference[oaicite:4]{index=4}

Se registran ambos modelos:

- `SecurityEventAdmin`
  - `list_display` para mostrar columnas clave
  - `list_filter` por severidad y origen
  - `search_fields` por `message`

- `DailySecurityCounterAdmin`
  - Muestra sistema, fecha y total

Aprendizajes:
- El admin es un “inspector” útil para verificar rápidamente cómo se guardan y cambian datos, sin escribir front-end.

---

## 7) Pruebas con curl (por qué es obligatorio en una API)

Archivo: `curls.sh` :contentReference[oaicite:5]{index=5}

**Idea central**  
El navegador hace GET por defecto.  
Pero para CRUD real se necesita:

- POST para crear
- PUT para actualizar
- DELETE para eliminar

Este archivo contiene ejemplos listos para ejecutar:

- Listar eventos (GET)
- Crear evento (POST + JSON)
- Obtener evento por ID (GET)
- Actualizar (PUT + JSON)
- Eliminar (DELETE)

Aprendizaje:
- Qué es un request HTTP completo (método + headers + body).
- Qué representa `Content-Type: application/json`.
- Por qué una API es un contrato y no “una página web”.

---

## 8) Dependencias

Archivo: `requirements.txt` :contentReference[oaicite:6]{index=6}

- `Django>=5.0`  
  Framework principal.

- `psycopg2-binary>=2.9`  
  Driver para conectarse a PostgreSQL.

---

## 9) Flujo de datos (resumen conceptual)

1) Se crea un evento:
- INSERT en `security_event`

2) Se actualiza el contador:
- SELECT en `daily_security_counter` por (`system_name`, `event_date`)
- Si no existe: INSERT con total=1
- Si existe: UPDATE sumando 1

Este patrón es base para:
- métricas
- dashboards
- auditoría
- agregaciones por día/servicio/severidad

---

## 10) Endpoints (contrato mínimo)

- `GET  /api/events/` → lista
- `POST /api/events/create/` → crea (y actualiza contador)
- `GET  /api/events/<id>/` → detalle
- `PUT  /api/events/<id>/update/` → actualiza
- `DELETE /api/events/<id>/delete/` → elimina

---

## 11) Ideas de extensión (para siguientes clases)

- Agregar endpoint para leer contadores:
  - `GET /api/counters/`
  - `GET /api/counters/<system>/<date>/`
- Agregar filtros:
  - `GET /api/events/?source=auth-service&severity=HIGH`
- Comparar:
  - lógica en vistas vs signals
  - tabla agregada vs query con `annotate()` y `Count()`
