# Spec Delta

## Purpose

Ofrecer al personal de la biblioteca reportes operativos sobre la circulación del acervo y el comportamiento de los usuarios, para apoyar la toma de decisiones diarias.

## ADDED Requirements

### Requirement: Préstamos activos
El sistema SHALL generar un reporte de los préstamos activos, filtrable por usuario y por fecha de vencimiento, con el detalle de ejemplar, usuario y vencimiento.

#### Scenario: Consultar préstamos activos
- **WHEN** el bibliotecario solicita el reporte de préstamos activos
- **THEN** el sistema lista cada préstamo activo con ejemplar, usuario y fecha de vencimiento

### Requirement: Devoluciones próximas y vencidas
El sistema SHALL generar un reporte que separe los préstamos que vencen en los próximos días de los ya vencidos.

#### Scenario: Préstamos vencidos
- **WHEN** el bibliotecario solicita el reporte de vencimientos
- **THEN** el sistema muestra una sección de vencidos y otra de los que vencen dentro del rango indicado

### Requirement: Material más prestado
El sistema SHALL generar un reporte con las obras más prestadas en un rango de fechas seleccionado, ordenadas de mayor a menor cantidad de préstamos.

#### Scenario: Ranking mensual
- **WHEN** el bibliotecario solicita el reporte de material más prestado de un mes
- **THEN** el sistema lista las obras ordenadas por cantidad de préstamos en ese período

### Requirement: Usuarios con retrasos
El sistema SHALL generar un reporte de los usuarios con préstamos vencidos, con la cantidad de préstamos atrasados de cada uno.

#### Scenario: Identificar usuarios con retrasos
- **WHEN** el bibliotecario solicita el reporte de usuarios con retrasos
- **THEN** el sistema lista cada usuario con préstamos vencidos y su cantidad

### Requirement: Acceso restringido a reportes
El sistema SHALL permitir generar reportes únicamente a los usuarios con rol "bibliotecario".

#### Scenario: Usuario sin rol de bibliotecario
- **WHEN** un usuario con rol "usuario" solicita un reporte
- **THEN** el sistema deniega la operación por falta de permisos
