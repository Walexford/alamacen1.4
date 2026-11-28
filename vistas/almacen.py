import json
import os
import time
from datetime import datetime, timedelta
from logica.exportador import exportar_a_csv, exportar_a_txt
from datos.base_datos import insertar_producto, obtener_productos, actualizar_cantidad, registrar_auditoria, obtener_auditoria, eliminar_producto, buscar_producto
from logica.exportador import exportar_a_csv, exportar_a_txt
# ==========================================
# CONFIGURACIÓN DE PERSISTENCIA Y REGLAS DE NEGOCIO
# ==========================================
ARCHIVO_INVENTARIO = "inventario.json" # CAMBIO: Ya no se usa para el inventario, solo queda por referencia
ARCHIVO_HISTORIAL = "historial_ingresos.json" # El historial se mantiene en JSON por ahora

LIMITE_MAXIMO_STOCK = 250
UMBRAL_STOCK_BAJO = 5
DIAS_VENTANA_CADUCIDAD = 3
FECHA_CADUCIDAD_POR_DEFECTO = "2026-12-20"

USUARIOS_VALIDOS = {
    "admin": "1234",
    "almacen": "almacen2026",
}

# ==========================================
# UTILIDADES
# ==========================================
def limpiar_pantalla():
    os.system("cls" if os.name == "nt" else "clear")

def pausa_usuario(mensaje="\nPresiona [ENTER] para continuar..."):
    input(mensaje)

def esperar(segundos=1.2):
    time.sleep(segundos)

def leer_fecha_caducidad(mensaje, fecha_por_defecto=None, permitir_vacio=False):
    while True:
        entrada = input(mensaje).strip()
        if not entrada and permitir_vacio:
            return fecha_por_defecto
        try:
            datetime.strptime(entrada, "%Y-%m-%d")
            return entrada
        except ValueError:
            print("[Error] Formato inválido. Usa YYYY-MM-DD (ejemplo: 2026-12-20).")
            esperar(0.8)

# ==========================================
# MODELO DE DATOS (POO BÁSICA)
# ==========================================
class Producto:
    # CAMBIO: Agregamos el atributo 'precio' al constructor
    def __init__(self, nombre, categoria, cantidad, unidad, caducidad, precio):
        self.nombre = nombre
        self.categoria = categoria
        self.cantidad = cantidad
        self.unidad = unidad
        self.caducidad = caducidad
        self.precio = precio # <-- NUEVO

    def a_diccionario(self):
        return {
            "nombre": self.nombre,
            "categoria": self.categoria,
            "cantidad": self.cantidad,
            "unidad": self.unidad,
            "caducidad": self.caducidad,
            "precio": self.precio, # <-- NUEVO
        }

# ==========================================
# CAPA DE PERSISTENCIA (SOLO PARA HISTORIAL JSON)
# ==========================================
# NOTA: Las funciones cargar_datos y guardar_datos se mantienen para el historial_ingresos.json
def cargar_datos(ruta_archivo, datos_por_defecto):
    if os.path.exists(ruta_archivo):
        try:
            with open(ruta_archivo, "r", encoding="utf-8") as archivo:
                return json.load(archivo)
        except (json.JSONDecodeError, OSError):
            print(f"[Aviso] Error al leer {ruta_archivo}. Restaurando valores iniciales...")
            esperar(1.5)
    guardar_datos(ruta_archivo, datos_por_defecto)
    return datos_por_defecto

def guardar_datos(ruta_archivo, datos):
    try:
        with open(ruta_archivo, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, indent=4, ensure_ascii=False)
    except OSError as error:
        print(f"[Error crítico] No se pudo guardar en {ruta_archivo}: {error}")
        pausa_usuario()

def reiniciar_datos_prueba():
    limpiar_pantalla()
    print("=" * 55)
    print("   ELIMINAR DATOS DE PRUEBA Y REINICIAR SISTEMA")
    print("=" * 55)
    print("Esta acción borrará permanentemente el historial JSON.")
    print("NOTA: Para borrar la base de datos, elimina el archivo 'almacen.db' manualmente.")
    
    confirmacion = input("\n¿Estás seguro de continuar? (s/n): ").strip().lower()
    if confirmacion != "s":
        print("\nOperación cancelada. No se borró ningún dato.")
        esperar(1.2)
        return None, None

    print("\nEliminando archivo de historial...")
    esperar(1.0)

    if os.path.exists(ARCHIVO_HISTORIAL):
        os.remove(ARCHIVO_HISTORIAL)

    historial_limpio = cargar_datos(ARCHIVO_HISTORIAL, [])

    print("[Éxito] Historial reiniciado. (El inventario en BD se mantiene).")
    pausa_usuario("\nPresiona [ENTER] para volver al menú principal...")
    return [], historial_limpio

