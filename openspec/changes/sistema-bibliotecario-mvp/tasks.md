# Tasks

## 1. Setup del proyecto

- [x] 1.1 Crear la estructura `api/` con FastAPI, SQLAlchemy y Alembic ya organizada en capas (`domain/`, `application/`, `infrastructure/`, `interfaces/` — ver D7 del design), verificando que el árbol tiene las cuatro carpetas y el servidor responde en `/health`
- [x] 1.2 Crear el esqueleto `web/` con Vite + React + TypeScript, verificando que la app compila y muestra la pantalla raíz
- [x] 1.3 Configurar la cadena de conexión a SQLite con SQLAlchemy y Alembic, verificando con `alembic upgrade head` que la base se crea sin errores

## 2. user-management (backend)

- [x] 2.1 Implementar la entidad `User` en `domain/` (campos, tipos y roles) y su mapeo en `infrastructure/`, verificando con pytest que el registro guarda un usuario con tipo y rol correctos
- [x] 2.2 Implementar el caso de uso de registro de usuarios con validación de correo único, verificando con pytest que un correo duplicado se rechaza
- [x] 2.3 Implementar el caso de uso de login con hash de contraseña y emisión de JWT, verificando con pytest que credenciales válidas crean sesión e inválidas devuelven el mensaje genérico
- [x] 2.4 Implementar la verificación de rol por endpoint en `interfaces/` (bibliotecario vs usuario vs invitado), verificando con pytest que un rol insuficiente recibe 403
- [x] 2.5 Implementar la desactivación de cuentas verificando con pytest que un usuario desactivado no puede iniciar ni tomar préstamos
- [x] 2.6 Documentar los endpoints de usuarios en la guía `api/README.md` y verificar que cada endpoint documentado responde según lo descrito

## 3. catalog (backend)

- [x] 3.1 Implementar las entidades `Work` y `Copy` en `domain/` con estados de ejemplar y sus migraciones, verificando con pytest que una obra se guarda con sus campos
- [x] 3.2 Implementar el caso de uso de registro de obras con título y autor obligatorios, verificando con pytest que la falta de título se rechaza
- [x] 3.3 Implementar el caso de uso de registro de ejemplares con código de inventario único, verificando con pytest que un código duplicado se rechaza
- [x] 3.4 Implementar búsqueda y edición de obras por el bibliotecario, verificando con pytest que una edición se refleja en la consulta
- [x] 3.5 Implementar la transición de estado del ejemplar (disponible/prestado/apartado/fuera de servicio) verificando con pytest que un ejemplar prestado no puede prestarse de nuevo

## 4. circulation (backend)

- [x] 4.1 Implementar la tabla configurable `loan_limits` con valores por tipo de usuario, verificando con pytest que los límites se leen de la tabla
- [x] 4.2 Implementar el caso de uso de préstamo (fecha de vencimiento según tipo, bloqueo transaccional del ejemplar), verificando con pytest que un préstamo exitoso crea el registro y marca el ejemplar como prestado
- [x] 4.3 Implementar el rechazo de préstamos por ejemplar no disponible, límite de usuario y préstamos vencidos del usuario, verificando con pytest los tres casos
- [x] 4.4 Implementar el caso de uso de devolución (cierre del préstamo y ejemplar disponible), verificando con pytest que el ejemplar queda disponible tras devolver
- [x] 4.5 Implementar la renovación con máximo configurable y bloqueo por reservas pendientes de la obra, verificando con pytest que se extiende el vencimiento, que tras el máximo se rechaza y que con reservas en cola también se rechaza
- [x] 4.6 Documentar las reglas de circulación en `api/README.md` y verificar que la descripción coincide con los casos de prueba

## 5. reservations (backend + frontend)

