"""
TDAs y estructuras de datos base: Token, Pila, TablaSimbolos y ErrorHandler.
Reciben datos léxicos, semánticos o de ejecución desde cada fase del intérprete
y devuelven listas o diccionarios simples compatibles con salida JSON y consola.
"""


class Token:
    """Unidad léxica con categoría, lexema y línea de origen."""

    def __init__(self, categoria, lexema, linea):
        self.categoria = categoria
        self.lexema = lexema
        self.linea = linea

    def to_dict(self):
        return {
            'categoria': self.categoria,
            'lexema': self.lexema,
            'linea': self.linea
        }


class Pila:
    """Pila LIFO sobre lista de Python para evaluar expresiones aritméticas."""

    def __init__(self):
        self._elementos = []

    def push(self, dato):
        self._elementos.append(dato)

    def pop(self):
        if self.esta_vacia():
            return None
        return self._elementos.pop()

    def peek(self):
        if self.esta_vacia():
            return None
        return self._elementos[-1]

    def esta_vacia(self):
        return len(self._elementos) == 0


class TablaSimbolos:
    """Tabla hash de variables declaradas con tipo, valor en memoria y línea."""

    def __init__(self):
        # Estructura interna: { nombre: {'tipo': ..., 'valor': ..., 'linea': ...} }
        self._simbolos = {}

    def existe(self, nombre):
        return nombre in self._simbolos

    def declarar(self, nombre, tipo, linea, valor=None):
        self._simbolos[nombre] = {'tipo': tipo, 'valor': valor, 'linea': linea}

    def asignar(self, nombre, valor):
        if nombre in self._simbolos:
            self._simbolos[nombre]['valor'] = valor

    def obtener(self, nombre):
        return self._simbolos.get(nombre)

    def obtener_tipo(self, nombre):
        simbolo = self._simbolos.get(nombre)
        return simbolo['tipo'] if simbolo else None

    def obtener_valor(self, nombre):
        simbolo = self._simbolos.get(nombre)
        return simbolo['valor'] if simbolo else None

    def to_list(self):
        return [
            {
                'nombre': nombre,
                'tipo': datos['tipo'],
                'valor': datos['valor'],
                'linea': datos['linea']
            }
            for nombre, datos in self._simbolos.items()
        ]


class ErrorHandler:
    """Registro centralizado de errores por fase, línea y mensaje."""

    def __init__(self):
        self._errores = []

    def agregar_error(self, fase, linea, mensaje):
        self._errores.append({'fase': fase, 'linea': linea, 'mensaje': mensaje})

    def tiene_errores(self):
        return len(self._errores) > 0

    def obtener_errores(self):
        return list(self._errores)