# ==========================================
# MÓDULO DE AUTENTICACIÓN
# ==========================================
def iniciar_sesion():
    limpiar_pantalla()
    print("=" * 50)
    print("   SISTEMA DE GESTIÓN DE ALMACÉN - ACCESO")
    print("=" * 50)
    print("Usuarios de prueba -> admin / 1234  |  almacen / almacen2026\n")

    intentos = 3
    while intentos > 0:
        usuario = input("Usuario: ").strip()
        clave = input("Contraseña: ").strip()

        print("\nVerificando credenciales...")
        esperar(1.0)

        if usuario in USUARIOS_VALIDOS and USUARIOS_VALIDOS[usuario] == clave:
            print(f"[Acceso concedido] Bienvenido(a), {usuario}.")
            print("Cargando base de datos del almacén...")
            esperar(1.5)
            return usuario

        intentos -= 1
        print(f"[Error] Credenciales incorrectas. Intentos restantes: {intentos}")
        esperar(1.2)
        print("-" * 50)

    print("\nSe agotaron los intentos de inicio de sesión. Cerrando sistema...")
    esperar(1.5)
    return None

# ==========================================
# RECURSIVIDAD Y ORDENAMIENTO
# ==========================================
def calcular_stock_total_recursivo(productos, indice=0):
    if indice >= len(productos):
        return 0
    cantidad_actual = productos[indice].get("cantidad", 0)
    return cantidad_actual + calcular_stock_total_recursivo(productos, indice + 1)

def ordenar_por_cantidad_burbuja(productos, descendente=False):
    lista_ordenada = productos.copy()
    total_elementos = len(lista_ordenada)

    for pasada in range(total_elementos):
        hubo_intercambio = False
        for actual in range(0, total_elementos - pasada - 1):
            cant_actual = lista_ordenada[actual]["cantidad"]
            cant_siguiente = lista_ordenada[actual + 1]["cantidad"]

            debe_intercambiar = (
                cant_actual < cant_siguiente if descendente else cant_actual > cant_siguiente
            )

            if debe_intercambiar:
                lista_ordenada[actual], lista_ordenada[actual + 1] = (
                    lista_ordenada[actual + 1],
                    lista_ordenada[actual],
                )
                hubo_intercambio = True
        if not hubo_intercambio:
            break
    return lista_ordenada

# ==========================================
# MÓDULO DE ALERTAS
# ==========================================
def _evaluar_caducidad_producto(producto, hoy, limite_vencimiento):
    try:
        fecha_cad = datetime.strptime(producto["caducidad"], "%Y-%m-%d").date()
    except (KeyError, ValueError):
        return None
    if fecha_cad <= limite_vencimiento:
        estado = "VENCIDO" if fecha_cad < hoy else "Vence pronto"
        return (producto["nombre"], producto["caducidad"], estado)
    return None

def obtener_alertas_activas(inventario):
    alertas_stock = [p for p in inventario if p["cantidad"] < UMBRAL_STOCK_BAJO]
    hoy = datetime.now().date()
    limite_vencimiento = hoy + timedelta(days=DIAS_VENTANA_CADUCIDAD)
    alertas_caducidad = []
    for producto in inventario:
        alerta = _evaluar_caducidad_producto(producto, hoy, limite_vencimiento)
        if alerta is not None:
            alertas_caducidad.append(alerta)
    return alertas_stock, alertas_caducidad

