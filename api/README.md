# SISBIBLIO API

API del Sistema Bibliotecario. Backend Python con **FastAPI**, organizado en
capas según Clean Architecture (ver `design.md` D7 del cambio OpenSpec
`sistema-bibliotecario-mvp`):

```
src/
  domain/          entidades y reglas puras (sin frameworks)
  application/     casos de uso + puertos (interfaces)
  infrastructure/  repositorios SQLAlchemy, hash, JWT, configuración
  interfaces/      routers FastAPI y schemas Pydantic
```

## Correr el proyecto

```bash
cd api
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\alembic upgrade head
.venv\Scripts\uvicorn src.interfaces.main:app --reload
```

- Documentación interactiva: <http://127.0.0.1:8000/docs>
- Health check: `GET /health`

## Tests

```bash
cd api
.venv\Scripts\python.exe -m pytest
```

## Endpoints de usuarios y autenticación

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| POST | `/api/auth/login` | — | Devuelve `access_token` (JWT) y el usuario |
| POST | `/api/users` | rol `bibliotecario` | Crea un usuario (nombre, correo único, identificación, tipo, rol, contraseña) |
| GET | `/api/users/me` | Bearer | Devuelve el usuario de la sesión actual |
| POST | `/api/users/{id}/deactivate` | rol `bibliotecario` | Desactiva una cuenta (no puede iniciar sesión ni tomar préstamos) |

### Ejemplos

```bash
# Login
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"biblio@uni.edu","password":"secret123"}'

# Crear usuario (requiere token de bibliotecario)
curl -X POST http://127.0.0.1:8000/api/users \
  -H "Authorization: Bearer <token>" -H "Content-Type: application/json" \
  -d '{"name":"Ana Alumna","email":"ana@uni.edu","id_number":"A-100",
       "user_type":"alumno","role":"usuario","password":"clave123"}'
```

### Códigos de estado

- `200` OK · `201` creado
- `401` credenciales inválidas / sesión ausente o expirada
- `403` rol insuficiente o cuenta inactiva
- `404` recurso no encontrado
- `409` conflicto (correo duplicado, ejemplar no disponible, límite alcanzado…)
- `400` validación de negocio

---

## Reglas de circulación

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| POST | `/api/loans` | rol `bibliotecario` | Presta un ejemplar disponible a un usuario activo |
| POST | `/api/loans/{id}/return` | rol `bibliotecario` | Devuelve el préstamo y libera el ejemplar |
| POST | `/api/loans/{id}/renew` | bibliotecario o dueño | Renueva el préstamo (extiende el vencimiento) |

Reglas aplicadas por el caso de uso (capa `application`), verificadas en
`tests/test_circulation.py`:

1. **Préstamo**: el ejemplar debe estar `available`; el usuario, activo y sin
   préstamos vencidos; y debe tener cupo según los **límites de la tabla
   `loan_limits`** (configurable por tipo de usuario: `max_loans`,
   `max_renewals`, `loan_days`). El vencimiento es `hoy + loan_days`.
   - Ejemplar no disponible → `409`
   - Límite alcanzado → `409`
   - Tiene material pendiente por devolver → `409`
2. **Devolución**: cierra el préstamo (`returned_at`) y el ejemplar vuelve a
   `available`. Devolver dos veces → `404` (el préstamo ya no está activo).
3. **Renovación**: incrementa `renewals_count` y extiende `due_at`. Se rechaza
   (`409`) cuando:
   - se alcanzó `max_renewals` para el tipo de usuario, o
   - la obra tiene **reservas pendientes** en cola (no se retrasa la cola).

---

## Reglas de reservas

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| POST | `/api/works/{id}/reserve` | cualquier usuario | Reserva una obra **sin copias disponibles** |
| GET | `/api/reservations` | usuario | Portal "mis reservas" (ejecuta además el barrido de caducidad) |
| POST | `/api/reservations/{id}/cancel` | dueño | Cancela su propia reserva (pendiente o lista) |
| POST | `/api/reservations/{id}/pickup` | rol `bibliotecario` | Recoge el ejemplar apartado: **completa la reserva** y crea el préstamo |

Reglas aplicadas (capa `application`), verificadas en
`tests/test_reservations.py`:

1. **Reservar** solo si la obra no tiene copias disponibles; una sola reserva
   activa por usuario y obra; requiere sesión.
   - Con copia disponible → `409` · duplicada → `409` · sin sesión → `401`
2. **Cola FIFO**: al devolver un ejemplar con reservas en cola, el más antiguo
   pasa a `ready` ("lista para recoger") con fecha límite; el ejemplar queda
   `reserved` (apartado). Sin cola → `available`.
3. **Recogida** (`pickup`): reserva → `completed` y se crea el préstamo con las
   reglas normales. Se rechaza (`409`) con préstamo vencido o límite alcanzado.
4. **Caducidad**: si pasa `ready_until` sin recoger, la reserva → `expired` y el
   ejemplar se reasigna a la siguiente de la cola (o vuelve a `available`).
   La ventana es configurable en la tabla `app_settings` (clave `pickup_days`,
   por defecto 3 días).
5. **Cancelación**: solo el dueño (`403` si no); `pending` o `ready` →
   `canceled`; si tenía ejemplar apartado, se reasigna a la siguiente.

Frontend: `web/src/features/reservations/` (botón "Reservar" en la obra y
portal "Mis reservas"), con pruebas en `reservations.test.tsx`.

---

## OPAC (consulta pública)

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| GET | `/api/works?q=<texto>` | — | Búsqueda pública: `{query, message, results}`; sin coincidencias, `message` = `Sin resultados para "<término>"` |
| GET | `/api/works/{id}` | — | Detalle: obra + `copies` con estado; `available` = al menos un ejemplar `available` |

El detalle refleja el estado real del ejemplar: `available`, `loaned`,
`reserved` ("apartado") u `out_of_service`. Verificado en
`tests/test_opac.py`; frontend en `web/src/features/opac/`.

---

## Reportes (solo bibliotecario)

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/reports/active-loans` | Préstamos activos, con filtros `user_id` y `due_before` |
| GET | `/api/reports/due-dates?end=<fecha>` | `overdue` (vencidos) y `upcoming` (por vencer) hasta la fecha |
| GET | `/api/reports/most-loaned?start&end` | Obras ordenadas por cantidad de préstamos en el rango |
| GET | `/api/reports/overdue-users` | Usuarios con préstamos vencidos, ordenados por cantidad |

Todos requieren `Authorization: Bearer` con rol `bibliotecario` (`403` en
caso contrario). Verificados en `tests/test_reports.py`; frontend en
`web/src/features/reports/`.

---

*(Guía de recorrido manual de punta a punta: `../README.md`.)*
