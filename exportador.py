import csv
import os

def exportar_a_csv(inventario, nombre_archivo="reporte_inventario.csv"):
    """Exporta la lista de productos a un archivo CSV."""
    try:
        with open(nombre_archivo, mode='w', newline='', encoding='utf-8') as archivo:
            escritor = csv.writer(archivo)
            # Escribimos los encabezados
            escritor.writerow(["Nombre", "Categoria", "Cantidad", "Unidad", "Caducidad", "Precio"])
            # Escribimos los datos
            for p in inventario:
                escritor.writerow([p["nombre"], p["categoria"], p["cantidad"], p["unidad"], p["caducidad"], p["precio"]])
        return True, nombre_archivo
    except Exception as e:
        return False, str(e)

def exportar_a_txt(inventario, nombre_archivo="reporte_inventario.txt"):
    """Exporta la lista de productos a un archivo de texto plano."""
    try:
        with open(nombre_archivo, mode='w', encoding='utf-8') as archivo:
            archivo.write("=" * 60 + "\n")
            archivo.write("REPORTE DE INVENTARIO\n")
            archivo.write("=" * 60 + "\n\n")
            for p in inventario:
                archivo.write(f"Producto: {p['nombre']}\n")
                archivo.write(f"Categoría: {p['categoria']}\n")
                archivo.write(f"Cantidad: {p['cantidad']} {p['unidad']}\n")
                archivo.write(f"Precio: ${p['precio']:.2f}\n")
                archivo.write(f"Caducidad: {p['caducidad']}\n")
                archivo.write("-" * 60 + "\n")
        return True, nombre_archivo
    except Exception as e:
        return False, str(e)