def mostrar_panel_alertas_persistente(inventario):
    alertas_stock, alertas_caducidad = obtener_alertas_activas(inventario)
    print("!" * 65)
    print(" PANEL DE ALERTAS PERSISTENTES DEL ALMACÉN")
    print("!" * 65)
    if alertas_stock:
        print(f" [!] STOCK BAJO ({len(alertas_stock)} producto(s)):")
        for p in alertas_stock:
            print(f"     * {p['nombre']}: {p['cantidad']} {p['unidad']}")
    else:
        print(" [OK] Niveles de stock óptimos.")

    if alertas_caducidad:
        print(f" [!] CADUCIDAD CERCANA / VENCIDOS ({len(alertas_caducidad)} producto(s)):")
        for nombre, fecha, estado in alertas_caducidad:
            print(f"     * {nombre} ({fecha}) -> {estado}")
    else:
        print(" [OK] Sin productos próximos a vencer.")
    print("!" * 65)

# ==========================================
# FUNCIONES OPERATIVAS
# ==========================================
def ver_inventario(inventario):
    limpiar_pantalla()
    print("Opciones de visualización del inventario:")
    print(" 1. Orden de registro (original)")
    print(" 2. Ordenar por cantidad: menor a mayor (Burbuja)")
    print(" 3. Ordenar por cantidad: mayor a menor (Burbuja)")

    criterio = input("\nElige cómo mostrar el inventario (1-3) [Enter = 1]: ").strip() or "1"

    if criterio == "2":
        productos_a_mostrar = ordenar_por_cantidad_burbuja(inventario, descendente=False)
        etiqueta_orden = "Menor a mayor cantidad (Burbuja)"
    elif criterio == "3":
        productos_a_mostrar = ordenar_por_cantidad_burbuja(inventario, descendente=True)
        etiqueta_orden = "Mayor a menor cantidad (Burbuja)"
    else:
        productos_a_mostrar = inventario
        etiqueta_orden = "Orden original"

    esperar(0.5)
    total_unidades = calcular_stock_total_recursivo(productos_a_mostrar)

    print("\n" + "=" * 85) # CAMBIO: Ajustamos el ancho de la tabla
    print(f"INVENTARIO GENERAL | {etiqueta_orden} | Máx: {LIMITE_MAXIMO_STOCK}")
    print("=" * 85)
    # CAMBIO: Agregamos la columna PRECIO al encabezado
    print(f"{'PRODUCTO':<25} | {'CATEGORÍA':<10} | {'CANTIDAD':<12} | {'PRECIO':<10} | {'CADUCIDAD'}")
    print("-" * 85)
    for p in productos_a_mostrar:
        cant_str = f"{p['cantidad']} {p['unidad']}"
        # CAMBIO: Mostramos el precio formateado en la tabla
        print(f"{p['nombre']:<25} | {p['categoria']:<10} | {cant_str:<12} | ${p['precio']:<9.2f} | {p['caducidad']}")
    print("-" * 85)
    print(f"Total acumulado de unidades/medidas registradas (recursivo): {total_unidades}")
    print("=" * 85)
    pausa_usuario("\nPresiona [ENTER] para volver al menú principal...")