- [x] 5.1 Implementar la entidad `Reservation` en `domain/` con estados (pendiente, lista para recoger, completada, caducada, cancelada) y la tabla `app_settings` con `pickup_days`, verificando con pytest que la entidad y los valores configurables se persisten
- [x] 5.2 Implementar el caso de uso de reserva con validaciones (solo sin copias disponibles, una por obra, requiere sesión), verificando con pytest los cuatro escenarios de rechazo/éxito de "Reservar una obra sin copias disponibles"
- [x] 5.3 Implementar el apartado FIFO al devolver (ejemplar pasa a "apartado" y la reserva más antigua a "lista para recoger" con fecha límite), verificando con pytest que dos reservas en cola se atienden en orden y que sin reservas el ejemplar vuelve a disponible
- [x] 5.4 Implementar el caso de uso de recogida en ventanilla (completa la reserva y crea el préstamo con reglas normales), verificando con pytest la recogida exitosa y los rechazos por préstamo vencido y límite alcanzado
- [x] 5.5 Implementar la caducidad por ventana de recogida y la reasignación al siguiente de la cola, verificando con pytest que la reserva caduca libera el ejemplar y lo asigna a la siguiente reserva
- [x] 5.6 Implementar cancelación de reserva propia con liberación/reasignación del ejemplar apartado, verificando con pytest los escenarios de cancelación pendiente y con ejemplar apartado
- [x] 5.7 Implementar en React el portal de reservas del usuario (crear reserva desde la obra, ver estado y fecha límite, cancelar), verificando con pruebas de componente que se muestran los estados y los mensajes de rechazo
- [x] 5.8 Documentar las reglas de reservas en `api/README.md` y verificar que la descripción coincide con los casos de prueba

## 6. opac (backend + frontend público)

- [x] 6.1 Implementar el endpoint público de búsqueda por título, autor, materia e ISBN sin exigir token, verificando con pytest que responde sin autenticación
- [x] 6.2 Implementar el detalle de obra con estado de cada ejemplar (incluido "apartado") y el mensaje de sin resultados, verificando con pytest ambos casos
- [x] 6.3 Implementar en React la página pública de búsqueda con lista de resultados y estado de disponibilidad, verificando con una prueba de componente que una búsqueda muestra las obras devueltas
- [x] 6.4 Implementar en React la vista de detalle de obra, verificando con una prueba de componente que muestra editorial, año, ISBN, materias y estados de ejemplares

## 7. reports (backend + acceso)

- [x] 7.1 Implementar el endpoint de préstamos activos con filtros por usuario y vencimiento, verificando con pytest que lista ejemplar, usuario y fecha
- [x] 7.2 Implementar el reporte de vencidos y próximas a vencir en un rango de fechas, verificando con pytest que separa ambas secciones
- [x] 7.3 Implementar el reporte de material más prestado por rango de fechas ordenado, verificando con pytest el orden y el conteo
- [x] 7.4 Implementar el reporte de usuarios con retrasos y la restricción de rol bibliotecario, verificando con pytest que un rol "usuario" recibe 403

## 8. Frontend de gestión (React)

- [x] 8.1 Implementar el shell de la app con login, guardado de sesión y navegación según rol, verificando con una prueba que un usuario sin sesión es redirigido al login
- [x] 8.2 Implementar las pantallas de catálogo (alta/edición de obras y ejemplares) verificando con pruebas que el formulario guarda y muestra errores de validación
- [x] 8.3 Implementar las pantallas de usuarios (alta, desactivación) verificando con pruebas que el bibliotecario puede crear y desactivar cuentas
- [x] 8.4 Implementar las pantallas de circulación (prestar, devolver, renovar) verificando con pruebas que se muestran los rechazos (límite, no disponible, vencido)
- [x] 8.5 Implementar la pantalla de reportes con sus filtros, verificando con pruebas que cada reporte se renderiza con los datos recibidos
- [x] 8.6 Conectar la reserva desde el OPAC: navegación al detalle de obra y botón "Reservar" cuando la obra no tiene copias disponibles, verificando con pruebas de componente
- [x] 8.7 Mejorar la interfaz de circulación seleccionando el ejemplar disponible y el usuario por nombre (en vez de IDs manuales), verificando con pruebas

## 9. Integración y datos de demostración

- [x] 9.1 Crear el script de seed con obras, ejemplares, usuarios de cada tipo, préstamos en varios estados y reservas en estados pendiente/lista/completada, verificando que se ejecuta limpio sobre una base nueva
- [x] 9.2 Ejecutar la suite completa de pytest y verificar que todos los escenarios de las seis specs pasan
- [x] 9.3 Realizar un recorrido manual de punta a punta (login → alta de obra → préstamo → devolución → reserva → recogida → reporte → búsqueda pública) siguiendo la guía en `README.md` y verificar que cada paso se comporta según su spec

## Workflow follow-up

- Archivar el cambio cuando la revisión del proyecto lo indique.
- Verificar el resultado archivado.
