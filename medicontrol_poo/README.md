# MediControl - Prototipo Orientado a Objetos (Python)

Sistema para el control de medicamentos pendientes de entrega a pacientes con tratamientos prolongados.

## Estructura del Proyecto
- `models/enums.py`: Enumeraciones de roles de usuario, tipos de movimiento y estados operativos.
- `models/entidades.py`: Clases de dominio (`Medicamento`, `Paciente`, `Tratamiento`, `Entrega`, `MovimientoInventario`).
- `services/medicontrol_service.py`: Lógica de negocio, validaciones clínicas/administrativas, control de acceso basado en roles (RBAC) y motor de alertas proyectadas.
- `main.py`: Interfaz de consola interactiva con datos precargados de demostración.

## Ejecución
Requiere Python 3.9 o superior (sin dependencias externas):
```bash
python main.py
```
