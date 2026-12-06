# SENTIR — Backend SOA (Módulo Autoridad / Organización)

Backend basado en **Arquitectura Orientada a Servicios (SOA)** desarrollado con **Python + FastAPI**, persistencia en **Supabase (PostgreSQL)** y listo para despliegue serverless en **Vercel**.

Implementa al 100 % los contratos REST/JSON requeridos por la aplicación móvil Android del equipo de Tópicos (`sentir-app`), agregando comunicación inter-servicios, operaciones CRUD completas (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`) y documentación interactiva OpenAPI/Swagger (`/docs`).

---

## 1. Arquitectura SOA

```
App Android (Tópicos) / Swagger
         │  HTTP + JSON (Bearer Token)
         ▼
┌───────────────────────────────────────────────────────────┐
│  servicio-emergencias (Puerto 8000 / Vercel Proyecto 2)   │
│  - Autenticación (/auth/login) y Tablero (/inicio)        │
│  - CRUD Emergencias (/emergencias, PUT, PATCH, DELETE)    │
│  - Orquestación SOA de Gravedad y Resumen                 │
│  - Reportes PDF/CSV en memoria (/reportes)                │
└───────────────────────────┬───────────────────────────────┘
                            │  HTTP + JSON (httpx)
                            │  UBICACION_SERVICE_URL
                            ▼
┌───────────────────────────────────────────────────────────┐
│  servicio-ubicacion (Puerto 8001 / Vercel Proyecto 1)     │
│  - Registro y consulta de ubicaciones (/ubicaciones)      │
│  - CRUD completo de zonas afectadas (/zonas, PATCH/DELETE)│
│  - Cálculo de gravedad por zona                           │
└───────────────────────────┬───────────────────────────────┘
                            │  SQLAlchemy (PostgreSQL)
                            ▼
                 Supabase / PostgreSQL
```

---

## 2. Configurar Base de Datos en Supabase (PostgreSQL)

1. Crea un proyecto gratuito en [Supabase](https://supabase.com).
2. Entra a **SQL Editor** → **New query**, pega el contenido de `database/schema.sql` y ejecútalo (**Run**).
   - Esto crea las 5 tablas (`usuarios`, `emergencias`, `reportes`, `ubicaciones_emergencia`, `zonas`) e inserta los datos iniciales de prueba.
   - Usuario de prueba: `gestion.riesgo@ocana.gov.co` / `sentir2026`.
3. En **Project Settings → Database → Connection string**, copia la URL del **Transaction pooler** (puerto `6543`) o **Session pooler**:
   ```text
   postgresql://postgres.<REF>:<TU_PASSWORD>@aws-0-<REGION>.pooler.supabase.com:6543/postgres
   ```

---

## 3. Ejecutar localmente (Pruebas antes de subir a Vercel)

> Requiere **Python 3.10 o superior** (si no lo tienes instalado en Windows, descárgalo desde python.org marcando *"Add Python to PATH"*).

Instala dependencias en ambos servicios:

```powershell
cd servicio-ubicacion
pip install -r requirements.txt

cd ..\servicio-emergencias
pip install -r requirements.txt
```

Si quieres probar contra Supabase en local, define `DATABASE_URL` en la terminal (si no la defines, cada servicio usa SQLite local automáticamente para pruebas rápidas).

Ejecuta ambos servicios con el script incluido:

```powershell
.\run_local.ps1
```

O manualmente en dos terminales:
- Terminal 1 (`servicio-ubicacion`): `cd servicio-ubicacion; uvicorn main:app --reload --port 8001`
- Terminal 2 (`servicio-emergencias`): `cd servicio-emergencias; $env:UBICACION_SERVICE_URL="http://localhost:8001"; uvicorn main:app --reload --port 8000`

Swagger disponible en:
- `http://localhost:8000/docs` (API Principal - Emergencias)
- `http://localhost:8001/docs` (Microservicio de Ubicación y Zonas)

---

## 4. Despliegue en Vercel (2 Proyectos SOA)

Sube esta carpeta `SENTIR_Backend_SOA` a un repositorio de GitHub y crea **dos proyectos en Vercel** apuntando al mismo repositorio:

### Paso A: Desplegar `servicio-ubicacion`
1. En Vercel: **Add New Project** → selecciona tu repositorio.
2. En **Root Directory**, selecciona `servicio-ubicacion`.
3. En **Environment Variables**, agrega:
   - `DATABASE_URL` = tu cadena PostgreSQL de Supabase.
4. Haz clic en **Deploy** y copia la URL generada (ej. `https://sentir-ubicacion.vercel.app`).
5. Verifica `https://sentir-ubicacion.vercel.app/docs` y `/health`.

### Paso B: Desplegar `servicio-emergencias` (URL para Tópicos)
1. En Vercel: **Add New Project** → selecciona el mismo repositorio.
2. En **Root Directory**, selecciona `servicio-emergencias`.
3. En **Environment Variables**, agrega:
   - `DATABASE_URL` = tu misma cadena PostgreSQL de Supabase.
   - `UBICACION_SERVICE_URL` = la URL de Vercel del Paso A (sin barra al final, ej. `https://sentir-ubicacion.vercel.app`).
4. Haz clic en **Deploy** y copia la URL generada (ej. `https://sentir-emergencias.vercel.app`).
5. Verifica `https://sentir-emergencias.vercel.app/health` — debe mostrar `"servicioUbicacion": {"estado": "activo", ...}`.

---

## 5. Integración con la App Android (Equipo Tópicos)

Las compañeras de Tópicos solo deben actualizar `URL_BASE` en `SentirApi.kt` con la URL de Vercel de `servicio-emergencias`:

```kotlin
const val URL_BASE = "https://TU-PROYECTO-EMERGENCIAS.vercel.app/"
```

Ver la plantilla completa de respuesta en `documento/Respuesta_Equipo_Topicos.md`.
