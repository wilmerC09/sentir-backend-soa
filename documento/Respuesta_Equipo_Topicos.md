# Respuesta lista para enviar al equipo de Tópicos

> Reemplaza `https://TU-API-EMERGENCIAS.vercel.app` con la URL real que te dé Vercel al desplegar `servicio-emergencias` y confirma la fecha estimada antes de enviarlo.

---

¡Hola chicas! 🙌 Listo, ya tenemos la API del módulo Autoridad / Organización montada en arquitectura SOA con FastAPI + Supabase y desplegada en Vercel. Les dejo todos los datos para que la conecten de una vez:

✅ **URL base en Vercel:**
`https://TU-API-EMERGENCIAS.vercel.app/`

✅ **Documentación interactiva (Swagger):**
`https://TU-API-EMERGENCIAS.vercel.app/docs`

✅ **Token y encabezados:**
- Todos los endpoints de la app (excepto `POST /auth/login` y `GET /gravedad/criterios`) piden el encabezado:
  `Authorization: Bearer <token>`
- El token se obtiene haciendo `POST /auth/login` con:
  ```json
  {
    "correo": "gestion.riesgo@ocana.gov.co",
    "clave": "sentir2026"
  }
  ```
- **Nota:** Respetamos exactamente todos los nombres de campos que definieron en `Modelos.kt` y `SentirApi.kt` (incluyendo los 3 endpoints de la guía y también `/inicio`, `/emergencias/{id}/resumen`, `/zonas`, `/zonas/{id}`, `/gravedad/criterios` y `/reportes`), así que solo necesitan cambiar `URL_BASE` en `SentirApi.kt`.

✅ **Ejemplos reales de respuesta de los 3 endpoints de la guía:**

1️⃣ **GET `/emergencias`** (`200 OK`)
```json
[
  {
    "id": 2,
    "nombre": "Inundación Río Tejo",
    "tipo": "inundacion",
    "descripcion": "Desbordamiento del río Tejo por lluvias continuas",
    "municipio": "Ocaña",
    "fechaInicio": "18 sep. 2026",
    "gravedad": "media",
    "motivo": "Media porque: 64 personas afectadas (entre 21 y 100)",
    "zonasAfectadas": 2,
    "personasAfectadas": 94
  }
]
```

2️⃣ **POST `/emergencias`** (`201 Created`)
Envío:
```json
{
  "nombre": "Vendaval barrio Santa Clara",
  "tipo": "otro",
  "descripcion": "Techos levantados por el viento",
  "municipio": "Ocaña",
  "direccion": "Barrio Santa Clara",
  "latitud": 8.2420,
  "longitud": -73.3590,
  "personasAfectadas": 35,
  "heridos": 2,
  "desaparecidos": 0,
  "fallecidos": 0
}
```
Respuesta:
```json
{
  "id": 6,
  "nombre": "Vendaval barrio Santa Clara",
  "tipo": "otro",
  "descripcion": "Techos levantados por el viento",
  "municipio": "Ocaña",
  "fechaInicio": "5 dic. 2026",
  "gravedad": "media",
  "motivo": "Media porque: 35 personas afectadas (entre 21 y 100)",
  "zonasAfectadas": 1,
  "personasAfectadas": 35
}
```

3️⃣ **GET `/emergencias/6/ubicacion`** (`200 OK`)
*(Internamente nuestra API de Emergencias consulta a nuestro microservicio de Ubicación y arma esta respuesta)*:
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

Ya la pueden probar desde hoy mismo y nos avisan si necesitan algún ajuste. 🚀
