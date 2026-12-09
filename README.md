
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
* Azure for Students
* DuckDNS

## Roles del Sistema

* Administrador
* Supervisor
* Operario
* Encargado de Calidad

## Equipo

* Sebastián Carileo
* Gabriel Armijo
* Cristian Avendaño

## Estado Actual

Fase 1 completada:

* Repositorio Git configurado.
* Entorno virtual configurado.
* Proyecto Django inicializado.
* Control de versiones operativo.

## Instalación

```bash
pip install -r requirements.txt
```

```bash
python manage.py runserver
```

## Licencia

Proyecto académico desarrollado para la asignatura Proyecto Integrado.
