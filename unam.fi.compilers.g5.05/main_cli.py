"""
Versión de consola (CLI) del Intérprete (UNAM FI · Grupo 5 · Equipo 05).
Recibe código por entrada directa o desde un archivo .txt, llama a `ejecutar_codigo`
e imprime en terminal tokens, estado sintáctico/semántico, tabla de símbolos y salida.
"""

import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.interpreter import ejecutar_codigo


def resolver_ruta_archivo(nombre_archivo):
    """Busca un .txt priorizando examples/ cuando no se especifica carpeta."""
    if not nombre_archivo.endswith('.txt'):
        nombre_archivo += '.txt'

    tiene_carpeta = os.sep in nombre_archivo or '/' in nombre_archivo
    if tiene_carpeta:
        rutas_posibles = [nombre_archivo, os.path.join(BASE_DIR, nombre_archivo)]
    else:
        rutas_posibles = [
            os.path.join(BASE_DIR, 'examples', nombre_archivo),
            os.path.join(BASE_DIR, nombre_archivo),
            nombre_archivo
        ]

    for ruta in rutas_posibles:
        if os.path.isfile(ruta):
            return ruta
    return None


def leer_entrada_consola():
    print("Intérprete – Proyecto Final de Compiladores (UNAM FI · Grupo 5 · Equipo 05)")
    tipo = input("Ingrese '1' para escribir una cadena o '2' para leer un archivo .txt: ").strip()

    if tipo == '1':
        return input("Ingrese la cadena de texto: ")

    if tipo == '2':
        nombre = input("Ingrese el nombre del archivo (.txt): ").strip()
        ruta = resolver_ruta_archivo(nombre)
        if not ruta:
            print("El archivo no se encontró. Verifique el nombre o la ruta en examples/.")
            return ""
        with open(ruta, 'r', encoding='utf-8') as archivo:
            return archivo.read()

    print("Opción inválida. Por favor, ingrese '1' o '2'.")
    return ""


def main():
    codigo = leer_entrada_consola()
    if not codigo:
        return

    resultado = ejecutar_codigo(codigo)

    print("\nCadena ingresada:")
    print(codigo)
    print("--------------------------------")
    print("Tokens encontrados:")
    for categoria, lista in resultado['lexer']['por_categoria'].items():
        if lista:
            print(f"{categoria}: {', '.join(lista)}")
    print(f"Total de tokens encontrados: {resultado['lexer']['total_tokens']}")
    print("--------------------------------")

    print(resultado['parser']['mensaje'])
    if not resultado['fases']['parser']:
        print(resultado['sdt']['mensaje'])
        if resultado['errores']:
            err = resultado['errores'][0]
            print(f"error in line {err['linea']}")
            print(f"[{err['fase']}] Línea {err['linea']}: {err['mensaje']}")
        return

    print(resultado['sdt']['mensaje'])
    if not resultado['fases']['sdt']:
        if resultado['errores']:
            err = resultado['errores'][0]
            print(f"error in line {err['linea']}")
            print(f"[{err['fase']}] Línea {err['linea']}: {err['mensaje']}")
        return

    print("--------------------------------")
    print("Tabla de Símbolos (Memoria):")
    for sim in resultado['sdt']['tabla_simbolos']:
        valor = sim['valor'] if sim['valor'] is not None else 'None'
        print(f"  {sim['tipo']} {sim['nombre']} = {valor} (línea {sim['linea']})")

    print("--------------------------------")
    if resultado['fases']['ejecucion']:
        print("Salida de Consola:")
        if resultado['ejecucion']['consola']:
            for linea_salida in resultado['ejecucion']['consola']:
                print(f"  > {linea_salida}")
        else:
            print("  (Sin instrucciones printf/print)")
    else:
        err = resultado['errores'][0]
        print(f"[{err['fase']}] Línea {err['linea']}: {err['mensaje']}")


if __name__ == '__main__':
    main()
