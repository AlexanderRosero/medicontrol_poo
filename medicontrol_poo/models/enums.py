from enum import Enum

class RolUsuario(Enum):
    ADMINISTRADOR = "Administrador"
    FARMACEUTICO = "Farmacéutico"
    AUXILIAR = "Auxiliar de farmacia"
    FACTURACION = "Facturación"

class TipoMovimiento(Enum):
    ENTRADA = "Entrada"
    SALIDA = "Salida"
    ANULACION = "Anulación"

class EstadoInventario(Enum):
    DISPONIBLE = "Disponible"
    PROXIMO_A_VENCER = "Vence en menos de 30 días"
    VENCIDO = "Vencido"

class EstadoTratamiento(Enum):
    AL_DIA = "Al día"
    ATRASADA = "Atrasada"
    ENTREGA_PARCIAL = "Entrega parcial"
    AUTORIZACION_VENCIDA = "Autorización vencida"
    COMPLETO = "Completo"
