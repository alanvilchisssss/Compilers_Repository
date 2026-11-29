"""
Orquestador principal de las cuatro fases del Intérprete.
Recibe `codigo_fuente` como cadena de texto, ejecuta Lexer -> Parser -> SDT -> Ejecutor
y devuelve un diccionario unificado con resultados, tabla de símbolos, salida y errores.
"""

from core.structures import ErrorHandler, TablaSimbolos
from core.lexer import Lexer
from core.parser import Parser
from core.sdt import AnalizadorSDT
from core.executor import Ejecutor


def ejecutar_codigo(codigo_fuente):
    """Ejecuta en secuencia las cuatro fases del intérprete sobre el código dado."""
    error_handler = ErrorHandler()
    tabla_simbolos = TablaSimbolos()

    # Fase 1: Análisis Léxico
    lexer = Lexer(error_handler)
    tokens_por_categoria, total_tokens, lista_tokens = lexer.analizar(codigo_fuente)

    resultado = {
        'exito': False,
        'fases': {
            'lexer': not error_handler.tiene_errores(),
            'parser': False,
            'sdt': False,
            'ejecucion': False
        },
        'lexer': {
            'total_tokens': total_tokens,
            'por_categoria': tokens_por_categoria,
            'lista_tokens': [tok.to_dict() for tok in lista_tokens]
        },
        'parser': {
            'mensaje': 'Parsing error...',
            'arbol_instrucciones': []
        },
        'sdt': {
            'mensaje': 'SDT error...',
            'tabla_simbolos': []
        },
        'ejecucion': {
            'consola': []
        },
        'errores': []
    }

    if error_handler.tiene_errores():
        resultado['errores'] = error_handler.obtener_errores()
        return resultado

    # Fase 2: Análisis Sintáctico LL(1)
    parser = Parser(error_handler)
    parsing_ok, arbol_instrucciones = parser.analizar(lista_tokens)
    if not parsing_ok:
        resultado['errores'] = error_handler.obtener_errores()
        return resultado

    resultado['fases']['parser'] = True
    resultado['parser']['mensaje'] = 'Parsing Success!'
    resultado['parser']['arbol_instrucciones'] = arbol_instrucciones

    # Fase 3: Análisis Semántico (SDT)
    sdt = AnalizadorSDT(tabla_simbolos, error_handler)
    sdt_ok = sdt.verificar(arbol_instrucciones)
    resultado['sdt']['tabla_simbolos'] = tabla_simbolos.to_list()
    if not sdt_ok:
        resultado['errores'] = error_handler.obtener_errores()
        return resultado

    resultado['fases']['sdt'] = True
    resultado['sdt']['mensaje'] = 'SDT Verified!'

    # Fase 4: Ejecución
    ejecutor = Ejecutor(tabla_simbolos, error_handler)
    ejecucion_ok, salidas_consola = ejecutor.ejecutar(arbol_instrucciones)
    resultado['sdt']['tabla_simbolos'] = tabla_simbolos.to_list()
    resultado['ejecucion']['consola'] = salidas_consola

    if not ejecucion_ok:
        resultado['errores'] = error_handler.obtener_errores()
        return resultado

    resultado['fases']['ejecucion'] = True
    resultado['exito'] = True
    return resultado
