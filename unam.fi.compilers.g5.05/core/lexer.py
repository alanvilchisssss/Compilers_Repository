"""
Analizador Léxico (Lexer) basado en expresiones regulares manuales.
Recibe `codigo_fuente` como cadena de texto, ignora comentarios (`//` y `/* */`)
y devuelve `(tokens_encontrados, total_tokens, lista_tokens)` con su línea real.
"""

import re
from core.structures import Token


class Lexer:
    """Clasifica lexemas en cinco categorías válidas o como `no_reconocido`."""

    def __init__(self, error_handler):
        self.error_handler = error_handler
        self.tokens = {
            'keyword': [r'^(print|printf|int|float|char|void|if|else|while|for|return|break|continue|switch|case)$'],
            'identifier': [r'^[a-zA-Z_][a-zA-Z0-9_]*$'],
            'operator': [r'^(\+|\-|\*|\/|\%|\=\=|\!\=|\<\=|\>\=|\=|\<|\>|\&\&|\|\||\!)$'],
            'constant': [r'^\d+\.\d+$', r'^\d+$', r'^"(?:\\.|[^"\\])*"$', r"^'(?:\\.|[^'\\])*'$"],
            'punctuation': [r'^(\(|\)|\{|\}|\[|\]|\;|\,|\.|\:|\?)$']
        }

        # Orden estricto: patrones compuestos antes que los simples (ej. <= antes de <)
        self.patron_lexer = (
            r'//[^\n]*'
            r'|/\*[\s\S]*?\*/'
            r'|"(?:\\.|[^"\\])*"'
            r"|'(?:\\.|[^'\\])*'"
            r'|\d+\.\d+'
            r'|\d+'
            r'|[a-zA-Z_][a-zA-Z0-9_]*'
            r'|==|!=|<=|>='
            r'|\+|\-|\*|\/|\%|\=|\<|\>|\&\&|\|\||\!'
            r'|\(|\)|\{|\}|\[|\]|\;|\,|\.|\:|\?'
            r'|\S'
        )

    def _clasificar_lexema(self, lexema):
        for categoria in ('keyword', 'identifier', 'operator', 'constant', 'punctuation'):
            if re.match('|'.join(self.tokens[categoria]), lexema):
                return categoria
        return 'no_reconocido'

    def analizar(self, codigo_fuente):
        tokens_encontrados = {
            'keyword': [],
            'identifier': [],
            'operator': [],
            'constant': [],
            'punctuation': [],
            'no_reconocido': []
        }
        lista_tokens = []
        total_tokens = 0

        for coincidencia in re.finditer(self.patron_lexer, codigo_fuente):
            lexema = coincidencia.group(0)
            if lexema.startswith('//') or lexema.startswith('/*'):
                continue

            # Calculamos la línea exacta contando saltos previos al inicio del lexema
            numero_linea = codigo_fuente.count('\n', 0, coincidencia.start()) + 1
            categoria = self._clasificar_lexema(lexema)

            if categoria != 'no_reconocido':
                total_tokens += 1
            else:
                self.error_handler.agregar_error(
                    'Léxico',
                    numero_linea,
                    f"Símbolo o carácter no reconocido: '{lexema}'."
                )

            tokens_encontrados[categoria].append(lexema)
            lista_tokens.append(Token(categoria, lexema, numero_linea))

        return tokens_encontrados, total_tokens, lista_tokens
