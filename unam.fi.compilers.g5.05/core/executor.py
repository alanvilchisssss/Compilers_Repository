"""
Evaluador y ejecutor de instrucciones del Intérprete.
Recibe `arbol_instrucciones` y `TablaSimbolos`, evalúa expresiones aritméticas
en postfija usando `Pila` y devuelve `(exito, salidas_consola)`.
"""

from core.structures import Pila
from core.sdt import deducir_tipo_constante


class Ejecutor:
    """Ejecuta declaraciones, reasignaciones y llamadas a printf/print."""

    PRECEDENCIA = {'+': 1, '-': 1, '*': 2, '/': 2, 'u-': 3}

    def __init__(self, tabla_simbolos, error_handler):
        self.tabla_simbolos = tabla_simbolos
        self.error_handler = error_handler

    def _error(self, linea, mensaje):
        self.error_handler.agregar_error('Ejecución', linea, mensaje)
        return False, []

    def _obtener_valor_constante(self, lexema):
        tipo = deducir_tipo_constante(lexema)
        if tipo == 'int':
            return int(lexema)
        if tipo == 'float':
            return float(lexema)
        return lexema[1:-1]

    def _infija_a_postfija(self, tokens_expresion):
        """Algoritmo Shunting-Yard con Pila para respetar precedencia y paréntesis."""
        salida = []
        pila_ops = Pila()

        for tok in tokens_expresion:
            cat = tok['categoria']
            lexema = tok['lexema']

            if cat in ('constant', 'identifier'):
                salida.append(tok)
            elif lexema == '(':
                pila_ops.push(lexema)
            elif lexema == ')':
                while not pila_ops.esta_vacia() and pila_ops.peek() != '(':
                    salida.append({'categoria': 'operator', 'lexema': pila_ops.pop()})
                pila_ops.pop()
            else:
                op = 'u-' if tok.get('unario') else lexema
                while (
                    not pila_ops.esta_vacia()
                    and pila_ops.peek() != '('
                    and self.PRECEDENCIA.get(pila_ops.peek(), 0) >= self.PRECEDENCIA.get(op, 0)
                ):
                    salida.append({'categoria': 'operator', 'lexema': pila_ops.pop()})
                pila_ops.push(op)

        while not pila_ops.esta_vacia():
            salida.append({'categoria': 'operator', 'lexema': pila_ops.pop()})

        return salida

    def _evaluar_postfija(self, cola_postfija, linea):
        """Evalúa la cola postfija usando Pila de operandos."""
        pila_valores = Pila()

        for item in cola_postfija:
            cat = item['categoria']
            lexema = item['lexema']

            if cat == 'constant':
                pila_valores.push(self._obtener_valor_constante(lexema))
            elif cat == 'identifier':
                valor = self.tabla_simbolos.obtener_valor(lexema)
                if valor is None:
                    self.error_handler.agregar_error(
                        'Ejecución',
                        linea,
                        f"La variable '{lexema}' no ha sido inicializada antes de usarse."
                    )
                    return None
                pila_valores.push(valor)
            elif lexema == 'u-':
                pila_valores.push(-pila_valores.pop())
            else:
                derecho = pila_valores.pop()
                izquierdo = pila_valores.pop()

                if lexema == '+':
                    pila_valores.push(izquierdo + derecho)
                elif lexema == '-':
                    pila_valores.push(izquierdo - derecho)
                elif lexema == '*':
                    pila_valores.push(izquierdo * derecho)
                elif lexema == '/':
                    if derecho == 0:
                        self.error_handler.agregar_error(
                            'Ejecución',
                            linea,
                            "División entre cero detectada durante la ejecución."
                        )
                        return None
                    # División entera truncada cuando ambos operandos son int
                    if isinstance(izquierdo, int) and isinstance(derecho, int):
                        pila_valores.push(int(izquierdo / derecho))
                    else:
                        pila_valores.push(izquierdo / derecho)

        return pila_valores.pop()

    def _limpiar_cadena(self, texto_entre_comillas):
        return texto_entre_comillas[1:-1].replace('\\"', '"').replace('\\t', '\t').replace('\\n', '\n')

    def _formatear_print(self, texto_base, valor):
        for especificador in ('%d', '%f', '%c', '%s'):
            if especificador in texto_base:
                return texto_base.replace(especificador, str(valor), 1)
        return f"{texto_base}{valor}"

    def ejecutar(self, arbol_instrucciones):
        salidas_consola = []

        for instruccion in arbol_instrucciones:
            tipo_inst = instruccion['tipo_instruccion']
            linea = instruccion['linea']

            if tipo_inst == 'declaracion_simple':
                self.tabla_simbolos.asignar(instruccion['variable'], None)

            elif tipo_inst in ('declaracion_asignacion', 'reasignacion'):
                nombre_var = instruccion['variable']
                cola_postfija = self._infija_a_postfija(instruccion['expresion'])
                valor = self._evaluar_postfija(cola_postfija, linea)
                if valor is None and self.error_handler.tiene_errores():
                    return False, salidas_consola

                tipo_var = self.tabla_simbolos.obtener_tipo(nombre_var)
                if tipo_var == 'int':
                    valor = int(valor)
                elif tipo_var == 'float':
                    valor = float(valor)

                self.tabla_simbolos.asignar(nombre_var, valor)

            elif tipo_inst == 'llamada_simple':
                salidas_consola.append(self._limpiar_cadena(instruccion['arg1']).rstrip('\n'))

            elif tipo_inst == 'llamada_con_arg':
                texto_base = self._limpiar_cadena(instruccion['arg1'])
                arg2 = instruccion['arg2']
                if instruccion['categoria_arg2'] == 'identifier':
                    valor_arg2 = self.tabla_simbolos.obtener_valor(arg2)
                    if valor_arg2 is None:
                        return self._error(linea, f"La variable '{arg2}' no tiene un valor asignado para imprimir.")
                else:
                    valor_arg2 = self._obtener_valor_constante(arg2)

                salidas_consola.append(self._formatear_print(texto_base, valor_arg2).rstrip('\n'))

        return True, salidas_consola
