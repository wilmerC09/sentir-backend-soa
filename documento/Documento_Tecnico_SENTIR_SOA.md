# Documento Técnico: Proyecto SENTIR — Backend SOA (Módulo Autoridad / Organización)

**Universidad Francisco de Paula Santander, Seccional Ocaña**  
**Asignatura:** Arquitectura Orientada a Servicios (SOA)  
**Docente:** [COMPLETAR NOMBRE DEL DOCENTE]  
**Integrantes:** [COMPLETAR NOMBRES Y CÓDIGOS]  
**Fecha:** Diciembre de 2026  

---

## 1. Información general del proyecto

### Nombre del módulo
**SENTIR — Backend SOA, Módulo Autoridad / Organización**

### Descripción del problema
Durante la atención de emergencias en el municipio de Ocaña, la información proveniente de organismos de socorro, reportes ciudadanos y planillas de recursos llega de forma fragmentada. El módulo móvil de Autoridad (alcaldía / CMGRD), desarrollado por el equipo de Tópicos Avanzados en Ingeniería, requiere servicios REST confiables y desacoplados que centralicen las emergencias activas, su georreferenciación por zonas, la clasificación explicada de gravedad (`alta`, `media`, `baja`) y la generación de reportes de situación en PDF y CSV.

### Objetivo general
Diseñar, implementar, persistir en la nube y desplegar una arquitectura backend orientada a servicios (SOA) en FastAPI con base de datos PostgreSQL (Supabase), exponiendo contratos REST/JSON consumidos tanto entre microservicios como por la aplicación móvil Android SENTIR.

