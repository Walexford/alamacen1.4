import sqlite3
import os

# Calculamos la ruta de la carpeta principal (un nivel arriba de 'datos')
ruta_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ruta_db = os.path.join(ruta_raiz, 'almacen.db')

print(f"Creando/Verificando base de datos en: {ruta_db}")

conexion = sqlite3.connect(ruta_db)
cursor = conexion.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS USUARIOS (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS PRODUCTOS (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        categoria TEXT NULL,
        cantidad INTEGER NOT NULL,
        unidad TEXT NOT NULL,
        caducidad DATE NOT NULL,
        precio REAL NOT NULL
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS auditoria (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario TEXT NOT NULL,
        accion TEXT NOT NULL,
        fecha_hora TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        detalle TEXT    
    )
""")

try:
    cursor.execute("INSERT INTO USUARIOS (username, password) VALUES (?, ?)", ("admin", "1234"))
    print("Usuario 'admin' creado (pass: 1234).")
except sqlite3.IntegrityError:
    print("El usuario 'admin' ya existe.")

conexion.commit()
conexion.close()
print("¡Base de datos y tablas listas!")