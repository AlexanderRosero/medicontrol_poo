from datetime import date, timedelta
from typing import Optional
from .enums import TipoMovimiento, EstadoInventario, EstadoTratamiento


class Medicamento:
    """Representa un fármaco registrado en el inventario de la farmacia."""

    def __init__(self, id_med: int, nombre: str, presentacion: str, unidad: str,
                 existencia: int, fecha_vencimiento: date):
        self.id_med = id_med
        self.nombre = nombre
        self.presentacion = presentacion
        self.unidad = unidad
        self.existencia = existencia
        self.fecha_vencimiento = fecha_vencimiento

    def esta_vencido(self, fecha_referencia: Optional[date] = None) -> bool:
        hoy = fecha_referencia or date.today()
        return self.fecha_vencimiento <= hoy

    def obtener_estado(self, fecha_referencia: Optional[date] = None) -> EstadoInventario:
        hoy = fecha_referencia or date.today()
        dias_restantes = (self.fecha_vencimiento - hoy).days
        if dias_restantes <= 0:
            return EstadoInventario.VENCIDO
        elif dias_restantes <= 30:
            return EstadoInventario.PROXIMO_A_VENCER
        return EstadoInventario.DISPONIBLE

    def descontar_stock(self, cantidad: int) -> None:
        if cantidad <= 0:
            raise ValueError("La cantidad a descontar debe ser mayor a cero.")
        if cantidad > self.existencia:
            raise ValueError(f"Stock insuficiente para {self.nombre}. Disponible: {self.existencia}.")
        self.existencia -= cantidad

    def incrementar_stock(self, cantidad: int, nueva_fecha_vencimiento: Optional[date] = None) -> None:
        if cantidad <= 0:
            raise ValueError("La cantidad a ingresar debe ser mayor a cero.")
        self.existencia += cantidad
        if nueva_fecha_vencimiento:
            self.fecha_vencimiento = nueva_fecha_vencimiento


class Paciente:
    """Representa un paciente con tratamiento farmacológico prolongado."""

    def __init__(self, documento: str, nombre: str):
        if not documento.isdigit() or not (5 <= len(documento) <= 12):
            raise ValueError("El documento debe contener entre 5 y 12 dígitos numéricos.")
        if not nombre.strip():
            raise ValueError("El nombre del paciente es obligatorio.")
        self.documento = documento.strip()
        self.nombre = nombre.strip()


class Tratamiento:
    """Asocia un paciente con un medicamento autorizado y sus reglas de ciclo."""

    def __init__(self, id_tratamiento: int, paciente: Paciente, medicamento: Medicamento,
                 total_autorizado: int, unidades_por_entrega: int, intervalo_dias: int,
                 proxima_fecha_entrega: date, vigencia_autorizacion: date,
                 cantidad_entregada: int = 0, entregado_ciclo_actual: int = 0):
        self.id_tratamiento = id_tratamiento
        self.paciente = paciente
        self.medicamento = medicamento
        self.total_autorizado = total_autorizado
        self.cantidad_entregada = cantidad_entregada
        self.unidades_por_entrega = unidades_por_entrega
        self.intervalo_dias = intervalo_dias
        self.proxima_fecha_entrega = proxima_fecha_entrega
        self.vigencia_autorizacion = vigencia_autorizacion
        self.entregado_ciclo_actual = entregado_ciclo_actual

    @property
    def pendiente_total(self) -> int:
        return max(0, self.total_autorizado - self.cantidad_entregada)

    @property
    def pendiente_ciclo(self) -> int:
        restante_ciclo = max(0, self.unidades_por_entrega - self.entregado_ciclo_actual)
        return min(self.pendiente_total, restante_ciclo)

    def autorizacion_vencida(self, fecha_referencia: Optional[date] = None) -> bool:
        hoy = fecha_referencia or date.today()
        return self.vigencia_autorizacion < hoy

    def obtener_estado(self, fecha_referencia: Optional[date] = None) -> EstadoTratamiento:
        hoy = fecha_referencia or date.today()
        if self.pendiente_total == 0:
            return EstadoTratamiento.COMPLETO
        if self.autorizacion_vencida(hoy):
            return EstadoTratamiento.AUTORIZACION_VENCIDA
        if self.entregado_ciclo_actual > 0:
            return EstadoTratamiento.ENTREGA_PARCIAL
        if self.proxima_fecha_entrega < hoy:
            return EstadoTratamiento.ATRASADA
        return EstadoTratamiento.AL_DIA


class Entrega:
    """Registro transaccional de dispensación de medicamentos a un paciente."""

    def __init__(self, id_entrega: int, tratamiento: Tratamiento, cantidad: int,
                 fecha: date, registrado_por: str, fecha_programada_previa: date,
                 ciclo_previo: int, anulada: bool = False):
        self.id_entrega = id_entrega
        self.tratamiento = tratamiento
        self.cantidad = cantidad
        self.fecha = fecha
        self.registrado_por = registrado_por
        self.fecha_programada_previa = fecha_programada_previa
        self.ciclo_previo = ciclo_previo
        self.anulada = anulada


class MovimientoInventario:
    """Auditoría de trazabilidad de entradas, salidas y anulaciones de stock."""

    def __init__(self, id_movimiento: int, medicamento: Medicamento, tipo: TipoMovimiento,
                 cantidad: int, fecha: date, usuario: str, observacion: str = ""):
        self.id_movimiento = id_movimiento
        self.medicamento = medicamento
        self.tipo = tipo
        self.cantidad = cantidad
        self.fecha = fecha
        self.usuario = usuario
        self.observacion = observacion
