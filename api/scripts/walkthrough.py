"""Recorrido manual de punta a punta (tarea 9.3).

Ejecuta la guía de ``README.md`` contra una API en ejecución y verifica
que cada paso se comporta según su spec:

    login -> alta de obra -> préstamo -> devolución -> reserva ->
    recogida -> reporte -> búsqueda pública

Uso (con la API levantada en otro proceso)::

    python -m scripts.walkthrough [--base http://127.0.0.1:8000]

Sale con código 0 si todos los pasos pasan; 1 si alguno falla.
"""
from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta

import httpx

_checks: list[tuple[str, bool, str]] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    _checks.append((name, bool(condition), detail))
    mark = "PASS" if condition else "FAIL"
    suffix = f"  <- {detail}" if detail and not condition else ""
    print(f"  [{mark}] {name}{suffix}")


def run(base: str) -> int:
    client = httpx.Client(base_url=base, timeout=15.0)
    try:
        _steps(client)
    except httpx.HTTPError as exc:
        print(f"\nNo se pudo contactar la API en {base}: {exc}", file=sys.stderr)
        return 2
    passed = sum(1 for _, ok, _ in _checks if ok)
    failed = len(_checks) - passed
    print("\n================================")
    print(f"Verificaciones OK: {passed}   Fallos: {failed}")
    return 1 if failed else 0


