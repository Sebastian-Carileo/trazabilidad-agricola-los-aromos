# Matriz acordada de permisos RBAC

## Alcance y estado

Esta matriz define los permisos del MVP para los roles Administrador, Supervisor, Operario y Encargado de Calidad. Separa el historial productivo de la auditoría técnica y distingue la desactivación de la eliminación física.

Los controles de los servicios Django y la asignación de permisos a grupos se implementan a partir de esta matriz. Los reportes PDF quedan fuera del MVP según RN-13.

## Convenciones

- **C**: crear.
- **V**: consultar.
- **E**: editar.
- **Desactivar**: impedir nuevos usos o el acceso, conservando el registro y sus referencias históricas.
- **Eliminar**: borrar físicamente. No equivale a desactivar.
- **—**: sin permiso.
- Cada usuario puede tener **como máximo un rol de negocio**; puede permanecer sin rol mientras se completa su asignación.
- El alcance acordado es la información de **toda la agrícola**; no se filtra por predio asignado.

## Matriz de permisos propuesta

| Recurso / operación | Administrador | Supervisor | Operario | Encargado de Calidad |
|---|---|---|---|---|
| Usuarios: crear, consultar y editar | C, V, E | V | — | — |
| Usuarios: desactivar / reactivar | Sí | — | — | — |
| Roles: asignar / quitar | Sí | — | — | — |
| Predios, sectores y lotes: crear, consultar y editar | C, V, E | C, V, E | V | V |
| Predios, sectores y lotes: desactivar / reactivar | Sí | Sí | — | — |
| Sector o lote: eliminar físicamente sin historial productivo | Sí* | — | — | — |
| Siembras y cosechas: crear y consultar | C, V | C, V | C, V | V |
| Siembras y cosechas: editar | Sí | Sí | — | — |
| Siembras y cosechas: desactivar o eliminar | — | — | — | — |
| Cultivos y unidades de medida: crear, consultar y editar | C, V, E | V | V | V |
| Cultivos y unidades de medida: eliminar | — | — | — | — |
| Historial productivo: consultar | V | V | V | V |
| Auditoría completa: consultar | V | V | — | V |
| Auditoría: crear, editar o eliminar manualmente | —** | —** | —** | —** |
| Reportes PDF (fuera del MVP) | V*** | V*** | V*** | V y exportar*** |

\* RN-26 permite eliminar físicamente sectores y lotes solo si no tienen historial productivo. Se acuerda reservarlo al Administrador. Si existe historial, corresponde desactivar y conservar el registro. No se eliminarán físicamente predios desde la aplicación.

\** Las entradas de auditoría se generan automáticamente al ejecutar acciones auditables. Ningún usuario puede modificarlas ni eliminarlas (RN-27). La creación técnica de una entrada no debe exponerse como permiso manual del usuario.

\*** Reportes PDF no forman parte del MVP (RN-13). Para una etapa futura, todos podrán consultar el reporte y solo Calidad tendrá exportación PDF. El reporte es de solo lectura; no tiene CRUD.

## Reglas de interpretación

1. **Desactivar no es una operación universal.** Tiene sentido para usuarios (bloquea el acceso) y para predios, sectores o lotes que dejan de operar, pero deben seguir apareciendo en la trazabilidad. No se desactivan siembras ni cosechas: son hechos productivos. Una corrección se realiza mediante edición auditada; una anulación requeriría una regla de negocio explícita.
2. **Catálogos.** Solo el Administrador los mantiene; los demás roles los consultan para operar. No se otorga eliminación. RN-24 exige conservar cultivos y unidades usados por registros históricos (`PROTECT`).
3. **Historial productivo y auditoría son consultas distintas.** El historial muestra siembras y cosechas por lote, sector o predio; no concede acceso a eventos de usuarios, roles o autenticación. La auditoría completa es inmutable y se limita a Administrador, Supervisor y Calidad.
4. **Fuente de datos para cantidades.** Los totales de productividad deben obtenerse de los registros vigentes de Siembra y Cosecha. La auditoría sirve para reconstruir cambios y cronología; contar cada evento de auditoría como una cosecha duplicaría registros editados.
5. **Alcance de lectura.** Se acordó que los permisos operan sobre los datos de toda la agrícola; el modelo no necesita asignaciones de usuarios a predios, sectores o lotes para esta versión.

## Correspondencia inicial con permisos de Django

Django crea permisos estándar `add`, `view`, `change` y `delete` por modelo. La asignación recomendada es:

| Modelo | `add` | `view` | `change` | `delete` |
|---|---|---|---|---|
| `usuarios.Usuario` | Administrador | Administrador, Supervisor | Administrador | Ningún rol |
| `predios.Predio` | Administrador, Supervisor | Todos | Administrador, Supervisor | Ningún rol |
| `predios.Sector` | Administrador, Supervisor | Todos | Administrador, Supervisor | Administrador, condicionado a RN-26 |
| `predios.Lote` | Administrador, Supervisor | Todos | Administrador, Supervisor | Administrador, condicionado a RN-26 |
| `produccion.Siembra` | Administrador, Supervisor, Operario | Todos | Administrador, Supervisor | Ningún rol |
| `produccion.Cosecha` | Administrador, Supervisor, Operario | Todos | Administrador, Supervisor | Ningún rol |
| `produccion.Cultivo` | Administrador | Todos | Administrador | Ningún rol |
| `produccion.UnidadMedida` | Administrador | Todos | Administrador | Ningún rol |
| `auditoria.Auditoria` | Ningún rol directamente | Administrador, Supervisor, Calidad | Ningún rol | Ningún rol |

El permiso estándar `delete` representa eliminación física: no debe reutilizarse para desactivar. La desactivación, asignación de roles, consulta del historial productivo y exportación PDF usan permisos personalizados. Los servicios backend deben comprobar permisos; no basta con ocultar acciones en la interfaz. El permiso de exportación queda preparado para la etapa posterior al MVP.

## Puntos por cerrar antes de implementar

- **RN-14:** actualizar el archivo de reglas para que el historial productivo contenga siembras y cosechas, y la auditoría completa permanezca como consulta separada.
- **RN-17:** actualizar el archivo de reglas para incluir `ACTIVAR` y `QUITAR_ROL`, que ya están contempladas por el modelo y los servicios.
- **Desactivación territorial:** los permisos están definidos, pero los modelos de Predio, Sector y Lote aún no tienen estado activo/inactivo ni servicios de desactivación/reactivación. Esa funcionalidad debe completarse antes de ofrecer esas acciones al front.
- **Reportes:** la exportación PDF tiene permiso definido, pero el reporte continúa fuera del MVP.
- **Lecturas HTTP:** todavía no hay vistas de negocio que expongan el historial o la auditoría; al crearlas deben comprobar los permisos de esta matriz.
- **Nombre de grupo:** se conserva `Calidad` como identificador Django y “Encargado de Calidad” como nombre funcional.

## Base utilizada

- `REGLAS DE NEGOCIO.txt`: RN-05, RN-06, RN-13 a RN-20, RN-23 a RN-27.
- `EVA2 PI.pdf`: roles y matriz de permisos (pp. 33–34), alcance MVP y trazabilidad (pp. 46–47).
- Definición conversada: historial como acciones productivas por lote/sector/predio; reporte como impresión/exportación de ese historial.
