from datetime import date, timedelta
from typing import Dict, List, Optional
from models.enums import RolUsuario, TipoMovimiento
from models.entidades import (
    Medicamento, Paciente, Tratamiento, Entrega, MovimientoInventario
)


class ControlAccesoService:
    """Gestiona la matriz de permisos basada en el perfil activo."""

    MATRIZ_PERMISOS: Dict[RolUsuario, Dict[str, bool]] = {
        RolUsuario.ADMINISTRADOR: {
            "consultar": True,
            "registrar_entrega": True,
            "anular_entrega": True,
            "ingresar_inventario": True,
            "registrar_tratamiento": True,
            "ver_accesos": True,
        },
        RolUsuario.FARMACEUTICO: {
            "consultar": True,
            "registrar_entrega": True,
            "anular_entrega": True,
            "ingresar_inventario": True,
            "registrar_tratamiento": True,
            "ver_accesos": False,
        },
        RolUsuario.AUXILIAR: {
            "consultar": True,
            "registrar_entrega": True,
            "anular_entrega": False,
            "ingresar_inventario": False,
            "registrar_tratamiento": False,
            "ver_accesos": False,
        },
        RolUsuario.FACTURACION: {
            "consultar": True,
            "registrar_entrega": False,
            "anular_entrega": False,
            "ingresar_inventario": False,
            "registrar_tratamiento": False,
            "ver_accesos": False,
        },
    }

    @classmethod
    def validar_permiso(cls, rol: RolUsuario, accion: str) -> None:
        if not cls.MATRIZ_PERMISOS.get(rol, {}).get(accion, False):
            raise PermissionError(
                f"El perfil '{rol.value}' no tiene permisos para ejecutar '{accion}'."
            )