def _steps(c: httpx.Client) -> None:
    # --- 1. Login (spec user-management) ----------------------------
    print("\n== 1. Login (spec user-management) ==")
    r = c.post("/api/auth/login", json={"email": "biblio@uni.edu", "password": "secret123"})
    check("login bibliotecario 200 con token", r.status_code == 200
          and r.json().get("access_token") and r.json()["user"]["role"] == "bibliotecario",
          f"status={r.status_code}")
    token = r.json().get("access_token", "")
    auth = {"Authorization": f"Bearer {token}"}
    r = c.post("/api/auth/login", json={"email": "biblio@uni.edu", "password": "mala"})
    check("clave incorrecta 401", r.status_code == 401, f"status={r.status_code}")

    # --- 2. Alta de obra + ejemplar (spec catalog) -------------------
    print("\n== 2. Alta de obra + ejemplar (spec catalog) ==")
    r = c.post("/api/works", json={"title": "Álgebra lineal", "author": "Strang",
                                   "publisher": "MIT Press", "year": 2016}, headers=auth)
    check("alta de obra 201", r.status_code == 201 and r.json().get("id", 0) > 0,
          f"status={r.status_code}")
    work_id = r.json()["id"]
    r = c.post(f"/api/works/{work_id}/copies", json={"inventory_code": "ALG-1"}, headers=auth)
    check("ejemplar 201 (available)", r.status_code == 201, f"status={r.status_code}")
    copy_id = r.json()["id"]
    r = c.post("/api/works", json={"author": "SinTitulo"}, headers=auth)
    check("obra sin título 400 (validación de dominio)", r.status_code == 400,
          f"status={r.status_code}")
    r = c.post("/api/works", json={"title": "X", "author": "Y"})
    check("alta sin token 401", r.status_code == 401, f"status={r.status_code}")

    # --- 3. Préstamo (spec circulation) ------------------------------
    print("\n== 3. Préstamo (spec circulation) ==")
    r = c.get("/api/users", headers=auth)
    users = {u["email"]: u for u in r.json()}
    check("listado de usuarios 200 (bibliotecario)",
          r.status_code == 200 and "alumna@uni.edu" in users and "staff@uni.edu" in users,
          f"status={r.status_code}")
    alumna, staff = users["alumna@uni.edu"], users["staff@uni.edu"]

    r = c.post("/api/loans", json={"copy_id": copy_id, "user_id": alumna["id"]}, headers=auth)
    check("préstamo 201", r.status_code == 201, f"status={r.status_code}: {r.text[:120]}")
    loan1 = r.json()["id"]
    r = c.get(f"/api/works/{work_id}")
    status = {cp["inventory_code"]: cp["status"] for cp in r.json()["copies"]}
    check("el ejemplar queda loaned", status.get("ALG-1") == "loaned", str(status))
    r = c.post("/api/loans", json={"copy_id": copy_id, "user_id": alumna["id"]}, headers=auth)
    check("doble préstamo 409 (no disponible)", r.status_code == 409,
          f"status={r.status_code}")

    # --- 4. Devolución (spec circulation) ----------------------------
    print("\n== 4. Devolución (spec circulation) ==")
    r = c.post(f"/api/loans/{loan1}/return", headers=auth)
    check("devolución 200", r.status_code == 200, f"status={r.status_code}")
    r = c.get(f"/api/works/{work_id}")
    status = {cp["inventory_code"]: cp["status"] for cp in r.json()["copies"]}
    check("el ejemplar vuelve a available", status.get("ALG-1") == "available", str(status))
    r = c.post(f"/api/loans/{loan1}/return", headers=auth)
    check("devolver dos veces 404", r.status_code == 404, f"status={r.status_code}")

    # --- 5. Préstamo a otro usuario + reserva (spec reservations) ----
    print("\n== 5. Préstamo a otro usuario + reserva (spec reservations) ==")
    r = c.post("/api/loans", json={"copy_id": copy_id, "user_id": staff["id"]}, headers=auth)
    check("préstamo al staff 201", r.status_code == 201,
          f"status={r.status_code}: {r.text[:120]}")
    loan2 = r.json()["id"]

    r = c.post("/api/auth/login", json={"email": "alumna@uni.edu", "password": "secret123"})
    token_alumna = r.json()["access_token"]
    auth_alumna = {"Authorization": f"Bearer {token_alumna}"}
    r = c.post(f"/api/works/{work_id}/reserve", headers=auth_alumna)
    check("reserva 201 pending (obra sin copias disponibles)",
          r.status_code == 201 and r.json().get("status") == "pending",
          f"status={r.status_code}: {r.text[:120]}")
    res_id = r.json()["id"]
    r = c.post(f"/api/works/{work_id}/reserve", headers=auth_alumna)
    check("reserva duplicada 409", r.status_code == 409, f"status={r.status_code}")

    # --- 6. Devolución con cola (spec reservations) ------------------
    print("\n== 6. Devolución con cola -> lista para recoger ==")
    r = c.post(f"/api/loans/{loan2}/return", headers=auth)
    check("devolución 200", r.status_code == 200, f"status={r.status_code}")
    r = c.get("/api/reservations", headers=auth_alumna)
    res = next((x for x in r.json() if x["id"] == res_id), None)
    check("la reserva pasa a ready con fecha límite",
          res and res["status"] == "ready" and res["ready_until"],
          str(res))
    r = c.get(f"/api/works/{work_id}")
    status = {cp["inventory_code"]: cp["status"] for cp in r.json()["copies"]}
    check("el ejemplar queda reserved (apartado)", status.get("ALG-1") == "reserved",
          str(status))

    # --- 7. Recogida (spec reservations) -----------------------------
    print("\n== 7. Recogida (spec reservations) ==")
    r = c.post(f"/api/reservations/{res_id}/pickup", headers=auth)
    check("pickup 200", r.status_code == 200, f"status={r.status_code}: {r.text[:120]}")
    r = c.get("/api/reservations", headers=auth_alumna)
    res = next((x for x in r.json() if x["id"] == res_id), None)
    check("la reserva queda completed", res and res["status"] == "completed", str(res))
    r = c.get("/api/reports/active-loans", headers=auth)
    check("el pickup creó el préstamo",
          any(row["copy_id"] == copy_id for row in r.json()))

    # --- 8. Reportes (spec reports) ----------------------------------
    print("\n== 8. Reportes (spec reports) ==")
    r = c.get("/api/reports/active-loans", headers=auth)
    check("active-loans 200 con filas", r.status_code == 200 and len(r.json()) > 0,
          f"status={r.status_code}")
    r = c.get("/api/reports/active-loans", params={"user_id": 999999}, headers=auth)
    check("active-loans con filtro user_id 200", r.status_code == 200,
          f"status={r.status_code}")
    end = (date.today() + timedelta(days=30)).isoformat()
    r = c.get("/api/reports/due-dates", params={"end": end}, headers=auth)
    body = r.json() if r.status_code == 200 else {}
    check("due-dates 200 con overdue y upcoming",
          r.status_code == 200 and "overdue" in body and "upcoming" in body,
          f"status={r.status_code}")
    start = (date.today() - timedelta(days=90)).isoformat()
    r = c.get("/api/reports/most-loaned", params={"start": start, "end": date.today().isoformat()},
              headers=auth)
    check("most-loaned 200", r.status_code == 200, f"status={r.status_code}")
    r = c.get("/api/reports/overdue-users", headers=auth)
    check("overdue-users 200 (el seed dejó un vencido)",
          r.status_code == 200 and len(r.json()) >= 1, f"status={r.status_code}")
    r = c.get("/api/reports/active-loans", headers=auth_alumna)
    check("reportes rechazan rol usuario 403", r.status_code == 403,
          f"status={r.status_code}")

    # --- 9. Búsqueda pública OPAC (spec opac, sin token) -------------
    print("\n== 9. Búsqueda pública OPAC (spec opac, sin token) ==")
    r = c.get("/api/works", params={"q": "Álgebra"})
    body = r.json()
    check("búsqueda 200 sin token con resultados",
          r.status_code == 200 and any(w["title"] == "Álgebra lineal"
                                       for w in body.get("results", [])),
          f"status={r.status_code}: {r.text[:160]}")
    check("la respuesta trae query y message",
          "query" in body and "message" in body, str(list(body)))
    r = c.get("/api/works", params={"q": "zzzznoexiste"})
    body = r.json()
    check("sin resultados -> message con el término",
          r.status_code == 200 and body.get("results") == []
          and "Sin resultados" in (body.get("message") or ""),
          str(body))
    r = c.get(f"/api/works/{work_id}")
    detail = r.json()
    check("detalle 200 con copias y available",
          r.status_code == 200 and len(detail.get("copies", [])) >= 1
          and "available" in detail, f"status={r.status_code}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    return run(args.base)


if __name__ == "__main__":
    sys.exit(main())
