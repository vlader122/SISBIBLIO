"""Smoke 8.6/8.7: reserva desde el OPAC y selector de circulación."""
import sys
import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8124"
passed = failed = 0


def check(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"  [PASS] {name}")
    else:
        failed += 1
        print(f"  [FAIL] {name} {extra}")


c = httpx.Client(base_url=BASE, timeout=10.0)

# login bibliotecario
r = c.post("/api/auth/login", json={"email": "biblio@uni.edu", "password": "secret123"})
check("login 200", r.status_code == 200, r.text)
tok = {"Authorization": f"Bearer {r.json()['access_token']}"}
me = c.get("/api/users/me", headers=tok).json()

# usuario sin reservas previas, para el flujo del OPAC
r_s = c.post("/api/auth/login", json={"email": "staff@uni.edu", "password": "secret123"})
check("login staff 200", r_s.status_code == 200, r_s.text)
tok_s = {"Authorization": f"Bearer {r_s.json()['access_token']}"}

# --- 8.7: selector de ejemplares disponibles con título de obra ---
print("== Selector de circulación (GET /api/copies) ==")
r = c.get("/api/copies?status=available", headers=tok)
check("200 bibliotecario", r.status_code == 200, r.text)
rows = r.json() if r.status_code == 200 else []
check("filas con work_title", len(rows) > 0 and all("work_title" in x for x in rows),
      str(rows[:1]))
check("solo disponibles", all(x["status"] == "available" for x in rows))

# rol usuario → 403
r_u = c.post("/api/auth/login", json={"email": "alumna@uni.edu", "password": "secret123"})
tok_u = {"Authorization": f"Bearer {r_u.json()['access_token']}"}
r = c.get("/api/copies?status=available", headers=tok_u)
check("403 rol usuario", r.status_code == 403, str(r.status_code))

# --- 8.7: préstamo eligiendo por ID de los desplegables ---
print("== Préstamo con ejemplar+usuario de los selectores ==")
if rows:
    r = c.post("/api/loans", json={"copy_id": rows[0]["id"], "user_id": me["id"]}, headers=tok)
    check("préstamo 201", r.status_code == 201, r.text)
    loan_id = r.json().get("id")
    # el ejemplar deja de estar en el selector
    r2 = c.get("/api/copies?status=available", headers=tok)
    check("ejemplar fuera del selector",
          r2.status_code == 200 and rows[0]["id"] not in [x["id"] for x in r2.json()])
    # devolución para no dejar residuos
    r3 = c.post(f"/api/loans/{loan_id}/return", headers=tok)
    check("devolución 200", r3.status_code == 200, r3.text)

# --- 8.6: reserva desde el OPAC (flujo del usuario) ---
print("== Reserva desde el OPAC ==")
# 1) buscar una obra sin disponibilidad (seed: Cálculo sin copias libres)
found = None
for q in ("Cálculo", "Química"):
    r = c.get("/api/works", params={"q": q})
    if r.status_code == 200:
        for w in r.json()["results"]:
            if w["available"] is False:
                found = w
                break
    if found:
        break
check("obra sin disponibilidad en el OPAC", found is not None)
if found:
    # 2) detalle con copias
    d = c.get(f"/api/works/{found['id']}").json()
    check("detalle con copias", len(d["copies"]) > 0)
    check("detalle available=False", d["available"] is False)
    # 3) reservar (como lo haría el usuario desde el botón)
    r = c.post(f"/api/works/{found['id']}/reserve", headers=tok_s)
    check("reserve 201", r.status_code == 201, r.text)
    if r.status_code == 201:
        res_id = r.json()["id"]
        # 4) la reserva aparece en "Mis reservas"
        r = c.get("/api/reservations", headers=tok_s)
        check("reserva en el listado",
              r.status_code == 200 and any(x["id"] == res_id for x in r.json()))
    # 5) reserva duplicada → 409 (mensaje que vería el usuario)
    r = c.post(f"/api/works/{found['id']}/reserve", headers=tok_s)
    check("duplicada 409", r.status_code == 409, str(r.status_code))
    # 6) obra con disponibilidad → rechazo (si existe alguna)
    r = c.get("/api/works", params={"q": ""})
    with_avail = next((w for w in r.json()["results"] if w["available"]), None)
    if with_avail:
        r = c.post(f"/api/works/{with_avail['id']}/reserve", headers=tok_s)
        check("con material 409", r.status_code == 409, str(r.status_code))

print(f"\n{passed} pasaron, {failed} fallaron")
sys.exit(1 if failed else 0)
