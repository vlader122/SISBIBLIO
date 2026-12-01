# SISBIBLIO

Sistema bibliotecario MVP: catálogo (OPAC), circulación, reservas, usuarios y
reportes. Backend FastAPI + frontend React/TypeScript (ver `api/README.md`
para las reglas de negocio y `web/README.md` para el stack del frontend).

## Puesta en marcha

```bash
# 1. Base de datos y datos de demostración
cd api
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\alembic upgrade head
.venv\Scripts\python -m scripts.seed      # seed idempotente (opcional pero recomendado)

# 2. API
.venv\Scripts\uvicorn src.interfaces.main:app --reload   # http://127.0.0.1:8000

# 3. Frontend (otra terminal)
cd web
npm install
npm run dev                              # http://localhost:5173
```

Cuentas del seed (contraseña `secret123` para todas):

| Correo | Rol | Tipo |
|---|---|---|
| `biblio@uni.edu` | bibliotecario | staff |
| `alumna@uni.edu` | usuario | alumno |
| `docente@uni.edu` | usuario | docente |
| `staff@uni.edu` | usuario | staff |

## Guía: recorrido manual de punta a punta

Cada paso se comporta según la spec indicada. Los `curl` usan
`http://127.0.0.1:8000`; en la app web se hace lo mismo desde las pantallas.

### 1. Login (spec `user-management`)

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"biblio@uni.edu","password":"secret123"}'
# → 200 { access_token, user }   ·  clave incorrecta → 401
```

En la app: la pantalla inicial es el login; con rol `bibliotecario` aparecen
Catálogo, Usuarios, Circulación y Reportes.

### 2. Alta de obra (spec `catalog`, solo bibliotecario)

```bash
curl -X POST http://127.0.0.1:8000/api/works \
  -H "Authorization: Bearer <token>" -H "Content-Type: application/json" \
  -d '{"title":"Cálculo","author":"Larson","publisher":"McGraw-Hill","year":2018}'
# → 201   ·  sin título → 400   ·  sin rol bibliotecario → 403

curl -X POST http://127.0.0.1:8000/api/works/<id>/copies \
  -H "Authorization: Bearer <token>" -H "Content-Type: application/json" \
  -d '{"inventory_code":"CAL-99"}'
# → 201 (ejemplar `available`)  ·  código repetido → 409
```

### 3. Préstamo (spec `circulation`)

```bash
curl -X POST http://127.0.0.1:8000/api/loans \
  -H "Authorization: Bearer <token>" -H "Content-Type: application/json" \
  -d '{"copy_id":<ejemplar>,"user_id":<usuario>}'
# → 201   ·  no disponible → 409   ·  límite → 409   ·  vencidos → 409
```

### 4. Reserva de la obra (spec `reservations`)

Con el único ejemplar prestado, la obra queda sin copias disponibles:

```bash
curl -X POST http://127.0.0.1:8000/api/works/<id>/reserve \
  -H "Authorization: Bearer <token_de_usuario>"
# → 201 (pending)   ·  con copia disponible → 409   ·  duplicada → 409
```

### 5. Devolución con reserva en cola (spec `reservations`)

```bash
curl -X POST http://127.0.0.1:8000/api/loans/<id>/return \
  -H "Authorization: Bearer <token>"
# → 200   ·  la reserva más antigua pasa a `ready` con fecha límite de
#           recogida y el ejemplar queda `reserved` (apartado)
```

### 6. Recogida (spec `reservations`, solo bibliotecario)

```bash
curl -X POST http://127.0.0.1:8000/api/reservations/<id>/pickup \
  -H "Authorization: Bearer <token>"
# → 200   ·  reserva → `completed` y se crea el préstamo
```

### 7. Reportes (spec `reports`, solo bibliotecario)

```bash
curl -H "Authorization: Bearer <token>" http://127.0.0.1:8000/api/reports/active-loans
curl -H "Authorization: Bearer <token>" "http://127.0.0.1:8000/api/reports/due-dates?end=2026-12-31"
curl -H "Authorization: Bearer <token>" "http://127.0.0.1:8000/api/reports/most-loaned?start=2026-01-01&end=2026-12-31"
curl -H "Authorization: Bearer <token>" http://127.0.0.1:8000/api/reports/overdue-users
```

### 8. Búsqueda pública OPAC (spec `opac`, sin token)

```bash
curl "http://127.0.0.1:8000/api/works?q=c%C3%A1lculo"
# → 200 { query, message, results }   ·  sin coincidencias → message
#       "Sin resultados para \"<término>\""   ·  detalle → /api/works/<id>
```

## Tests

```bash
cd api && .venv\Scripts\python.exe -m pytest   # suite completa
cd web && npm test                             # pruebas de componentes
```
