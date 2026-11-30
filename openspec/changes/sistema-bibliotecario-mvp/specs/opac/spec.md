# Spec Delta

## Purpose

Exponer el catálogo de la biblioteca como un servicio público de búsqueda, accesible desde cualquier navegador sin iniciar sesión, para que la comunidad universitaria descubra el material disponible.

## ADDED Requirements

### Requirement: Búsqueda pública sin autenticación
El sistema SHALL permitir consultar el catálogo sin iniciar sesión, buscando por título, autor, materia o ISBN.

#### Scenario: Búsqueda por autor
- **WHEN** un visitante busca el catálogo por el apellido de un autor
- **THEN** el sistema muestra las obras de ese autor con su disponibilidad

#### Scenario: Acceso al OPAC sin sesión
- **WHEN** un navegador abre la búsqueda del catálogo sin haber iniciado sesión
- **THEN** el sistema responde sin pedir credenciales

### Requirement: Resultados con disponibilidad
Cada resultado SHALL mostrar título, autor, materias y, por cada ejemplar, si está disponible o prestado, para que el visitante sepa si el material está en la biblioteca.

#### Scenario: Obra con ejemplar disponible
- **WHEN** una búsqueda devuelve una obra con al menos un ejemplar disponible
- **THEN** el resultado indica que existe material disponible

#### Scenario: Obra sin ejemplares disponibles
- **WHEN** todos los ejemplares de una obra encontrada están prestados
- **THEN** el resultado indica que no hay copias disponibles en este momento

### Requirement: Detalle de obra
El sistema SHALL mostrar una vista de detalle con los datos bibliográficos completos de la obra encontrada: editorial, año de edición, ISBN si existe, materias y estado de cada ejemplar.

#### Scenario: Consultar detalle de una obra
- **WHEN** el visitante selecciona un resultado de búsqueda
- **THEN** el sistema muestra la ficha completa de la obra y el estado de sus ejemplares

### Requirement: Sin resultados
Cuando la búsqueda no coincida con ninguna obra, el sistema SHALL informar que no se encontraron resultados e indicar el término buscado, sin mostrar datos internos del sistema.

#### Scenario: Búsqueda sin coincidencias
- **WHEN** el visitante busca un texto que no coincide con ninguna obra
- **THEN** el sistema muestra un mensaje de "sin resultados" con el término buscado
