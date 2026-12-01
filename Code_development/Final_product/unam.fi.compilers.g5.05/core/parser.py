"""
Analizador Sintáctico Top-Down LL(1) con gramática factorizada por la izquierda.
Recibe `lista_tokens` generada por el Lexer, valida declaraciones, reasignaciones,
llamadas `printf`/`print` y expresiones aritméticas, y devuelve `(exito, arbol_instrucciones)`.
"""


class Parser:
    """Recorre los tokens en orden y construye la lista de instrucciones válidas."""

    TIPOS_VALIDOS = ('int', 'float', 'char', 'void')
    FUNCIONES_PRINT = ('printf', 'print')
    OPERADORES_ARITMETICOS = ('+', '-', '*', '/')

    def __init__(self, error_handler):
        self.error_handler = error_handler

    def _registrar_error(self, linea, mensaje):
        self.error_handler.agregar_error('Sintáctico', linea, mensaje)

    def _token_expr(self, tok, unario=False):
        """Convierte un Token a diccionario plano para serializar el árbol en JSON."""
        return {
            'categoria': tok.categoria,
            'lexema': tok.lexema,
            'linea': tok.linea,
            'unario': unario
        }

    def _leer_expresion(self, lista_tokens, indice_inicio, linea_inicio):
        """Valida operandos, operadores (+ - * /) y paréntesis hasta el ';'."""
        total = len(lista_tokens)
        i = indice_inicio
        tokens_expresion = []
        balance_parentesis = 0
        esperando_operando = True
        linea_ultimo_token = linea_inicio

        while i < total:
            tok = lista_tokens[i]

            if tok.categoria == 'no_reconocido':
                self._registrar_error(tok.linea, f"Token no reconocido '{tok.lexema}' dentro de la expresión.")
                return False, i, [], ''

            if tok.lexema == ';':
                if not tokens_expresion:
                    self._registrar_error(tok.linea, "Se esperaba una expresión antes de ';'.")
                    return False, i, [], ''
                if esperando_operando:
                    self._registrar_error(linea_ultimo_token, "La expresión está incompleta antes de ';'.")
                    return False, i, [], ''
                if balance_parentesis != 0:
                    self._registrar_error(linea_ultimo_token, "Falta cerrar paréntesis ')' en la expresión.")
                    return False, i, [], ''

                i += 1
                expresion_texto = ' '.join(t['lexema'] for t in tokens_expresion)
                return True, i, tokens_expresion, expresion_texto

            if esperando_operando:
                if tok.lexema == '(':
                    balance_parentesis += 1
                    tokens_expresion.append(self._token_expr(tok))
                elif tok.lexema == '-' and (not tokens_expresion or tokens_expresion[-1]['lexema'] == '('):
                    # Signo negativo unario permitido solo al inicio o tras '('
                    tokens_expresion.append(self._token_expr(tok, unario=True))
                elif tok.categoria in ('constant', 'identifier'):
                    tokens_expresion.append(self._token_expr(tok))
                    esperando_operando = False
                else:
                    self._registrar_error(tok.linea, f"Se esperaba un operando o '(' y se encontró '{tok.lexema}'.")
                    return False, i, [], ''
            else:
                if tok.lexema == ')':
                    balance_parentesis -= 1
                    if balance_parentesis < 0:
                        self._registrar_error(tok.linea, "Paréntesis de cierre ')' sin apertura previa.")
                        return False, i, [], ''
                    tokens_expresion.append(self._token_expr(tok))
                elif tok.lexema in self.OPERADORES_ARITMETICOS:
                    tokens_expresion.append(self._token_expr(tok))
                    esperando_operando = True
                else:
                    if tok.linea > linea_ultimo_token and balance_parentesis == 0:
                        self._registrar_error(linea_ultimo_token, "Se esperaba ';' al final de la instrucción.")
                    else:
                        self._registrar_error(tok.linea, f"Expresión inválida: falta un operador o ';' antes de '{tok.lexema}'.")
                    return False, i, [], ''

            linea_ultimo_token = tok.linea
            i += 1

        self._registrar_error(linea_ultimo_token, "Se esperaba ';' al final de la instrucción.")
        return False, i, [], ''

    def _parsear_declaracion(self, lista_tokens, i):
        """Regla Decl -> type id ( ';' | '=' Expr ';' )."""
        total = len(lista_tokens)
        tipo_dato = lista_tokens[i].lexema
        linea_actual = lista_tokens[i].linea
        i += 1

        if i >= total or lista_tokens[i].categoria != 'identifier':
            linea_err = lista_tokens[i].linea if i < total else linea_actual
            self._registrar_error(linea_err, f"Se esperaba un nombre de variable después de '{tipo_dato}'.")
            return False, i, None

        nombre_var = lista_tokens[i].lexema
        linea_var = lista_tokens[i].linea
        i += 1

        if i >= total:
            self._registrar_error(linea_var, f"Se esperaba ';' o '=' después de la variable '{nombre_var}'.")
            return False, i, None

        if lista_tokens[i].lexema == ';':
            i += 1
            return True, i, {
                'tipo_instruccion': 'declaracion_simple',
                'tipo_dato': tipo_dato,
                'variable': nombre_var,
                'linea': linea_actual
            }

        if lista_tokens[i].lexema == '=':
            i += 1
            ok, i, tokens_expr, expr_texto = self._leer_expresion(lista_tokens, i, linea_var)
            if not ok:
                return False, i, None
            return True, i, {
                'tipo_instruccion': 'declaracion_asignacion',
                'tipo_dato': tipo_dato,
                'variable': nombre_var,
                'expresion': tokens_expr,
                'expresion_texto': expr_texto,
                'linea': linea_actual
            }

        linea_err = lista_tokens[i].linea
        if linea_err > linea_var:
            self._registrar_error(linea_var, "Se esperaba ';' al final de la instrucción.")
        else:
            self._registrar_error(
                linea_err,
                f"Se esperaba ';' o '=' después de '{nombre_var}', se encontró '{lista_tokens[i].lexema}'."
            )
        return False, i, None

    def _parsear_reasignacion(self, lista_tokens, i):
        """Regla Asig -> id '=' Expr ';'."""
        total = len(lista_tokens)
        nombre_var = lista_tokens[i].lexema
        linea_actual = lista_tokens[i].linea
        i += 1

        if i >= total or lista_tokens[i].lexema != '=':
            linea_err = lista_tokens[i].linea if i < total else linea_actual
            self._registrar_error(linea_err, f"Se esperaba '=' después del identificador '{nombre_var}'.")
            return False, i, None

        i += 1
        ok, i, tokens_expr, expr_texto = self._leer_expresion(lista_tokens, i, linea_actual)
        if not ok:
            return False, i, None

        return True, i, {
            'tipo_instruccion': 'reasignacion',
            'variable': nombre_var,
            'expresion': tokens_expr,
            'expresion_texto': expr_texto,
            'linea': linea_actual
        }

    def _parsear_llamada_print(self, lista_tokens, i):
        """Regla Call -> printf '(' arg1 ( ')' ';' | ',' arg2 ')' ';' )."""
        total = len(lista_tokens)
        funcion = lista_tokens[i].lexema
        linea_actual = lista_tokens[i].linea
        i += 1

        if i >= total or lista_tokens[i].lexema != '(':
            linea_err = lista_tokens[i].linea if i < total else linea_actual
            self._registrar_error(linea_err, f"Se esperaba '(' después de '{funcion}'.")
            return False, i, None
        i += 1

        if i >= total or lista_tokens[i].categoria not in ('constant', 'identifier'):
            linea_err = lista_tokens[i].linea if i < total else linea_actual
            self._registrar_error(linea_err, f"Se esperaba un argumento válido dentro de '{funcion}(...)'.")
            return False, i, None

        arg1 = lista_tokens[i].lexema
        cat_arg1 = lista_tokens[i].categoria
        linea_ultimo = lista_tokens[i].linea
        i += 1

        if i >= total:
            self._registrar_error(linea_ultimo, f"Se esperaba ')' o ',' en la llamada a '{funcion}'.")
            return False, i, None

        if lista_tokens[i].lexema == ')':
            linea_ultimo = lista_tokens[i].linea
            i += 1
            if i >= total or lista_tokens[i].lexema != ';':
                self._registrar_error(linea_ultimo, "Se esperaba ';' al final de la instrucción.")
                return False, i, None
            i += 1
            return True, i, {
                'tipo_instruccion': 'llamada_simple',
                'funcion': funcion,
                'arg1': arg1,
                'categoria_arg1': cat_arg1,
                'linea': linea_actual
            }

        if lista_tokens[i].lexema == ',':
            i += 1
            if i >= total or lista_tokens[i].categoria not in ('constant', 'identifier'):
                linea_err = lista_tokens[i].linea if i < total else linea_ultimo
                self._registrar_error(linea_err, f"Se esperaba un segundo argumento después de ',' en '{funcion}'.")
                return False, i, None

            arg2 = lista_tokens[i].lexema
            cat_arg2 = lista_tokens[i].categoria
            linea_ultimo = lista_tokens[i].linea
            i += 1

            if i >= total or lista_tokens[i].lexema != ')':
                linea_err = lista_tokens[i].linea if i < total else linea_ultimo
                self._registrar_error(linea_err, f"Se esperaba ')' para cerrar '{funcion}'.")
                return False, i, None
            linea_ultimo = lista_tokens[i].linea
            i += 1

            if i >= total or lista_tokens[i].lexema != ';':
                self._registrar_error(linea_ultimo, "Se esperaba ';' al final de la instrucción.")
                return False, i, None
            i += 1

            return True, i, {
                'tipo_instruccion': 'llamada_con_arg',
                'funcion': funcion,
                'arg1': arg1,
                'categoria_arg1': cat_arg1,
                'arg2': arg2,
                'categoria_arg2': cat_arg2,
                'linea': linea_actual
            }

        self._registrar_error(
            lista_tokens[i].linea,
            f"Se esperaba ')' o ',' en '{funcion}', se encontró '{lista_tokens[i].lexema}'."
        )
        return False, i, None

    def analizar(self, lista_tokens):
        if not lista_tokens:
            self._registrar_error(1, "No se encontraron instrucciones para analizar.")
            return False, []

        arbol_instrucciones = []
        i = 0
        total = len(lista_tokens)

        while i < total:
            token_actual = lista_tokens[i]

            if token_actual.categoria == 'no_reconocido':
                self._registrar_error(token_actual.linea, f"Símbolo no reconocido '{token_actual.lexema}'.")
                return False, []

            if token_actual.categoria == 'keyword' and token_actual.lexema in self.TIPOS_VALIDOS:
                ok, i, nodo = self._parsear_declaracion(lista_tokens, i)
            elif token_actual.categoria == 'identifier':
                ok, i, nodo = self._parsear_reasignacion(lista_tokens, i)
            elif token_actual.categoria == 'keyword' and token_actual.lexema in self.FUNCIONES_PRINT:
                ok, i, nodo = self._parsear_llamada_print(lista_tokens, i)
            else:
                self._registrar_error(token_actual.linea, f"Inicio de instrucción no válido: '{token_actual.lexema}'.")
                return False, []

            if not ok:
                return False, []

            arbol_instrucciones.append(nodo)

        return True, arbol_instrucciones
