# Design

## Context

El proyecto parte de un repositorio vacío (solo existe la estructura OpenSpec). El alcance y las reglas de negocio están fijados en `proposal.md` y las seis specs delta de este cambio. Stack elegido por el usuario: **Python** para el backend y **React** para el frontend. No hay código previo, dependencias existentes ni integraciones externas que considerar.

## Goals / Non-Goals

**Goals:**

- Establecer la arquitectura base del sistema (API, base de datos, frontend) de forma simple de ejecutar y mantener en un entorno de curso/desarrollo local.
- Definir el modelo de datos que soporta las seis capacidades del MVP.
- Garantizar que la autorización (roles) y las reglas de circulación (límites, vencimientos) estén centralizadas, no dispersas por los endpoints.

**Non-Goals:**

- Rendimiento a escala multi-campus o alta disponibilidad (no aplica al MVP).
- Integración con sistemas académicos, multas o adquisiciones (ver fuera de alcance en la propuesta).
- Infraestructura de despliegue en la nube (el MVP corre local; el despliegue real es una decisión posterior).

## Decisions

### D1: Framework backend — FastAPI (vs. Django)

FastAPI expone una API REST con validación automática de esquemas (Pydantic) y documentación interactiva generada, ideal para un frontend React que consume JSON. Django traería admin y ORM integrados pero arrastra más convención de la que necesitamos.

- **Alternativa considerada:** Django REST Framework — más "incluido por defecto", pero el admin de Django no sustituye la UI React que se quiere construir.
- **Decisión:** FastAPI + SQLAlchemy (ORM) + Alembic (migraciones).

### D2: Base de datos — SQLite en desarrollo, PostgreSQL en producción

SQLite cero configuración para desarrollar y correr el proyecto en cualquier máquina del curso; el esquema se define con SQLAlchemy para que cambiar a PostgreSQL sea un cambio de cadena de conexión y poco más.

- **Alternativa considerada:** PostgreSQL desde el día 1 — más realista, pero añade un paso de instalación que retrasa el arranque sin aportar valor al MVP.
- **Riesgo:** diferencias sutiles entre dialectos (p. ej. tipos de fecha). **Mitigación:** usar solo tipos portables de SQLAlchemy y una migración de humo en PostgreSQL cuando se decida el despliegue.

### D3: Frontend — React con Vite y TypeScript

Vite da arranque inmediato; TypeScript reduce errores de contrato con la API. El frontend consume la API mediante un cliente HTTP centralizado (fetch/axios) que inyecta el token de sesión.

- **Alternativa considerada:** JavaScript sin tipar — más rápido al inicio, pero los contratos de la API (préstamos, usuarios) son exactamente donde los errores de tipo duelen.

### D4: Autenticación y autorización — JWT con verificación por rol en cada endpoint

Login devuelve un JWT; cada endpoint protegido verifica token vigente y rol (`bibliotecario`, `usuario`, `invitado`). Las reglas de negocio de circulación y reservas (límites, vencimientos, cola FIFO, estado del ejemplar) viven en los **casos de uso de la capa `application/`** (ver D7), no en los endpoints, para que sean testables de forma unitaria sin HTTP.

- **Alternativa considerada:** sesiones de servidor — más simple de revocar, pero añade estado compartido entre procesos sin necesidad en el MVP.

### D5: Estructura del repositorio — monorepo con dos carpetas

```
SISBIBLIO/
  api/          # FastAPI organizado en capas (ver D7)
  web/          # React + Vite: src/features/{catalog,users,circulation,reservations,opac,reports}/
  openspec/     # planificación (ya existe)
```

Cada capacidad del MVP tiene su feature en el frontend y sus casos de uso + endpoints en el backend, alineados 1:1 con las specs.

### D6: Modelo de datos principal

```
users(id, name, email UNIQUE, id_number, user_type[alumno|docente|staff],
      role[bibliotecario|usuario], active, password_hash)
works(id, title, author, publisher, year, isbn, subjects[])
copies(id, work_id FK, inventory_code UNIQUE,
       status[available|loaned|reserved|out_of_service])
loans(id, copy_id FK, user_id FK, loaned_at, due_at, returned_at NULL,
      renewals_count)
reservations(id, work_id FK, user_id FK, copy_id FK NULL,
             status[pending|ready|completed|expired|canceled],
             created_at, ready_until NULL)   # FIFO por (work_id, created_at)
loan_limits(user_type PK, max_loans, max_renewals, loan_days)  # configurable
app_settings(key PK, value)                  # p. ej. pickup_days (ventana de recogida)
```

