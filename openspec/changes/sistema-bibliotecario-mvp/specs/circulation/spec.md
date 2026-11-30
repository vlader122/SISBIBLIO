# Spec Delta

## Purpose

Controlar el movimiento de los ejemplares del acervo: préstamos, devoluciones y renovaciones, aplicando los límites y plazos que corresponden al tipo de usuario.

## ADDED Requirements

### Requirement: Registrar un préstamo
El sistema SHALL registrar un préstamo al bibliotecario indicando ejemplar y usuario, con fecha de préstamo y fecha de vencimiento calculada según el plazo del tipo de usuario. El ejemplar queda en estado "prestado".

#### Scenario: Préstamo exitoso
- **WHEN** el bibliotecario presta un ejemplar disponible a un usuario activo que no excede sus límites
- **THEN** el sistema crea el préstamo con vencimiento calculado y marca el ejemplar como prestado

#### Scenario: Préstamo de ejemplar ya prestado
- **WHEN** el bibliotecario intenta prestar un ejemplar cuyo estado es "prestado"
- **THEN** el sistema rechaza la operación indicando que el ejemplar no está disponible

### Requirement: Límite de préstamos por usuario
El sistema SHALL limitar la cantidad de préstamos activos según el tipo de usuario (alumno, docente, staff) y SHALL rechazar un nuevo préstamo cuando el usuario alcanzó su límite. Los límites son valores configurables.

#### Scenario: Alumno en su límite máximo
- **WHEN** un alumno con el máximo de préstamos activos intenta otro préstamo
- **THEN** el sistema rechaza el préstamo indicando que se alcanzó el límite

#### Scenario: Docente con límite superior al de alumno
- **WHEN** un docente que tiene menos préstamos activos que el límite de docente toma un ejemplar
- **THEN** el sistema registra el préstamo normalmente

### Requirement: Registrar una devolución
El sistema SHALL registrar la devolución de un ejemplar prestado, marcarlo como "disponible" y cerrar el préstamo con su fecha real de devolución.

#### Scenario: Devolución en fecha
- **WHEN** el bibliotecario registra la devolución de un ejemplar
- **THEN** el préstamo se cierra con la fecha actual y el ejemplar vuelve a estar disponible

### Requirement: Renovar un préstamo
El sistema SHALL permitir renovar un préstamo activo extendiendo su vencimiento, salvo que existan reservas pendientes para la obra o el usuario alcance el máximo de renovaciones. Cada préstamo tendrá un máximo de renovaciones configurable.

#### Scenario: Renovación dentro del plazo
- **WHEN** el usuario renueva un préstamo activo que no alcanzó el máximo de renovaciones
- **THEN** el sistema extiende el vencimiento y aumenta el contador de renovaciones

#### Scenario: Renovación tras el máximo alcanzado
- **WHEN** un préstamo ya alcanzó el máximo de renovaciones
- **THEN** el sistema rechaza la renovación indicando el motivo

#### Scenario: Renovación con reservas pendientes para la obra
- **WHEN** el usuario intenta renovar un préstamo de una obra que tiene reservas pendientes en cola
- **THEN** el sistema rechaza la renovación para no retrasar la reserva

### Requirement: Control de vencimientos
El sistema SHALL identificar los préstamos cuya fecha de vencimiento ya pasó como "vencidos", y SHALL impedir registrar un nuevo préstamo a un usuario que tiene al menos un préstamo vencido.

#### Scenario: Usuario con préstamo vencido
- **WHEN** el bibliotecario intenta prestar un ejemplar a un usuario con un préstamo vencido
- **THEN** el sistema rechaza el préstamo indicando que hay material pendiente por devolver