def anadir_producto(inventario, historial, usuario_actual):
    limpiar_pantalla()
    print("=" * 55)
    print(f"AÑADIR PRODUCTO AL ALMACÉN (Límite máx: {LIMITE_MAXIMO_STOCK} unidades)")
    print("=" * 55)

    nombre = input("Nombre del producto: ").strip()
    if not nombre:
        print("\n[Error] El nombre no puede estar vacío.")
        esperar(1.3)
        return

    producto_existente = next(
        (p for p in inventario if p["nombre"].lower() == nombre.lower()), None
    )
    stock_actual = producto_existente["cantidad"] if producto_existente else 0
    espacio_disponible = LIMITE_MAXIMO_STOCK - stock_actual

    if producto_existente and espacio_disponible <= 0:
        print(f"\n[Bloqueado] '{producto_existente['nombre']}' ya alcanzó el límite máximo.")
        pausa_usuario("\nPresiona [ENTER] para volver al menú principal...")
        return

    if producto_existente:
        print(f"\n[Info] '{producto_existente['nombre']}' ya existe (Stock actual: {stock_actual} {producto_existente['unidad']}).")
        print(f"[Info] Capacidad disponible para agregar: hasta {espacio_disponible} {producto_existente['unidad']}.\n")
        esperar(0.7)

    while True:
        try:
            # CAMBIO: Ahora la cantidad se pide como entero (int) en lugar de float
            cantidad = int(input(f"Cantidad a ingresar (1 - {espacio_disponible}): "))
            if cantidad <= 0:
                print("[Error] La cantidad debe ser mayor a cero.")
                esperar(0.8)
                continue
            if cantidad > LIMITE_MAXIMO_STOCK:
                print(f"[Error] Cantidad irreal. No se permite ingresar más de {LIMITE_MAXIMO_STOCK} unidades.")
                esperar(1.0)
                continue
            if (stock_actual + cantidad) > LIMITE_MAXIMO_STOCK:
                print(f"[Error] Se excede la capacidad máxima del almacén ({LIMITE_MAXIMO_STOCK}). Solo puedes agregar hasta {espacio_disponible}.")
                esperar(1.0)
                continue
            break
        except ValueError:
            print("[Error] Debes ingresar un número entero válido.")
            esperar(0.8)

    # CAMBIO: Preguntamos el precio después de la cantidad
    while True:
        try:
            precio = float(input("Precio unitario ($): "))
            if precio < 0:
                print("[Error] El precio no puede ser negativo.")
                esperar(0.8)
                continue
            break
        except ValueError:
            print("[Error] Debes ingresar un valor numérico válido para el precio.")
            esperar(0.8)

    if producto_existente:
        producto_existente["cantidad"] += cantidad
        producto_existente["caducidad"] = leer_fecha_caducidad(
            f"Nueva fecha de caducidad YYYY-MM-DD (Enter para mantener {producto_existente['caducidad']}): ",
            fecha_por_defecto=producto_existente["caducidad"],
            permitir_vacio=True,
        )
        categoria_reg = producto_existente["categoria"]
        unidad_reg = producto_existente["unidad"]
        caducidad_reg = producto_existente["caducidad"]
        tipo_movimiento = "REPOSICIÓN DE STOCK"
    else:
        categoria_reg = input("Categoría (Carne, Verdura, Crema, Abarrotes, etc.): ").strip() or "General"
        unidad_reg = input("Unidad de medida (kg, unidades, frascos, litros): ").strip() or "unidades"
        caducidad_reg = leer_fecha_caducidad(
            f"Fecha de caducidad (YYYY-MM-DD) [Enter para {FECHA_CADUCIDAD_POR_DEFECTO}]: ",
            fecha_por_defecto=FECHA_CADUCIDAD_POR_DEFECTO,
            permitir_vacio=True,
        )
        nuevo_prod = Producto(nombre, categoria_reg, cantidad, unidad_reg, caducidad_reg, precio)
        inventario.append(nuevo_prod.a_diccionario())
        tipo_movimiento = "NUEVO PRODUCTO"

    registro_historial = {
        "fecha_hora": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "usuario": usuario_actual,
        "tipo": tipo_movimiento,
        "producto": nombre,
        "categoria": categoria_reg,
        "cantidad_agregada": cantidad,
        "unidad": unidad_reg,
        "caducidad_asignada": caducidad_reg,
    }
    historial.append(registro_historial)

    print("\nGuardando cambios en la base de datos...")
    esperar(1.0)
    
    # CAMBIO: Guardamos en la Base de Datos usando las funciones importadas
    if producto_existente:
        actualizar_cantidad(nombre, producto_existente["cantidad"], caducidad_reg, precio, usuario_actual)
    else:
        insertar_producto(nombre, categoria_reg, cantidad, unidad_reg, caducidad_reg, precio, usuario_actual)
    
    # El historial se sigue guardando en JSON
    guardar_datos(ARCHIVO_HISTORIAL, historial)

    print(f"[Éxito] '{nombre}' registrado ({cantidad} {unidad_reg}) y guardado permanentemente.")
    pausa_usuario("\nPresiona [ENTER] para volver al menú principal...")

def ver_historial_ingresos(historial):
    limpiar_pantalla()
    print("Consultando bitácora de ingresos...\n")
    esperar(0.7)
    print("=" * 85)
    print("HISTORIAL DE PRODUCTOS AÑADIDOS AL ALMACÉN")
    print("=" * 85)
    if not historial:
        print("Aún no se han registrado ingresos en el historial.")
    else:
        print(f"{'FECHA Y HORA':<20} | {'USUARIO':<10} | {'ACCIÓN':<19} | {'PRODUCTO':<18} | {'CANTIDAD'}")
        print("-" * 85)
        for h in historial:
            cant_str = f"+{h['cantidad_agregada']} {h['unidad']}"
            print(f"{h['fecha_hora']:<20} | {h['usuario']:<10} | {h['tipo']:<19} | {h['producto']:<18} | {cant_str}")
    print("=" * 85)
    pausa_usuario("\nPresiona [ENTER] para volver al menú principal...")