`loan_limits` y `app_settings` son tablas configurables (no constantes) para cumplir que los límites y la ventana de recogida son ajustables sin tocar código. El estado del ejemplar se deriva/actualiza transaccionalmente con el préstamo, la devolución o el apartado, para que "prestado no se puede prestar de nuevo" sea imposible a nivel de datos.

### D7: Backend con Clean Architecture en capas

El backend se organiza en cuatro capas con la regla de dependencia clásica: **las capas externas dependen de las internas; el dominio no depende de nada**.

```
api/
  src/
    domain/            # Capa interna: entidades y reglas puras
    │                    User, Work, Copy, Loan, Reservation,
    │                    errores de dominio (LoanLimitReached, ...)
    │                    sin FastAPI, sin SQLAlchemy, sin I/O
    │
    application/       # Casos de uso: orquestan reglas + transacciones
    │                    registrar_prestamo, devolver, renovar,
    │                    reservar, recoger_reserva, buscar_obras...
    │
    infrastructure/    # Detalles técnicos: repositorios SQLAlchemy,
    │                    hash de contraseñas, JWT, config, BD
    │
    interfaces/        # Adaptadores de entrada: routers FastAPI +
                         schemas Pydantic (HTTP -> casos de uso)

  Regla de dependencia:
  interfaces ──► application ──► domain ◄── infrastructure
```

- Los **routers son delgados**: validan el DTO y delegan en un caso de uso; no contienen reglas de negocio.
- Los **repositorios** se definen como puertos (interfaces) en `application/`/`domain/` y se implementan en `infrastructure/`, para que los casos de uso se prueben con repositorios en memoria.
- Las pruebas unitarias de casos de uso (límites, cola FIFO, vencimientos) corren sin levantar HTTP.
- **Alternativa considerada:** estructura plana `routers/models/services` — más rápida al inicio, pero mezcla reglas de negocio con HTTP y dificulta testear la circulación y reservas sin la app corriendo.

## Risks / Trade-offs

- **[Corrida de condiciones en préstamos simultáneos]** → Dos bibliotecarios prestando el mismo ejemplar a la vez: mitigado con bloqueo transaccional (SELECT ... FOR UPDATE / sesión SQL con aislamiento) en el caso de uso de circulación.
- **[Cola de reservas concurrente]** → Devolución y reserva simultáneas compitiendo por el mismo ejemplar: el apartado y la actualización de la reserva ocurren en la misma transacción, con el mismo bloqueo transaccional.
- **[Sin correo: el usuario no sabe que su libro está listo]** → Trade-off aceptado por el usuario: estado visible en el portal; la ventana de recogida acota el tiempo que un ejemplar queda apartado.
- **[JWT difícil de revocar antes de expirar]** → Duración de token corta (p. ej. horas) y desactivación de cuenta verificada también en endpoints protegidos (campo `active`).
- **[SQLite no soporta bloqueos finos a nivel de servidor]** → Aceptar el trade-off en desarrollo; al pasar a PostgreSQL el bloqueo transaccional ya está escrito en los casos de uso.
- **[Más estructura que un MVP plano (D7)]** → Capas delgadas y sin abstracciones prematuras: empezar con un vertical slice completo (p. ej. devolución) siguiendo el patrón de las cuatro capas y replicarlo en el resto.
- **[Alcance creciente]** → Multas y adquisiciones quedaron fuera explícitamente; si se piden, deben entrar como cambio nuevo, no ampliar este en curso.
- **[Datos de ejemplo (seed)]** → Se creará un script de seed con obras, usuarios, préstamos y reservas en varios estados de prueba; sin él, demostrar los reportes requeriría carga manual.

## Migration Plan

1. Fase 1: esqueleto del proyecto (api + web) con health check y pantalla vacía — verificación de que el stack corre.
2. Fase 2: capacidades en orden de dependencia: `user-management` → `catalog` → `circulation` → `reservations` → `opac` → `reports`.
3. Fase 3: seed de datos de demostración y pasada de pruebas contra los escenarios de las specs.
4. **Rollback:** al ser un sistema nuevo sin datos productivos, rollback = revertir commits; no hay migración de datos de terceros que deshacer.

## Open Questions

- **Entorno de despliegue final** (¿solo local, o servidor de la universidad?): no cambia specs ni diseño del MVP; se resuelve cuando exista un entorno objetivo.
- **¿Requiere la universidad formato MARC o solo metadatos simples?** El MVP usa metadatos simples (título/autor/editorial/ISBN/materias); adoptar MARC sería un cambio de alcance futuro.
