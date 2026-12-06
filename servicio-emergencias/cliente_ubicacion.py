import os
from typing import Optional
import httpx
from fastapi import HTTPException

UBICACION_SERVICE_URL = os.getenv("UBICACION_SERVICE_URL", "http://localhost:8001").rstrip("/")
SERVICE_API_KEY = os.getenv("SERVICE_API_KEY", "sentir-soa-internal-2026")
TIMEOUT_SEGUNDOS = float(os.getenv("SOA_TIMEOUT_SECONDS", "10.0"))


def _headers_internos() -> dict[str, str]:
    return {
        "X-Source-Service": "servicio-emergencias",
        "X-Service-Key": SERVICE_API_KEY,
    }


def _manejar_respuesta(resp: httpx.Response):
    if 200 <= resp.status_code < 300:
        return resp.json()
    try:
        detalle = resp.json().get("detail", resp.text)
    except Exception:
        detalle = resp.text or "Error en el servicio de ubicación"
    if resp.status_code in (400, 404, 409, 422):
        raise HTTPException(status_code=resp.status_code, detail=detalle)
    raise HTTPException(status_code=502, detail=f"Error en servicio-ubicacion ({resp.status_code}): {detalle}")


def _request(method: str, path: str, **kwargs):
    url = f"{UBICACION_SERVICE_URL}{path}"
    try:
        with httpx.Client(timeout=TIMEOUT_SEGUNDOS) as client:
            resp = client.request(method, url, headers=_headers_internos(), **kwargs)
        return _manejar_respuesta(resp)
    except HTTPException:
        raise
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Tiempo de espera agotado al consultar el servicio de ubicación",
        )
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"No se pudo conectar con servicio-ubicacion en {UBICACION_SERVICE_URL}: {exc}",
        )


def verificar_salud_ubicacion() -> dict:
    try:
        return _request("GET", "/health")
    except HTTPException as exc:
        return {"servicio": "servicio-ubicacion", "estado": "no_disponible", "detalle": exc.detail}


def registrar_ubicacion(
    emergencia_id: int,
    latitud: float,
    longitud: float,
    direccion: str,
    municipio: str,
    personas_afectadas: int = 0,
    heridos: int = 0,
    desaparecidos: int = 0,
    fallecidos: int = 0,
) -> dict:
    payload = {
        "emergenciaId": emergencia_id,
        "latitud": latitud,
        "longitud": longitud,
        "direccion": direccion,
        "municipio": municipio,
        "personasAfectadas": personas_afectadas,
        "heridos": heridos,
        "desaparecidos": desaparecidos,
        "fallecidos": fallecidos,
    }
    return _request("POST", "/ubicaciones", json=payload)


def obtener_ubicacion_emergencia(emergencia_id: int) -> dict:
    return _request("GET", f"/ubicaciones/emergencia/{emergencia_id}")


def actualizar_ubicacion_emergencia(
    emergencia_id: int,
    latitud: float,
    longitud: float,
    direccion: str,
    municipio: str,
) -> dict:
    payload = {
        "latitud": latitud,
        "longitud": longitud,
        "direccion": direccion,
        "municipio": municipio,
    }
    return _request("PUT", f"/ubicaciones/emergencia/{emergencia_id}", json=payload)


def eliminar_ubicacion_emergencia(emergencia_id: int) -> dict:
    return _request("DELETE", f"/ubicaciones/emergencia/{emergencia_id}")


def listar_zonas(
    emergencia_id: Optional[int] = None,
    gravedad: Optional[str] = None,
    emergencia_ids: Optional[list[int]] = None,
) -> list[dict]:
    params: dict[str, str | int] = {}
    if emergencia_id is not None:
        params["emergenciaId"] = emergencia_id
    if gravedad:
        params["gravedad"] = gravedad
    if emergencia_ids is not None:
        if not emergencia_ids:
            return []
        params["emergenciaIds"] = ",".join(str(i) for i in emergencia_ids)
    return _request("GET", "/zonas", params=params)


def obtener_zona(zona_id: int) -> dict:
    return _request("GET", f"/zonas/{zona_id}")
