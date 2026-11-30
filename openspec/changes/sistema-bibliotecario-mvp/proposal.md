# Proposal

## Why

Una universidad privada necesita gestionar su biblioteca —catálogo de obras, ejemplares, usuarios y préstamos— sin un sistema que hoy está ausente o es manual. Este cambio define el MVP funcional del Sistema Bibliotecario (SISBIBLIO): registrar y consultar el material bibliográfico, gestionar usuarios de la comunidad universitaria, prestar y devolver ejemplares con reglas por tipo de usuario, y exponer un catálogo público consultable.

## What Changes

- Nuevo sistema web (backend Python + frontend React), desarrollado desde cero: el repositorio no contiene código previo.
- Alta y gestión de **obras** (título, autor, ISBN, materias, editorial) y de sus **ejemplares** (estado físico, disponibilidad).
- Alta y gestión de **usuarios** de la universidad (alumno, docente, staff de biblioteca) con autenticación y roles.
- Módulo de **circulación**: préstamo, devolución y renovación de ejemplares, con límites y duración configurables por tipo de usuario.
- **Reservas en línea**: el usuario reserva una obra cuando no hay copias disponibles; al devolverse el material el ejemplar se aparta y la reserva se completa cuando el usuario lo recoge en ventanilla.
- **OPAC**: búsqueda pública del catálogo por título, autor, materia e ISBN, sin necesidad de iniciar sesión.
- **Reportes básicos**: préstamos activos, próximas devoluciones, ejemplares más prestados y usuarios con retrasos.

Fuera de alcance (se deja explícito): multas/cobros por retraso, adquisiciones y proveedores, integración con sistemas académicos existentes, migración de datos históricos, notificaciones por correo.

## Capabilities

### New Capabilities

- `catalog`: registro y consulta de obras y ejemplares, incluyendo su estado de disponibilidad.
- `user-management`: gestión de usuarios de la comunidad universitaria, autenticación, roles y tipos de usuario con reglas de préstamo.
- `circulation`: procesos de préstamo, devolución y renovación de ejemplares, con validación de límites y vencimientos.
- `reservations`: cola de reservas en línea de obras sin copias disponibles, apartado de ejemplares y recogida en ventanilla que completa la reserva.
- `opac`: búsqueda pública del catálogo sin autenticación.
- `reports`: reportes operativos básicos de circulación y usuarios.

### Modified Capabilities

(El proyecto no tiene capacidades existentes; es un sistema nuevo.)

## Impact

- **Código**: nuevo proyecto completo. Backend Python (API REST), frontend React, base de datos relacional.
- **APIs**: se define la primera capa pública de la aplicación (endpoints REST para catálogo, usuarios, circulación, reservas y búsqueda).
- **Dependencias**: ninguna existente se afecta; se establecen las iniciales del stack (framework web Python, ORM/ driver de BD, toolchain de React).
- **Sistemas externos**: sin integraciones en esta fase (decisión explícita de alcance MVP).
