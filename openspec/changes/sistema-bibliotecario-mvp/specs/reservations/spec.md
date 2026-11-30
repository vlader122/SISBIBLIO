# Spec Delta

## Purpose

Permitir a los usuarios de la comunidad universitaria reservar en línea una obra cuando no hay copias disponibles, gestionar la cola de reservas y apartar el ejemplar devuelto hasta que el usuario lo recoja en ventanilla, momento en que la reserva queda completa.

## ADDED Requirements

### Requirement: Reservar una obra sin copias disponibles
El sistema SHALL permitir a un usuario autenticado reservar una obra solo cuando todos sus ejemplares están prestados o fuera de servicio. Cada usuario MAY tener una sola reserva activa por obra.

#### Scenario: Reservar obra sin copias disponibles
- **WHEN** un usuario autenticado reserva una obra cuyos ejemplares están todos prestados
- **THEN** el sistema registra la reserva en estado "pendiente" con su posición en la cola

#### Scenario: Reservar obra con copia disponible
- **WHEN** un usuario intenta reservar una obra que tiene al menos un ejemplar disponible
- **THEN** el sistema rechaza la reserva indicando que hay material disponible

#### Scenario: Reserva duplicada del mismo usuario
- **WHEN** un usuario que ya tiene una reserva pendiente para esa obra intenta reservarla de nuevo
- **THEN** el sistema rechaza la operación indicando que ya tiene una reserva para esa obra

#### Scenario: Reservar sin sesión iniciada
- **WHEN** un visitante sin sesión intenta reservar una obra
- **THEN** el sistema deniega la operación y solicita iniciar sesión

### Requirement: Cola FIFO de reservas
El sistema SHALL atender las reservas de una obra en orden de creación: la primera reserva pendiente recibe el primer ejemplar que se devuelva.

#### Scenario: Dos usuarios reservan la misma obra
- **WHEN** dos usuarios tienen reservas pendientes para la misma obra y se devuelve un ejemplar
- **THEN** el sistema aparta el ejemplar para la reserva más antigua

### Requirement: Apartado del ejemplar al devolverse
El sistema SHALL marcar como "apartado" el ejemplar devuelto que tenga reservas pendientes en lugar de devolverlo a disponible, y SHALL pasar esa reserva a "lista para recoger" con una fecha límite calculada según la ventana de recogida configurable.

#### Scenario: Devolución con reservas en cola
- **WHEN** se registra la devolución de un ejemplar de una obra con reservas pendientes
- **THEN** el ejemplar queda "apartado" y la reserva más antigua pasa a "lista para recoger" con fecha límite

#### Scenario: Devolución sin reservas
- **WHEN** se registra la devolución de un ejemplar sin reservas pendientes
- **THEN** el ejemplar vuelve a estar disponible como hasta ahora

### Requirement: Recoger la reserva la completa
El sistema SHALL permitir al bibliotecario registrar la recogida de un ejemplar apartado: la reserva pasa a "completada" y se crea un préstamo con las reglas normales (límite de préstamos, vencimiento según tipo de usuario). La recogida SHALL rechazarse si el usuario tiene préstamos vencidos o alcanzó su límite de préstamos.

#### Scenario: Recogida exitosa
- **WHEN** el bibliotecario registra la recogida del ejemplar apartado por un usuario sin bloqueos
- **THEN** la reserva queda "completada" y el préstamo se crea con vencimiento calculado

#### Scenario: Recogida con préstamo vencido
- **WHEN** el bibliotecario intenta registrar la recogida de un usuario con préstamos vencidos
- **THEN** el sistema rechaza la recogida indicando que hay material pendiente por devolver

#### Scenario: Recogida con límite de préstamos alcanzado
- **WHEN** el bibliotecario intenta registrar la recogida de un usuario que ya alcanzó su límite de préstamos
- **THEN** el sistema rechaza la recogida indicando que se alcanzó el límite

### Requirement: Ventana de recogida configurable y caducidad
El sistema SHALL caducar una reserva cuya fecha límite de recogida pasó sin que el usuario la recoja, liberando el ejemplar apartado como disponible. La duración de la ventana de recogida SHALL ser un valor configurable.

#### Scenario: Reserva no recogida a tiempo
- **WHEN** transcurre la fecha límite de recogida sin que el usuario recoja el ejemplar
- **THEN** la reserva pasa a "caducada" y el ejemplar vuelve a estar disponible

#### Scenario: El siguiente de la cola es notificado
- **WHEN** una reserva caduca y queda otra reserva pendiente para la misma obra
- **THEN** el sistema aparta el ejemplar para la siguiente reserva en la cola, que pasa a "lista para recoger"

### Requirement: Cancelación de reserva
El sistema SHALL permitir al usuario cancelar su propia reserva mientras esté "pendiente" o "lista para recoger". Si la reserva cancelada tenía un ejemplar apartado, el sistema SHALL liberarlo: si quedan otras reservas, el ejemplar pasa a la siguiente; si no, vuelve a disponible.

#### Scenario: Cancelar reserva pendiente
- **WHEN** un usuario cancela su reserva en estado "pendiente"
- **THEN** la reserva pasa a "cancelada" y desaparece de la cola

#### Scenario: Cancelar reserva con ejemplar apartado
- **WHEN** un usuario cancela su reserva en estado "lista para recoger"
- **THEN** el ejemplar apartado se asigna a la siguiente reserva en cola o vuelve a disponible si no hay más

### Requirement: Visibilidad de reservas en el portal del usuario
El sistema SHALL mostrar al usuario el estado de sus reservas (pendiente, lista para recoger con fecha límite, caducada, completada o cancelada) en su portal, sin envío de correos. La posición en la cola MAY mostrarse para reservas pendientes.

#### Scenario: Consultar mis reservas
- **WHEN** un usuario abre su portal de reservas
- **THEN** el sistema lista sus reservas con su estado actual y, si está lista para recoger, la fecha límite
