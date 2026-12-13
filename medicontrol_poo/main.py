from datetime import date, timedelta
from models.enums import RolUsuario
from services.medicontrol_service import MediControlService


def mostrar_menu():
    print("\n" + "=" * 62)
    print("   MEDICONTROL - GESTIÓN DE MEDICAMENTOS PENDIENTES (POO)")
    print("=" * 62)
    print("1. Consultar tratamientos pendientes")
    print("2. Registrar entrega de medicamento")
    print("3. Anular entrega registrada")
    print("4. Consultar inventario e ingresar lote")
    print("5. Panel de alertas (7 / 15 / 30 días)")
    print("6. Registrar nuevo tratamiento")
    print("7. Cambiar perfil activo (RBAC)")
    print("8. Ver matriz de accesos por perfil")
    print("0. Salir")


def ejecutar():
    sistema = MediControlService()

    while True:
        print(f"\n[Perfil activo: {sistema.rol_actual.value}]")
        mostrar_menu()
        opcion = input("Seleccione una opción: ").strip()

        try:
            if opcion == "1":
                filtro = input("Buscar (nombre, documento o medicamento, Enter para todos): ").lower().strip()
                print(f"\n{'ID':<4} {'Paciente':<24} {'Medicamento':<20} {'Pend.':<6} {'Ciclo':<6} {'Próx. Entrega':<14} {'Estado'}")
                print("-" * 98)
                for t in sistema.tratamientos:
                    texto = f"{t.paciente.nombre} {t.paciente.documento} {t.medicamento.nombre}".lower()
                    if filtro in texto:
                        print(f"{t.id_tratamiento:<4} {t.paciente.nombre:<24} {t.medicamento.nombre:<20} "
                              f"{t.pendiente_total:<6} {t.pendiente_ciclo:<6} {str(t.proxima_fecha_entrega):<14} "
                              f"{t.obtener_estado().value}")

            elif opcion == "2":
                id_t = int(input("ID del tratamiento a dispensar: "))
                cant = int(input("Cantidad a entregar: "))
                entrega = sistema.registrar_entrega(id_t, cant)
                print(f"Entrega #{entrega.id_entrega} registrada con éxito. Nueva existencia: {entrega.tratamiento.medicamento.existencia}.")

            elif opcion == "3":
                if not sistema.entregas:
                    print("No existen entregas registradas en la sesión.")
                    continue
                for e in sistema.entregas:
                    estado = "ANULADA" if e.anulada else "ACTIVA"
                    print(f"ID #{e.id_entrega} | Trat. #{e.tratamiento.id_tratamiento} | Cant: {e.cantidad} | {estado}")
                id_e = int(input("ID de la entrega a anular: "))
                sistema.anular_entrega(id_e)
                print("Entrega anulada y stock restaurado correctamente.")

            elif opcion == "4":
                print(f"\n{'ID':<4} {'Medicamento':<22} {'Presentación':<12} {'Stock':<7} {'Vencimiento':<13} {'Estado'}")
                print("-" * 85)
                for m in sistema.medicamentos:
                    print(f"{m.id_med:<4} {m.nombre:<22} {m.presentacion:<12} {m.existencia:<7} "
                          f"{str(m.fecha_vencimiento):<13} {m.obtener_estado().value}")
                ingresar = input("\n¿Desea registrar un ingreso de inventario? (s/n): ").lower().strip()
                if ingresar == "s":
                    id_m = int(input("ID del medicamento: "))
                    cant = int(input("Unidades a ingresar: "))
                    dias_v = int(input("Días hasta el vencimiento del nuevo lote: "))
                    sistema.ingresar_inventario(id_m, cant, date.today() + timedelta(days=dias_v))
                    print("Ingreso registrado exitosamente.")

            elif opcion == "5":
                dias = int(input("Seleccione ventana de anticipación (7, 15 o 30): "))
                alertas = sistema.generar_alertas(dias)
                print("\n--- FALTANTES PROYECTADOS ---")
                if not alertas["faltantes_proyectados"]:
                    print("Sin faltantes proyectados.")
                for f in alertas["faltantes_proyectados"]:
                    print(f"- {f['medicamento']}: Stock={f['existencia_actual']}, Demanda={f['demanda_proyectada']}, Faltan={f['unidades_faltantes']}")
                print("\n--- ENTREGAS PRÓXIMAS ---")
                for t in alertas["entregas_proximas"]:
                    print(f"- {t.proxima_fecha_entrega} | {t.paciente.nombre} | {t.medicamento.nombre} ({t.pendiente_ciclo} unds)")

            elif opcion == "6":
                doc = input("Documento del paciente (5-12 dígitos): ").strip()
                nom = input("Nombre completo del paciente: ").strip()
                id_m = int(input("ID del medicamento (1-6): "))
                tot = int(input("Total autorizado: "))
                ciclo = int(input("Unidades por entrega: "))
                interv = int(input("Intervalo en días (1-90): "))
                dias_v = int(input("Días de vigencia de la autorización: "))
                nuevo = sistema.registrar_tratamiento(
                    doc, nom, id_m, tot, ciclo, interv, date.today(), date.today() + timedelta(days=dias_v)
                )
                print(f"Tratamiento #{nuevo.id_tratamiento} creado para {nuevo.paciente.nombre}.")

            elif opcion == "7":
                roles = list(RolUsuario)
                for idx, r in enumerate(roles, 1):
                    print(f"{idx}. {r.value}")
                sel = int(input("Seleccione el número de perfil: "))
                sistema.cambiar_rol(roles[sel - 1])

            elif opcion == "8":
                from services.medicontrol_service import ControlAccesoService
                ControlAccesoService.validar_permiso(sistema.rol_actual, "ver_accesos")
                for rol, perms in ControlAccesoService.MATRIZ_PERMISOS.items():
                    activos = [k for k, v in perms.items() if v]
                    print(f"- {rol.value}: {', '.join(activos)}")

            elif opcion == "0":
                print("Cerrando MediControl...")
                break
            else:
                print("Opción no válida.")
        except Exception as err:
            print(f"[ERROR DE VALIDACIÓN / ACCESO]: {err}")


if __name__ == "__main__":
    ejecutar()
