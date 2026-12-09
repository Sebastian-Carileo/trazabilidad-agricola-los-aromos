
# Trazabilidad Agrícola Los Aromos

Proyecto Integrado - Ingeniería en Ciberseguridad - INACAP

Sistema web para la gestión y trazabilidad de la producción agrícola de Agrícola Los Aromos.

## Objetivo

Centralizar la información productiva de la agrícola mediante una plataforma web que permita administrar predios, sectores y lotes, registrar siembras y cosechas, controlar el acceso mediante roles y mantener trazabilidad sobre las operaciones realizadas por los usuarios.

## Funcionalidades MVP

* Gestión de predios.
* Gestión de sectores.
* Gestión de lotes.
* Registro de siembras.
* Registro de cosechas.
* Validación de unidades de medida compatibles por cultivo y etapa (siembra o cosecha).
* Historial de trazabilidad.
* Gestión de usuarios.
* Control de acceso basado en roles (RBAC).
* Auditoría de acciones.

## Tecnologías

### Backend

* Python 3.13
* Django 6.1.3

### Base de Datos

* MariaDB

### Seguridad

* Django Authentication
* Django Permissions
* RBAC
* django-axes
* HTTPS/TLS

Las contraseñas nuevas deben tener entre 8 y 128 caracteres, al menos una
mayúscula, un número y un símbolo. Se rechazan las secuencias ascendentes o
descendentes de tres números consecutivos y tres letras iguales seguidas.

### Infraestructura

* Docker
* Docker Compose
* NGINX
* Gunicorn
* Servidor del curso (INACAP) con dominio y certificado TLS provistos

## Roles del Sistema

* Administrador
* Supervisor
* Operario
* Encargado de Calidad (grupo `Calidad` en Django)

Los permisos de cada rol están en [docs/matriz-permisos-rbac.md](docs/matriz-permisos-rbac.md).

## Equipo

* Sebastián Carileo
* Gabriel Armijo
* Cristian Avendaño

## Estado Actual

Módulos implementados:

* `usuarios`: usuarios, roles exclusivos (RBAC), validadores de contraseña y RUT, login por usuario o correo.
* `predios`: predios, sectores y lotes.
* `produccion`: cultivos, unidades de medida permitidas, siembras, cosechas, historial productivo y exportación CSV.
* `auditoria`: registro inmutable de acciones, incluidos inicios de sesión exitosos y fallidos.
* Protección contra fuerza bruta con django-axes: 3 intentos fallidos bloquean usuario+IP por 15 minutos.

## Configuración

La configuración sensible se lee de variables de entorno (o de un archivo `.env` local, que no se versiona).
Copia `.env.example` a `.env` y completa los valores:

| Variable | Descripción |
| --- | --- |
| `DJANGO_SECRET_KEY` | Obligatoria con `DJANGO_DEBUG=False`. |
| `DJANGO_DEBUG` | `True` solo en desarrollo (por defecto `False`). |
| `DJANGO_ALLOWED_HOSTS` | Hosts separados por coma. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Orígenes HTTPS separados por coma. |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD` | Obligatorias. `DB_HOST` y `DB_PORT` por defecto `127.0.0.1:3306`. |

Genera una clave secreta con `python -c "import secrets; print(secrets.token_urlsafe(60))"`.

## Instalación

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

## Despliegue con Docker

El TLS lo termina el proxy frontal del servidor; NGINX recibe HTTP en el puerto 80 y reenvía a Gunicorn.

```bash
cp .env.example .env   # completar claves; DB_HOST se fija a "db" en docker-compose.yml
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
```

Al iniciar, el contenedor `web` ejecuta `migrate` y `collectstatic`. Respalda la base con `mariadb-dump`
y no uses `docker compose down -v`, porque elimina el volumen de la base de datos.

## Notas de desarrollo

* `produccion` tiene dos migraciones `0004_*` unidas por `0009_merge_*`; al mezclar ramas, revisa que no aparezcan nuevas ramas de migraciones (`makemigrations --check`).
* Los intentos de acceso con usuarios inexistentes no se guardan en la auditoría (requiere un usuario); quedan en los registros de axes.

## Licencia

Proyecto académico desarrollado para la asignatura Proyecto Integrado.
