import sqlite3
print("Creando la base de datos...")
conexion = sqlite3.connect('almacen.db')
cursor = conexion.cursor()
cursor.execute("""
    CREATE TABLE IF NOT EXISTS USUARIOS (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL
    )
""")
print("Tabla USUARIOS creada correctamente.")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS PRODUCTOS (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        categoria TEXT NULL,
        cantidad INTEGER NOT NULL,
        unidad TEXT NOT NULL,
        caducidad date not null,
        precio REAL NOT NULL
        
    )
""")
print("Tabla PRODUCTOS fue creada correctamente.")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS auditoria (
     id integer primary key autoincrement,
     usuario text not null,
     accion text not null,
     fecha_hora timestamp default current_timestamp,
     detalle text    
    )
""")
print("Tabla auditoria fue creada correctamente.")
#creando usario de prueba
try:
    cursor.execute("""INSERT INTO USUARIOS (username, password) VALUES (?, ?)"""
                   , ("admin", "admin123"))
    print("Usuario de prueba 'admin' creado correctamente.")
except sqlite3.IntegrityError:
    print("El usuario 'admin' ya existe.")

commit = conexion.commit()
conexion.close()
print("Base de datos almacen.db creada correctamente.")