### Alcance
- **Cubre:** Autenticación institucional, tablero resumen, ciclo de vida CRUD de emergencias (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`), gestión georreferenciada de ubicaciones y zonas afectadas, cálculo automático y explicado de gravedad, comunicación HTTP inter-servicios y generación en memoria de reportes PDF/CSV.
- **No cubre:** Módulos de ciudadano reportante ni cuadrillas en campo (pertenecientes a otros equipos del ecosistema SENTIR).

---

## 2. Diseño de la arquitectura SOA

La solución adopta una arquitectura de **dos microservicios independientes** que se comunican mediante contratos REST/JSON sobre HTTP utilizando `httpx`, con persistencia en **Supabase (PostgreSQL)**:

```mermaid
flowchart LR
    App["App Android SENTIR (Tópicos) / Swagger UI"]
    Emergencias["servicio-emergencias (Orquestador / API Principal)"]
    Ubicacion["servicio-ubicacion (Georreferenciación y Zonas)"]
    DB[("Supabase PostgreSQL")]

    App -- "HTTPS + JSON (Authorization: Bearer)" --> Emergencias
    Emergencias -- "HTTP + JSON (httpx / X-Service-Key)" --> Ubicacion
    Emergencias -- "SQLAlchemy (usuarios, emergencias, reportes)" --> DB
    Ubicacion -- "SQLAlchemy (ubicaciones_emergencia, zonas)" --> DB
```

### Servicios identificados y responsabilidades

| Servicio | Responsabilidad principal | Rol SOA |
|---|---|---|
| **Servicio de Emergencias (`servicio-emergencias`)** | Autenticación (`POST /auth/login`), tablero `/inicio`, CRUD completo de emergencias, consolidación de gravedad, fachada de zonas, criterios y generación de reportes PDF/CSV en memoria. | Proveedor hacia la App Android / Consumidor de `servicio-ubicacion` |
| **Servicio de Ubicación y Zonas (`servicio-ubicacion`)** | Registro, consulta, actualización y eliminación de coordenadas por emergencia (`/ubicaciones`) y gestión CRUD completa de zonas afectadas (`/zonas`) junto con el cálculo de gravedad por zona. | Proveedor interno de datos geográficos y métricas de zona |

### Flujo de comunicación entre servicios

```mermaid
sequenceDiagram
    actor Usuario as Autoridad (App Android)
    participant SE as servicio-emergencias
    participant SU as servicio-ubicacion
    participant DB as Supabase PostgreSQL

    Usuario->>SE: POST /emergencias (Bearer token + JSON)
    SE->>DB: INSERT INTO emergencias
    SE->>SU: POST /ubicaciones (emergenciaId, lat, lon, dirección, afectados)
    SU->>DB: INSERT INTO ubicaciones_emergencia y zonas
    SU-->>SE: 201 Created (ubicación + zona inicial con gravedad)
    Note over SE: Si servicio-ubicacion falla, revierte el INSERT en emergencias
    SE-->>Usuario: 201 Created (EmergenciaItem)

    Usuario->>SE: GET /emergencias/{id}/ubicacion
    SE->>DB: SELECT emergencia
    SE->>SU: GET /ubicaciones/emergencia/{id}
    SU->>DB: SELECT ubicaciones_emergencia, zonas
    SU-->>SE: 200 OK (ubicación + zonas con gravedad)
    SE-->>Usuario: 200 OK (UbicacionEmergencia)
```

---

## 3. Catálogo de servicios y API

### 3.1 `servicio-emergencias` (API Principal)
* **URL base local:** `http://localhost:8000`
* **URL base Vercel:** `[COMPLETAR CON URL DE VERCEL DE servicio-emergencias]`
* **Swagger/OpenAPI:** `/docs`

| Método | Endpoint | Descripción | Auth | Códigos HTTP |
|---|---|---|---|---|
| `GET` | `/health` | Estado del servicio y conectividad con `servicio-ubicacion` | No | `200` |
| `POST` | `/auth/login` | Autentica correo/clave y emite token Bearer | No | `200`, `401` |
| `GET` | `/inicio` | Contadores de emergencias activas y reportes generados | Bearer | `200`, `401` |
| `GET` | `/emergencias` | Lista emergencias activas (filtros `gravedad`, `buscar`) | Bearer | `200`, `401`, `503` |
| `POST` | `/emergencias` | Crea emergencia y registra ubicación en `servicio-ubicacion` | Bearer | `201`, `400`, `422`, `503` |
| `GET` | `/emergencias/{id}/ubicacion` | Obtiene ubicación y zonas desde `servicio-ubicacion` | Bearer | `200`, `404`, `503` |
| `GET` | `/emergencias/{id}/resumen` | Panorama consolidado (zonas, personas, recursos, motivos) | Bearer | `200`, `404`, `503` |
| `PUT` | `/emergencias/{id}` | Actualización completa de emergencia (y ubicación opcional) | Bearer | `200`, `400`, `404` |
| `PATCH` | `/emergencias/{id}` | Actualización parcial (p. ej. cerrar emergencia `activa=false`) | Bearer | `200`, `400`, `404` |
| `DELETE` | `/emergencias/{id}` | Cierra la emergencia o elimina permanentemente (`?permanente=true`) | Bearer | `200`, `404` |
| `GET` | `/zonas` | Lista zonas activas consultando a `servicio-ubicacion` | Bearer | `200`, `401`, `503` |
| `GET` | `/zonas/{id}` | Detalle completo de una zona desde `servicio-ubicacion` | Bearer | `200`, `404`, `503` |
| `GET` | `/gravedad/criterios` | Tabla oficial de criterios de gravedad | No | `200` |
| `POST` | `/reportes` | Registra un reporte PDF o CSV | Bearer | `201`, `400`, `404` |
| `GET` | `/reportes` | Lista reportes generados (filtro `emergenciaId`) | Bearer | `200`, `401` |
| `GET` | `/reportes/{id}/archivo` | Genera y descarga el archivo PDF o CSV en memoria | Bearer | `200`, `404` |

### 3.2 `servicio-ubicacion` (Microservicio de Ubicación y Zonas)
* **URL base local:** `http://localhost:8001`
* **URL base Vercel:** `[COMPLETAR CON URL DE VERCEL DE servicio-ubicacion]`
* **Swagger/OpenAPI:** `/docs`

| Método | Endpoint | Descripción | Códigos HTTP |
|---|---|---|---|
| `GET` | `/health` | Estado del servicio y conteo de ubicaciones/zonas | `200` |
| `POST` | `/ubicaciones` | Registra ubicación base y zona inicial de emergencia | `201`, `409`, `422` |
| `GET` | `/ubicaciones/emergencia/{id}` | Obtiene ubicación base y zonas ordenadas por gravedad | `200`, `404` |
| `PUT` | `/ubicaciones/emergencia/{id}` | Actualiza coordenadas y dirección de la emergencia | `200`, `404` |
| `DELETE` | `/ubicaciones/emergencia/{id}` | Elimina ubicación y zonas de la emergencia | `200`, `404` |
| `GET` | `/zonas` | Lista zonas filtrables por `emergenciaId`, `emergenciaIds` y `gravedad` | `200`, `400` |
| `GET` | `/zonas/{id}` | Detalle de una zona con cálculo de gravedad | `200`, `404` |
| `POST` | `/zonas` | Agrega una nueva zona afectada a una emergencia | `201`, `422` |
| `PATCH` | `/zonas/{id}` | Actualiza métricas de zona (personas, heridos, recursos, necesidades) | `200`, `404` |
| `DELETE` | `/zonas/{id}` | Elimina una zona afectada | `200`, `404` |

---

## 4. Contratos e integración entre servicios

### Contrato 1: Registro coordinado (`servicio-emergencias` → `servicio-ubicacion`)
- **Consumidor:** `servicio-emergencias` (`cliente_ubicacion.py`)
- **Proveedor:** `servicio-ubicacion` (`POST /ubicaciones`)
- **Encabezados internos:** `X-Source-Service: servicio-emergencias`, `X-Service-Key: <clave>`
- **Solicitud JSON:**
```json
{
  "emergenciaId": 6,
  "latitud": 8.2420,
  "longitud": -73.3590,
  "direccion": "Barrio Santa Clara",
  "municipio": "Ocaña",
  "personasAfectadas": 35,
  "heridos": 2,
  "desaparecidos": 0,
  "fallecidos": 0
}
```
- **Validaciones y compensación:** Si `servicio-ubicacion` responde error (`503`/`504`/`4xx`), `servicio-emergencias` ejecuta una transacción compensatoria eliminando el registro en `emergencias` y retorna el código HTTP correspondiente.

### Contrato 2: Consulta de ubicación (`GET /emergencias/{id}/ubicacion`)
- `servicio-emergencias` consulta `GET /ubicaciones/emergencia/{id}` y consolida la respuesta `UbicacionEmergencia` esperada por la app Android:
```json
{
  "idEmergencia": 6,
  "nombre": "Vendaval barrio Santa Clara",
  "tipo": "otro",
  "gravedad": "media",
  "fechaInicio": "5 dic. 2026",
  "ubicacion": {
    "latitud": 8.242,
    "longitud": -73.359,
    "direccion": "Barrio Santa Clara",
    "municipio": "Ocaña"
  },
  "zonas": [
    {
      "id": 11,
      "emergenciaId": 6,
      "emergencia": "Vendaval barrio Santa Clara",
      "nombre": "Barrio Santa Clara",
      "latitud": 8.242,
      "longitud": -73.359,
      "gravedad": "media",
      "motivo": "Media porque: 35 personas afectadas (entre 21 y 100)",
      "personasAfectadas": 35
    }
  ]
}
```

### Manejo de errores estándar
| Código HTTP | Significado |
|---|---|
| `400` / `422` | Campos inválidos, tipo fuera de catálogo o coordenadas fuera de rango |
| `401` | Credenciales incorrectas o token Bearer ausente/inválido |
| `404` | Emergencia, ubicación, zona o reporte inexistente |
| `409` | Conflicto (ubicación ya registrada para esa emergencia) |
| `502` / `503` / `504` | Falla o timeout en la comunicación hacia `servicio-ubicacion` |

---

## 5. Modelo de datos y persistencia

- **Motor de base de datos:** PostgreSQL alojado en **Supabase** (con soporte SQLite local para pruebas rápidas sin red).
- **Script DDL y semilla:** `database/schema.sql`.

```mermaid
erDiagram
    USUARIOS ||--o{ REPORTES : genera
    EMERGENCIAS ||--o{ REPORTES : documenta
    EMERGENCIAS ||--|| UBICACIONES_EMERGENCIA : "se ubica en (lógica SOA)"
    EMERGENCIAS ||--o{ ZONAS : "afecta a (lógica SOA)"

    USUARIOS {
        int id PK
        string nombre
        string entidad
        string correo UK
        string clave
        string token
    }
    EMERGENCIAS {
        int id PK
        string nombre
        string tipo
        string descripcion
        string municipio
        datetime fecha_inicio
        boolean activa
        int zonas_monitoreadas
        int personas_registradas
    }
    REPORTES {
        int id PK
        int emergencia_id FK
        int usuario_id FK
        string tipo
        string formato
        boolean incluir_zonas
        datetime fecha
    }
    UBICACIONES_EMERGENCIA {
        int id PK
        int emergencia_id UK
        float latitud
        float longitud
        string direccion
        string municipio
        datetime actualizado
    }
    ZONAS {
        int id PK
        int emergencia_id
        string nombre
        float latitud
        float longitud
        int personas_afectadas
        int heridos
        int desaparecidos
        int fallecidos
        int viviendas_afectadas
        int recursos_disponibles
        int recursos_requeridos
        string necesidades
        datetime actualizado
    }
```

**[INSERTAR CAPTURA DEL SCHEMA / TABLE EDITOR DE SUPABASE CON LAS TABLAS CREADAS Y DATOS]**

---

## 6. Implementación tecnológica

- **Lenguaje y Framework:** Python 3.11+ con FastAPI, Pydantic v2, Uvicorn.
- **ORM y Driver BD:** SQLAlchemy 2.0 + `psycopg2-binary` (usando `NullPool` en entorno serverless Vercel).
- **Comunicación SOA:** `httpx` para peticiones HTTP síncronas entre `servicio-emergencias` y `servicio-ubicacion`.
- **Reportes:** `fpdf2` y módulo estándar `csv` generando archivos directamente en memoria (`bytes`) para compatibilidad con sistemas de archivos de solo lectura en Vercel.
- **Despliegue:** Dos proyectos independientes en Vercel (`servicio-ubicacion` y `servicio-emergencias`) configurados mediante `vercel.json` y `api/index.py`.
- **Repositorio GitHub:** `[COMPLETAR CON ENLACE AL REPOSITORIO GITHUB]`

---

## 7. Pruebas y validación

*(Completar estas evidencias una vez desplegados los servicios y ejecutadas las pruebas reales en Swagger/Postman)*

- **Prueba 1 (Swagger `/docs` de `servicio-emergencias`):**
  - `POST /auth/login` → `200 OK`
  - `GET /emergencias` → `200 OK`
  - `POST /emergencias` → `201 Created`
  - `GET /emergencias/{id}/ubicacion` → `200 OK`
  - `PATCH /emergencias/{id}` → `200 OK`
  - `DELETE /emergencias/{id}` → `200 OK`
- **Prueba 2 (Swagger `/docs` de `servicio-ubicacion`):**
  - `POST /zonas`, `PATCH /zonas/{id}`, `DELETE /zonas/{id}`
- **Prueba 3 (Comunicación inter-servicios y manejo de error `503`):**
  - Verificar `GET /health` en `servicio-emergencias` mostrando `servicioUbicacion.estado = "activo"`.

**[INSERTAR CAPTURAS DE SWAGGER / POSTMAN CON LAS PETICIONES EJECUTADAS]**

---

## 8. Integración con la aplicación móvil (Tópicos)

La aplicación Android (`com.ufpso.sentir`) del equipo de Tópicos consume directamente `servicio-emergencias` a través de Retrofit + Gson (`SentirApi.kt`).

| Pantalla Android | Endpoint consumido | Servicio SOA involucrado |
|---|---|---|
| Iniciar sesión | `POST /auth/login` | `servicio-emergencias` |
| Inicio | `GET /inicio` | `servicio-emergencias` |
| Emergencias activas | `GET /emergencias` | `servicio-emergencias` + `servicio-ubicacion` |
| Registrar emergencia | `POST /emergencias` | `servicio-emergencias` + `servicio-ubicacion` |
| Ubicación de la emergencia | `GET /emergencias/{id}/ubicacion` | `servicio-emergencias` + `servicio-ubicacion` |
| Panorama consolidado | `GET /emergencias/{id}/resumen` | `servicio-emergencias` + `servicio-ubicacion` |
| Mapa general y Zonas | `GET /zonas`, `GET /zonas/{id}` | `servicio-emergencias` → `servicio-ubicacion` |
| Hoja ¿Qué significa? | `GET /gravedad/criterios` | `servicio-emergencias` |
| Reportes y descargas | `POST /reportes`, `GET /reportes`, `GET /reportes/{id}/archivo` | `servicio-emergencias` + `servicio-ubicacion` |

**Acuerdo de integración:** Se mantuvieron exactamente los nombres de campos camelCase definidos en `Modelos.kt` para evitar modificaciones en las pantallas de Android; solo se requiere actualizar `URL_BASE` en `SentirApi.kt`.

**[INSERTAR CAPTURA DE LA APP ANDROID CONSUMIENDO LA API EN VERCEL]**

---

## 9. Resultados y conclusiones

### Estado actual
- **Implementado:** Microservicios `servicio-ubicacion` y `servicio-emergencias`, contratos HTTP entre servicios con compensación de errores, CRUD completo (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`), esquema PostgreSQL para Supabase (`schema.sql`), generación de reportes PDF/CSV en memoria y configuración de despliegue para Vercel (`vercel.json`).
- **Pendiente de ejecución por el equipo:** Crear el proyecto en Supabase, desplegar ambos servicios en Vercel, ejecutar las pruebas en vivo en `/docs` y adjuntar las capturas finales en este documento antes de exportar a PDF.

### Dificultades técnicas y soluciones aplicadas
1. **Desacople SOA sin romper la app móvil:** La app Android espera una sola `URL_BASE`; se resolvió haciendo que `servicio-emergencias` actúe como orquestador/fachada hacia `servicio-ubicacion` de forma transparente.
2. **Sistema de archivos de solo lectura en Vercel:** La API de pruebas original guardaba PDFs/CSVs en disco local; se reescribió `generar_archivo.py` para generar los binarios en memoria (`bytes`).
3. **Límites de conexión en Serverless:** Se configuró SQLAlchemy con `NullPool` cuando corre en Vercel para evitar saturar conexiones hacia Supabase.

---

## 10. Referencias y anexos

- Repositorio GitHub: `[COMPLETAR URL]`
- Swagger `servicio-emergencias`: `[COMPLETAR URL]/docs`
- Swagger `servicio-ubicacion`: `[COMPLETAR URL]/docs`
- Documentación de FastAPI: https://fastapi.tiangolo.com/
- Documentación de SQLAlchemy: https://docs.sqlalchemy.org/
- Documentación de Supabase: https://supabase.com/docs
- Documentación de Vercel Python Runtime: https://vercel.com/docs/functions/runtimes/python
