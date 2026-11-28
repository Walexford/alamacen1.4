import sqlite3

def conectar():
    return sqlite3.connect('almacen.db')

# 1. Función para registrar en la AUDITORÍA (Requisito de tu rúbrica)
def registrar_auditoria(usuario, accion, detalle):
    conexion = conectar()
    cursor = conexion.cursor()
    cursor.execute(
        "INSERT INTO auditoria (usuario, accion, detalle) VALUES (?, ?, ?)",
        (usuario, accion, detalle)
    )
    conexion.commit()
    conexion.close()

# 2. Función para insertar un producto nuevo (Con el precio)
def insertar_producto(nombre, categoria, cantidad, unidad, caducidad, precio, usuario_actual):
    conexion = conectar()
    cursor = conexion.cursor()
    
    # Forzamos que la cantidad sea entera por seguridad
    cantidad = int(cantidad) 
    
    cursor.execute(
        "INSERT INTO productos (nombre, categoria, cantidad, unidad, caducidad, precio) VALUES (?, ?, ?, ?, ?, ?)",
        (nombre, categoria, cantidad, unidad, caducidad, precio)
    )
    conexion.commit()
    conexion.close()
    
    detalle = f"Se agregó: {nombre} (Cant: {cantidad} {unidad}, Precio: ${precio})"
    registrar_auditoria(usuario_actual, "INSERTAR", detalle)

# 3. Función para obtener todos los productos (Con el precio)
def obtener_productos():
    conexion = conectar()
    cursor = conexion.cursor()
    cursor.execute("SELECT nombre, categoria, cantidad, unidad, caducidad, precio FROM productos")
    filas = cursor.fetchall()
    conexion.close()
    
    productos = []
    for fila in filas:
        productos.append({
            "nombre": fila[0],
            "categoria": fila[1],
            "cantidad": fila[2],
            "unidad": fila[3],
            "caducidad": fila[4],
            "precio": fila[5]
        })
    return productos

# 4. Función para actualizar la cantidad de un producto (ESTA ES LA QUE FALTABA)
def actualizar_cantidad(nombre, nueva_cantidad, nueva_caducidad, nuevo_precio, usuario_actual):
    conexion = conectar()
    cursor = conexion.cursor()
    
    nueva_cantidad = int(nueva_cantidad)
    
    cursor.execute(
        "UPDATE productos SET cantidad = ?, caducidad = ?, precio = ? WHERE nombre = ?",
        (nueva_cantidad, nueva_caducidad, nuevo_precio, nombre)
    )
    conexion.commit()
    conexion.close()
    
    detalle = f"Se repuso stock de: {nombre}. Nueva cantidad: {nueva_cantidad}, Precio: ${nuevo_precio}"
    registrar_auditoria(usuario_actual, "MODIFICAR", detalle)

# 5. Función para obtener el historial de auditoría
def obtener_auditoria():
    conexion = conectar()
    cursor = conexion.cursor()
    cursor.execute("SELECT usuario, accion, fecha_hora, detalle FROM auditoria ORDER BY fecha_hora DESC")
    filas = cursor.fetchall()
    conexion.close()
    
    historial = []
    for fila in filas:
        historial.append({
            "usuario": fila[0],
            "accion": fila[1],
            "fecha_hora": fila[2],
            "detalle": fila[3]
        })
    return historial

# 6. Función para eliminar un producto
def eliminar_producto(nombre, usuario_actual):
    conexion = conectar()
    cursor = conexion.cursor()
    cursor.execute("DELETE FROM productos WHERE nombre = ?", (nombre,))
    conexion.commit()
    conexion.close()
    
    detalle = f"Se ELIMINÓ el producto: {nombre}"
    registrar_auditoria(usuario_actual, "ELIMINAR", detalle)

# 7. Función para buscar un producto
def buscar_producto(nombre, usuario_actual):
    conexion = conectar()
    cursor = conexion.cursor()
    # Buscamos que el nombre coincida parcialmente (usando LIKE)
    cursor.execute("SELECT nombre, categoria, cantidad, unidad, caducidad, precio FROM productos WHERE nombre LIKE ?", ('%' + nombre + '%',))
    filas = cursor.fetchall()
    conexion.close()
    
    detalle = f"Se BUSCÓ el producto: {nombre}"
    registrar_auditoria(usuario_actual, "BUSCAR", detalle)
    
    resultados = []
    for fila in filas:
        resultados.append({
            "nombre": fila[0],
            "categoria": fila[1],
            "cantidad": fila[2],
            "unidad": fila[3],
            "caducidad": fila[4],
            "precio": fila[5]
        })
    return resultados