def mostrar_stock_bajo(inventario):
    limpiar_pantalla()
    print("Analizando niveles de stock...\n")
    esperar(0.7)
    print("=" * 45)
    print(f"DETALLE DE PRODUCTOS CON STOCK BAJO (< {UMBRAL_STOCK_BAJO})")
    print("=" * 45)
    stock_bajo = [p for p in inventario if p["cantidad"] < UMBRAL_STOCK_BAJO]
    if stock_bajo:
        for p in stock_bajo:
            print(f" - {p['nombre']} ({p['categoria']}): Solo quedan {p['cantidad']} {p['unidad']}")
    else:
        print(" No hay productos con stock bajo.")
    print("=" * 45)
    pausa_usuario("\nPresiona [ENTER] para volver al menú principal...")

def mostrar_proximos_a_vencer(inventario):
    limpiar_pantalla()
    print("Revisando fechas de caducidad...\n")
    esperar(0.7)
    print("=" * 45)
    print(f"DETALLE DE CADUCIDAD (VENTANA DE {DIAS_VENTANA_CADUCIDAD} DÍAS)")
    print("=" * 45)
    _, alertas_caducidad = obtener_alertas_activas(inventario)
    if alertas_caducidad:
        for nombre, fecha, estado in alertas_caducidad:
            print(f" - {nombre} ({fecha}): {estado}")
    else:
        print(" Ningún producto está próximo a vencer.")
    print("=" * 45)
    pausa_usuario("\nPresiona [ENTER] para volver al menú principal...")

def ver_auditoria_bd():
    
    limpiar_pantalla()
    print("Consultando historial de auditoría en la Base de Datos...\n")
    esperar(0.7)

    auditoria = obtener_auditoria()

    print("=" * 100)
    print("HISTORIAL DE AUDITORÍA (Registro de cambios en SQLite)")
    print("=" * 100)
    
    if not auditoria:
        print("No hay registros de auditoría aún.")
    else:
        print(f"{'FECHA Y HORA':<20} | {'USUARIO':<10} | {'ACCIÓN':<12} | {'DETALLE'}")
        print("-" * 100)
        for reg in auditoria:
            print(f"{reg['fecha_hora']:<20} | {reg['usuario']:<10} | {reg['accion']:<12} | {reg['detalle']}")
    
    print("=" * 100)
    pausa_usuario("\nPresiona [ENTER] para volver al menú principal...")

def menu_eliminar_producto(inventario, usuario_actual):
    limpiar_pantalla()
    print("=" * 50)
    print("   ELIMINAR PRODUCTO")
    print("=" * 50)
    nombre = input("Nombre exacto del producto a eliminar: ").strip()
    
    # Verificamos si existe
    existe = any(p["nombre"].lower() == nombre.lower() for p in inventario)
    
    if not existe:
        print(f"\n[Error] El producto '{nombre}' no existe en el inventario.")
        pausa_usuario()
        return

    confirmar = input(f"¿Seguro que deseas eliminar '{nombre}'? (s/n): ").strip().lower()
    if confirmar == "s":
        eliminar_producto(nombre, usuario_actual)
        print("\n[Éxito] Producto eliminado de la base de datos.")
    else:
        print("\nOperación cancelada.")
    pausa_usuario()

def menu_buscar_producto(usuario_actual):
    limpiar_pantalla()
    print("=" * 50)
    print("   BUSCAR PRODUCTO")
    print("=" * 50)
    nombre = input("Ingresa el nombre (o parte del nombre) a buscar: ").strip()
    
    resultados = buscar_producto(nombre, usuario_actual)
    
    print("\n" + "=" * 80)
    print(f"RESULTADOS DE BÚSQUEDA PARA: '{nombre}'")
    print("=" * 80)
    if not resultados:
        print("No se encontraron productos con ese nombre.")
    else:
        print(f"{'PRODUCTO':<25} | {'CANTIDAD':<10} | {'PRECIO':<10} | {'CADUCIDAD'}")
        print("-" * 80)
        for p in resultados:
            cant_str = f"{p['cantidad']} {p['unidad']}"
            print(f"{p['nombre']:<25} | {cant_str:<10} | ${p['precio']:<9.2f} | {p['caducidad']}")
    print("=" * 80)
    pausa_usuario()

