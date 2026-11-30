# Spec Delta

## Purpose

Registrar y consultar las obras que conforman el acervo de la biblioteca y sus ejemplares físicos, manteniendo la disponibilidad de cada ejemplar siempre visible para el personal y los usuarios.

## ADDED Requirements

### Requirement: Registrar una obra
El sistema SHALL permitir al personal de la biblioteca registrar una obra con título, autor, editorial, año de edición, ISBN (opcional) y materias. El título y el autor son obligatorios.

#### Scenario: Registrar obra con datos válidos
- **WHEN** el personal envía una obra con título y autor, sin ISBN
- **THEN** la obra queda guardada y es consultable en el catálogo

#### Scenario: Rechazar obra sin título
- **WHEN** el personal envía una obra sin título
- **THEN** el sistema rechaza el registro y reporta que el título es obligatorio

### Requirement: Registrar ejemplares de una obra
El sistema SHALL permitir registrar uno o más ejemplares (copias físicas) de una obra existente, cada uno con código de inventario único y estado inicial "disponible".

#### Scenario: Registrar dos ejemplares de la misma obra
- **WHEN** el personal registra dos ejemplares para una obra con códigos de inventario únicos
- **THEN** la obra muestra dos ejemplares, ambos disponibles

#### Scenario: Rechazar código de inventario duplicado
- **WHEN** el personal registra un ejemplar con un código de inventario ya existente
- **THEN** el sistema rechaza el registro y reporta que el código ya está en uso

### Requirement: Consultar y editar obras
El sistema SHALL permitir al personal buscar obras por título, autor o materia, y editar sus datos bibliográficos. Los cambios se reflejan de inmediato en el catálogo.

#### Scenario: Editar el editorial de una obra
- **WHEN** el personal cambia la editorial de una obra
- **THEN** la consulta de esa obra muestra la nueva editorial

### Requirement: Estado del ejemplar
El sistema SHALL mantener para cada ejemplar un estado que refleje si está disponible, prestado, apartado (reservado para recogida) o fuera de servicio, y SHALL actualizarlo automáticamente al prestar, devolver o apartar.

#### Scenario: Ejemplar prestado no aparece como disponible
- **WHEN** un ejemplar está prestado
- **THEN** su estado es "prestado" y no puede prestarse de nuevo

#### Scenario: Ejemplar fuera de servicio no se puede prestar
- **WHEN** el personal marca un ejemplar como "fuera de servicio"
- **THEN** el sistema impide registrarlo en un préstamo

#### Scenario: Ejemplar apartado no está disponible
- **WHEN** un ejemplar está apartado para una reserva pendiente de recogida
- **THEN** su estado es "apartado" y no puede prestarse a otros usuarios hasta su recogida o caducidad
