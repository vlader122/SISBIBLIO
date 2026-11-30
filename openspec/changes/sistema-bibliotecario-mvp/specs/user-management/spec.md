# Spec Delta

## Purpose

Gestionar las cuentas de los usuarios de la comunidad universitaria (alumnos, docentes y staff de biblioteca), su autenticación y el rol que determina qué operaciones pueden realizar en el sistema.

## ADDED Requirements

### Requirement: Registrar un usuario
El sistema SHALL permitir al personal de la biblioteca registrar un usuario con nombre, correo institucional único, número de identificación y tipo de usuario (alumno, docente o staff). El tipo de usuario determina los límites de préstamo.

#### Scenario: Registrar un alumno
- **WHEN** el personal registra un usuario con tipo "alumno" y correo institucional válido
- **THEN** la cuenta queda creada y activa con los límites de préstamo propios de los alumnos

#### Scenario: Rechazar correo duplicado
- **WHEN** el personal registra un usuario con un correo ya existente
- **THEN** el sistema rechaza el registro y reporta que el correo ya está en uso

### Requirement: Iniciar sesión
El sistema SHALL permitir a un usuario autenticarse con su correo y contraseña, y SHALL denegar el acceso con credenciales inválidas sin revelar cuál de los dos datos es incorrecto.

#### Scenario: Autenticación exitosa
- **WHEN** un usuario envía correo y contraseña correctos
- **THEN** el sistema crea una sesión y permite acceder según su rol

#### Scenario: Credenciales inválidas
- **WHEN** un usuario envía una contraseña incorrecta
- **THEN** el sistema deniega el acceso con un mensaje genérico de credenciales inválidas

### Requirement: Roles y autorización
El sistema SHALL asignar roles: "bibliotecario" con acceso de gestión completo, "usuario" con acceso a la consulta y a sus propios préstamos, y "invitado" sin sesión para el catálogo público. Cada operación protegida SHALL verificar el rol antes de ejecutarse.

#### Scenario: Un alumno no puede registrar obras
- **WHEN** un usuario con rol "usuario" intenta registrar una obra
- **THEN** el sistema deniega la operación por falta de permisos

#### Scenario: Solo el bibliotecario gestiona usuarios
- **WHEN** un usuario con rol "bibliotecario" intenta crear una cuenta de usuario
- **THEN** el sistema permite la operación

### Requirement: Desactivar un usuario
El sistema SHALL permitir al bibliotecario desactivar una cuenta; un usuario desactivado no podrá iniciar sesión ni registrar préstamos, pero su historial se conserva.

#### Scenario: Usuario desactivado intenta iniciar sesión
- **WHEN** un usuario con cuenta desactivada envía credenciales correctas
- **THEN** el sistema deniega el acceso indicando que la cuenta está inactiva