def menu_exportacion(inventario):
    limpiar_pantalla()
    print("=" * 50)
    print("   EXPORTAR INVENTARIO")
    print("=" * 50)
    print("1. Exportar a CSV (Excel)")
    print("2. Exportar a TXT (Texto plano)")
    print("3. Volver al menú principal")
    
    opcion = input("\nSelecciona una opción (1-3): ").strip()
    
    if opcion == "1":
        exito, msj = exportar_a_csv(inventario)
        if exito:
            print(f"\n[Éxito] Inventario exportado a: {msj}")
        else:
            print(f"\n[Error] No se pudo exportar: {msj}")
    elif opcion == "2":
        exito, msj = exportar_a_txt(inventario)
        if exito:
            print(f"\n[Éxito] Inventario exportado a: {msj}")
        else:
            print(f"\n[Error] No se pudo exportar: {msj}")
    elif opcion == "3":
        return
    else:
        print("\n[Error] Opción no válida.")
        
    pausa_usuario()

# ==========================================
# CONTROLADOR PRINCIPAL
# ==========================================
def main():
    usuario_activo = iniciar_sesion()
    if not usuario_activo:
        return

    # CAMBIO: Cargamos el inventario desde la Base de Datos (SQLite) en lugar del JSON
    inventario = obtener_productos()
    # El historial se sigue cargando desde el JSON
    historial = cargar_datos(ARCHIVO_HISTORIAL, [])

    while True:
        limpiar_pantalla()
        mostrar_panel_alertas_persistente(inventario)

        print(f"\n--- MENÚ DE ALMACÉN (Usuario: {usuario_activo}) ---")
        print("1. Ver Inventario General")
        print("2. Añadir producto / Reponer stock")
        print("3. Ver Historial de productos añadidos (JSON)")
        print("4. Ver detalle de productos con stock bajo")
        print("5. Ver detalle de productos próximos a vencer / vencidos")
        print("6. Eliminar datos de prueba / Reiniciar sistema")
        print("7. Ver Auditoría del Sistema (Base de Datos)")
        print("8. Exportar Inventario (CSV / TXT)")
        print("9. Buscar Producto")          # <-- NUEVA
        print("10. Eliminar Producto")       # <-- NUEVA
        print("11. Salir")                   # <-- AHORA ES 11

        opcion = input("\nSelecciona una opción (1-11): ").strip()
        
        if opcion == "1":
            ver_inventario(inventario)
            inventario = obtener_productos() 
        elif opcion == "2":
            anadir_producto(inventario, historial, usuario_activo)
            inventario = obtener_productos()
        elif opcion == "3":
            ver_historial_ingresos(historial)
        elif opcion == "4":
            mostrar_stock_bajo(inventario)
        elif opcion == "5":
            mostrar_proximos_a_vencer(inventario)
        elif opcion == "6":
            inv_limpio, hist_limpio = reiniciar_datos_prueba()
            if inv_limpio is not None:
                inventario = obtener_productos()
                historial = hist_limpio
        elif opcion == "7":
            ver_auditoria_bd()
        elif opcion == "8":
            menu_exportacion(inventario)
        elif opcion == "9":                 # <-- NUEVA
            menu_buscar_producto(usuario_activo)
        elif opcion == "10":                # <-- NUEVA
            menu_eliminar_producto(inventario, usuario_activo)
            inventario = obtener_productos() # Recargamos porque eliminamos algo
        elif opcion == "11":                # <-- AHORA ES 11
            print("\nGuardando estado final del almacén...")
            guardar_datos(ARCHIVO_HISTORIAL, historial)
            esperar(1.2)
            print("Datos guardados correctamente. ¡Hasta luego!")
            esperar(1.0)
            break
        else:
            print("\n[Error] Opción no válida. Elige un número entre 1 y 11.")
            esperar(1.2)

if __name__ == "__main__":
    main()