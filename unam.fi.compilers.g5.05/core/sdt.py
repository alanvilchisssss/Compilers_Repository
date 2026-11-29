"""
Analizador Semántico (SDT - Syntax Directed Translation).
Recibe `arbol_instrucciones` y `TablaSimbolos`, verifica tipos, declaraciones
previas y reglas de `printf`/`print`, y devuelve `True` o `False`.
"""


def deducir_tipo_constante(texto_constante):
    """Clasifica una constante literal en 'string', 'char', 'float' o 'int'."""
    if texto_constante.startswith('"') and texto_constante.endswith('"'):
        return 'string'
    if texto_constante.startswith("'") and texto_constante.endswith("'"):
        return 'char'
    if '.' in texto_constante:
        return 'float'
    return 'int'


class AnalizadorSDT:
    """Valida las reglas semánticas y registra las variables en TablaSimbolos."""

    def __init__(self, tabla_simbolos, error_handler):
        self.tabla_simbolos = tabla_simbolos
        self.error_handler = error_handler

    def _error(self, linea, mensaje):
        self.error_handler.agregar_error('Semántico', linea, mensaje)
        return False

    def _evaluar_tipo_expresion(self, tokens_expresion, linea):
        """Deduce el tipo resultante de una expresión y valida sus operandos."""
        tiene_operadores = any(t['categoria'] == 'operator' for t in tokens_expresion)
        tipos_operandos = []

        for tok in tokens_expresion:
            if tok['categoria'] == 'constant':
                tipos_operandos.append(deducir_tipo_constante(tok['lexema']))
            elif tok['categoria'] == 'identifier':
                nombre = tok['lexema']
                if not self.tabla_simbolos.existe(nombre):
                    self._error(linea, f"La variable '{nombre}' se usa antes de ser declarada.")
                    return None
                tipos_operandos.append(self.tabla_simbolos.obtener_tipo(nombre))

        if not tiene_operadores:
            return tipos_operandos[0]

        for tipo_op in tipos_operandos:
            if tipo_op not in ('int', 'float'):
                self._error(linea, f"No se pueden realizar operaciones aritméticas con valores de tipo '{tipo_op}'.")
                return None

        return 'float' if 'float' in tipos_operandos else 'int'

    def verificar(self, arbol_instrucciones):
        for instruccion in arbol_instrucciones:
            tipo_inst = instruccion['tipo_instruccion']
            linea = instruccion['linea']

            if tipo_inst in ('declaracion_simple', 'declaracion_asignacion'):
                tipo_var = instruccion['tipo_dato']
                nombre_var = instruccion['variable']

                if tipo_var == 'void':
                    return self._error(linea, f"No se puede declarar la variable '{nombre_var}' como 'void'.")
                if self.tabla_simbolos.existe(nombre_var):
                    return self._error(linea, f"La variable '{nombre_var}' ya fue declarada previamente.")

                if tipo_inst == 'declaracion_asignacion':
                    tipo_expr = self._evaluar_tipo_expresion(instruccion['expresion'], linea)
                    if tipo_expr is None:
                        return False
                    if tipo_var != tipo_expr:
                        return self._error(
                            linea,
                            f"Incompatibilidad de tipos: no se puede asignar '{tipo_expr}' a la variable '{tipo_var}' llamada '{nombre_var}'."
                        )

                self.tabla_simbolos.declarar(nombre_var, tipo_var, linea)

            elif tipo_inst == 'reasignacion':
                nombre_var = instruccion['variable']
                if not self.tabla_simbolos.existe(nombre_var):
                    return self._error(linea, f"No se puede reasignar '{nombre_var}' porque no ha sido declarada.")

                tipo_var = self.tabla_simbolos.obtener_tipo(nombre_var)
                tipo_expr = self._evaluar_tipo_expresion(instruccion['expresion'], linea)
                if tipo_expr is None:
                    return False
                if tipo_var != tipo_expr:
                    return self._error(
                        linea,
                        f"Incompatibilidad de tipos: no se puede asignar '{tipo_expr}' a la variable '{tipo_var}' llamada '{nombre_var}'."
                    )

            elif tipo_inst in ('llamada_simple', 'llamada_con_arg'):
                arg1 = instruccion['arg1']
                if instruccion['categoria_arg1'] != 'constant' or deducir_tipo_constante(arg1) != 'string':
                    return self._error(
                        linea,
                        f"El primer argumento de '{instruccion['funcion']}' debe ser una cadena de texto entre comillas dobles."
                    )

                if tipo_inst == 'llamada_con_arg':
                    arg2 = instruccion['arg2']
                    if instruccion['categoria_arg2'] == 'identifier' and not self.tabla_simbolos.existe(arg2):
                        return self._error(
                            linea,
                            f"La variable '{arg2}' usada en '{instruccion['funcion']}' no ha sido declarada."
                        )

        return True