class MediControlService:
    """Motor central de reglas de negocio, inventario, entregas y alertas."""

    def __init__(self):
        self.medicamentos: List[Medicamento] = []
        self.pacientes: Dict[str, Paciente] = {}
        self.tratamientos: List[Tratamiento] = []
        self.entregas: List[Entrega] = []
        self.movimientos: List[MovimientoInventario] = []
        self.rol_actual: RolUsuario = RolUsuario.ADMINISTRADOR
        self._cargar_datos_demostracion()

    def cambiar_rol(self, nuevo_rol: RolUsuario) -> None:
        self.rol_actual = nuevo_rol

    def _cargar_datos_demostracion(self) -> None:
        hoy = date.today()
        # 6 Medicamentos precargados
        m1 = Medicamento(1, "Metformina 850 mg", "Caja x 30", "tabletas", 45, hoy + timedelta(days=180))
        m2 = Medicamento(2, "Losartán 50 mg", "Caja x 30", "tabletas", 120, hoy + timedelta(days=240))
        m3 = Medicamento(3, "Levotiroxina 100 mcg", "Caja x 50", "tabletas", 90, hoy + timedelta(days=150))
        m4 = Medicamento(4, "Insulina glargina", "Caja x 5", "plumas", 6, hoy + timedelta(days=120))
        m5 = Medicamento(5, "Enalapril 20 mg", "Caja x 30", "tabletas", 60, hoy + timedelta(days=18))
        m6 = Medicamento(6, "Omeprazol 20 mg", "Caja x 30", "cápsulas", 40, hoy - timedelta(days=10))
        self.medicamentos.extend([m1, m2, m3, m4, m5, m6])

        # 4 Pacientes precargados
        p1 = Paciente("1085245901", "Carlos Alberto Gómez")
        p2 = Paciente("52418963", "María Fernanda Rodríguez")
        p3 = Paciente("1007452189", "Jorge Eliécer Martínez")
        p4 = Paciente("41789652", "Luz Marina Quintero")
        for p in (p1, p2, p3, p4):
            self.pacientes[p.documento] = p

        # 7 Tratamientos (incluye atrasados, próximos y faltante proyectado de Metformina)
        self.tratamientos.extend([
            Tratamiento(1, p1, m1, 180, 30, 30, hoy - timedelta(days=3), hoy + timedelta(days=120), 60, 0),
            Tratamiento(2, p2, m1, 180, 30, 30, hoy + timedelta(days=5), hoy + timedelta(days=150), 90, 0),
            Tratamiento(3, p1, m2, 180, 30, 30, hoy + timedelta(days=4), hoy + timedelta(days=120), 60, 0),
            Tratamiento(4, p2, m3, 150, 30, 30, hoy + timedelta(days=10), hoy + timedelta(days=90), 30, 15),
            Tratamiento(5, p3, m4, 20, 5, 30, hoy + timedelta(days=6), hoy + timedelta(days=100), 5, 0),
            Tratamiento(6, p4, m5, 90, 30, 30, hoy + timedelta(days=12), hoy - timedelta(days=2), 30, 0),
            Tratamiento(7, p3, m6, 90, 30, 30, hoy + timedelta(days=2), hoy + timedelta(days=60), 0, 0),
        ])

    def registrar_tratamiento(self, documento: str, nombre_paciente: str, id_med: int,
                              total_autorizado: int, unidades_por_entrega: int,
                              intervalo_dias: int, primera_entrega: date,
                              vigencia: date) -> Tratamiento:
        ControlAccesoService.validar_permiso(self.rol_actual, "registrar_tratamiento")
        hoy = date.today()

        if unidades_por_entrega <= 0 or total_autorizado <= 0:
            raise ValueError("Las cantidades autorizadas y por entrega deben ser mayores que cero.")
        if unidades_por_entrega > total_autorizado:
            raise ValueError("Las unidades por entrega no pueden superar el total autorizado.")
        if not (1 <= intervalo_dias <= 90):
            raise ValueError("El intervalo de entrega debe estar entre 1 y 90 días.")
        if vigencia <= hoy:
            raise ValueError("La vigencia de la autorización debe ser una fecha futura.")

        medicamento = next((m for m in self.medicamentos if m.id_med == id_med), None)
        if not medicamento:
            raise ValueError("El medicamento seleccionado no existe.")

        # Reutilizar paciente si el documento ya existe
        paciente = self.pacientes.get(documento)
        if not paciente:
            paciente = Paciente(documento, nombre_paciente)
            self.pacientes[documento] = paciente

        # Evitar duplicidad de medicamento aún pendiente para el mismo paciente
        duplicado = any(
            t.paciente.documento == documento and t.medicamento.id_med == id_med and t.pendiente_total > 0
            for t in self.tratamientos
        )
        if duplicado:
            raise ValueError("El paciente ya tiene un tratamiento activo y pendiente para este medicamento.")

        nuevo_id = len(self.tratamientos) + 1
        tratamiento = Tratamiento(
            nuevo_id, paciente, medicamento, total_autorizado,
            unidades_por_entrega, intervalo_dias, primera_entrega, vigencia
        )
        self.tratamientos.append(tratamiento)
        return tratamiento

    def registrar_entrega(self, id_tratamiento: int, cantidad: int) -> Entrega:
        ControlAccesoService.validar_permiso(self.rol_actual, "registrar_entrega")
        hoy = date.today()

        if not isinstance(cantidad, int) or cantidad <= 0:
            raise ValueError("La cantidad a entregar debe ser un número entero mayor que cero.")

        tratamiento = next((t for t in self.tratamientos if t.id_tratamiento == id_tratamiento), None)
        if not tratamiento:
            raise ValueError("Tratamiento no encontrado.")

        if tratamiento.medicamento.esta_vencido(hoy):
            raise ValueError(f"Bloqueado: El medicamento {tratamiento.medicamento.nombre} está vencido.")
        if tratamiento.autorizacion_vencida(hoy):
            raise ValueError("Bloqueado: La autorización del tratamiento se encuentra vencida.")
        if cantidad > tratamiento.pendiente_total:
            raise ValueError(f"La cantidad ({cantidad}) supera el pendiente total ({tratamiento.pendiente_total}).")
        if cantidad > tratamiento.pendiente_ciclo:
            raise ValueError(f"La cantidad ({cantidad}) supera el pendiente del ciclo ({tratamiento.pendiente_ciclo}).")
        if cantidad > tratamiento.medicamento.existencia:
            raise ValueError(f"Stock insuficiente ({tratamiento.medicamento.existencia} disponibles).")

        # Validar doble registro idéntico en el mismo día
        doble_registro = any(
            not e.anulada and e.tratamiento.id_tratamiento == id_tratamiento
            and e.fecha == hoy and e.cantidad == cantidad
            for e in self.entregas
        )
        if doble_registro:
            raise ValueError("Ya existe una entrega idéntica registrada el día de hoy para este tratamiento.")

        # Guardar estado previo para posible anulación
        fecha_previa = tratamiento.proxima_fecha_entrega
        ciclo_previo = tratamiento.entregado_ciclo_actual

        # Actualizar balances y descuento de inventario
        tratamiento.medicamento.descontar_stock(cantidad)
        tratamiento.cantidad_entregada += cantidad
        tratamiento.entregado_ciclo_actual += cantidad

        # Avanzar fecha únicamente si se completa el ciclo o se agota el pendiente total
        if tratamiento.entregado_ciclo_actual >= tratamiento.unidades_por_entrega or tratamiento.pendiente_total == 0:
            tratamiento.entregado_ciclo_actual = 0
            if tratamiento.pendiente_total > 0:
                tratamiento.proxima_fecha_entrega = tratamiento.proxima_fecha_entrega + timedelta(days=tratamiento.intervalo_dias)

        entrega = Entrega(
            id_entrega=len(self.entregas) + 1,
            tratamiento=tratamiento,
            cantidad=cantidad,
            fecha=hoy,
            registrado_por=self.rol_actual.value,
            fecha_programada_previa=fecha_previa,
            ciclo_previo=ciclo_previo,
        )
        self.entregas.append(entrega)

        self.movimientos.append(MovimientoInventario(
            id_movimiento=len(self.movimientos) + 1,
            medicamento=tratamiento.medicamento,
            tipo=TipoMovimiento.SALIDA,
            cantidad=cantidad,
            fecha=hoy,
            usuario=self.rol_actual.value,
            observacion=f"Entrega #{entrega.id_entrega} - Paciente {tratamiento.paciente.documento}"
        ))
        return entrega

    def anular_entrega(self, id_entrega: int) -> None:
        ControlAccesoService.validar_permiso(self.rol_actual, "anular_entrega")
        hoy = date.today()

        entrega = next((e for e in self.entregas if e.id_entrega == id_entrega), None)
        if not entrega or entrega.anulada:
            raise ValueError("La entrega no existe o ya fue anulada previamente.")

        tratamiento = entrega.tratamiento
        entrega.anulada = True
        tratamiento.medicamento.incrementar_stock(entrega.cantidad)
        tratamiento.cantidad_entregada -= entrega.cantidad
        tratamiento.entregado_ciclo_actual = entrega.ciclo_previo
        tratamiento.proxima_fecha_entrega = entrega.fecha_programada_previa

        self.movimientos.append(MovimientoInventario(
            id_movimiento=len(self.movimientos) + 1,
            medicamento=tratamiento.medicamento,
            tipo=TipoMovimiento.ANULACION,
            cantidad=entrega.cantidad,
            fecha=hoy,
            usuario=self.rol_actual.value,
            observacion=f"Reversión de entrega #{entrega.id_entrega}"
        ))

    def ingresar_inventario(self, id_med: int, cantidad: int, nueva_fecha_vencimiento: date) -> None:
        ControlAccesoService.validar_permiso(self.rol_actual, "ingresar_inventario")
        hoy = date.today()
        if nueva_fecha_vencimiento <= hoy:
            raise ValueError("La nueva fecha de vencimiento debe ser futura.")

        medicamento = next((m for m in self.medicamentos if m.id_med == id_med), None)
        if not medicamento:
            raise ValueError("Medicamento no encontrado.")

        medicamento.incrementar_stock(cantidad, nueva_fecha_vencimiento)
        self.movimientos.append(MovimientoInventario(
            id_movimiento=len(self.movimientos) + 1,
            medicamento=medicamento,
            tipo=TipoMovimiento.ENTRADA,
            cantidad=cantidad,
            fecha=hoy,
            usuario=self.rol_actual.value,
            observacion=f"Ingreso de lote (Vence: {nueva_fecha_vencimiento})"
        ))

    def generar_alertas(self, dias_anticipacion: int = 15) -> dict:
        if dias_anticipacion not in (7, 15, 30):
            raise ValueError("La ventana de anticipación debe ser 7, 15 o 30 días.")
        hoy = date.today()
        limite = hoy + timedelta(days=dias_anticipacion)

        entregas_proximas = sorted(
            [t for t in self.tratamientos if t.pendiente_total > 0 and t.proxima_fecha_entrega <= limite],
            key=lambda x: x.proxima_fecha_entrega
        )

        # Cálculo de demanda proyectada por medicamento vs existencia actual
        demanda_por_med: Dict[int, int] = {}
        for t in entregas_proximas:
            demanda_por_med[t.medicamento.id_med] = (
                demanda_por_med.get(t.medicamento.id_med, 0) + t.pendiente_ciclo
            )

        faltantes_proyectados = []
        for med in self.medicamentos:
            demanda = demanda_por_med.get(med.id_med, 0)
            if demanda > med.existencia:
                faltantes_proyectados.append({
                    "medicamento": med.nombre,
                    "existencia_actual": med.existencia,
                    "demanda_proyectada": demanda,
                    "unidades_faltantes": demanda - med.existencia
                })

        autorizaciones_alerta = [
            t for t in self.tratamientos
            if t.pendiente_total > 0 and t.vigencia_autorizacion <= limite
        ]

        return {
            "faltantes_proyectados": faltantes_proyectados,
            "autorizaciones_alerta": autorizaciones_alerta,
            "entregas_proximas": entregas_proximas
        }
