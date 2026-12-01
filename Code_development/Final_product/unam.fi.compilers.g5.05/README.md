# Intérprete – Proyecto Final de Compiladores (UNAM FI · Grupo 5 · Equipo 05)

**Institución:** Universidad Nacional Autónoma de México (UNAM) — Facultad de Ingeniería  
**Asignatura:** Compiladores (Grupo 5)  
**Equipo:** 05  
**Paquete:** `unam.fi.compilers.g5.05`

Intérprete educativo desarrollado íntegramente con la librería estándar de Python y HTML/CSS/JavaScript puro, aplicando los conceptos teóricos vistos en clase sin utilizar herramientas externas de análisis ni librerías de tipo caja negra.

---

## 1. Descripción General del Intérprete

El sistema procesa un programa fuente a través de cuatro fases secuenciales conectadas mediante Tipos de Datos Abstractos (`Token`, `Pila`, `TablaSimbolos`, `ErrorHandler`):

1. **Análisis Léxico (`Lexer`):** escanea el código fuente con expresiones regulares manuales, ignora comentarios (`//` y `/* ... */`), clasifica cada lexema (`keyword`, `identifier`, `operator`, `constant`, `punctuation`, `no_reconocido`) y conserva su número de línea real.
2. **Análisis Sintáctico (`Parser` LL(1)):** recorre la lista de tokens validando una gramática factorizada por la izquierda y construye el árbol de instrucciones (`arbol_instrucciones`).
3. **Análisis Semántico (`AnalizadorSDT`):** recorre el árbol de instrucciones, construye la `TablaSimbolos` y verifica declaraciones previas, prohibición de variables `void`, argumentos válidos en `printf`/`print` y compatibilidad estricta de tipos.
4. **Ejecución (`Ejecutor`):** convierte expresiones aritméticas infijas a postfijas y las evalúa manualmente mediante una `Pila` (algoritmo *Shunting-Yard*), actualiza los valores en `TablaSimbolos`, detecta errores en tiempo de ejecución (división entre cero o variables sin inicializar) y genera la salida real de `printf`/`print`.

---

## 2. Estructura de Directorios y Archivos

```text
unam.fi.compilers.g5.05/
├── .gitignore
├── README.md
├── main_cli.py
├── server.py
├── core/
│   ├── __init__.py
│   ├── structures.py
│   ├── lexer.py
│   ├── parser.py
│   ├── sdt.py
│   ├── executor.py
│   └── interpreter.py
├── web/
│   ├── index.html
│   ├── styles.css
│   └── app.js
└── examples/
    ├── prueba_40_tokens.txt
    ├── ejemplo_aritmetica.txt
    ├── ejemplo_error_semantico.txt
    └── ejemplo_error_sintactico.txt
```

### Descripción de cada archivo

| Archivo | Función |
| :--- | :--- |
| `.gitignore` | Ignora `__pycache__/`, `*.pyc` y `*.pyo` dentro del paquete de entrega. |
| `README.md` | Documentación técnica, gramática y guía de ejecución del intérprete. |
| `main_cli.py` | Interfaz de respaldo en consola; permite ingresar código directo o leer un `.txt` de `examples/`. |
| `server.py` | Servidor HTTP nativo (`ThreadingHTTPServer` en `localhost:8000`) que sirve `web/` y expone `POST /api/ejecutar`. |
| `core/__init__.py` | Inicializa el paquete interno `core`. |
| `core/structures.py` | Define los TDAs `Token`, `Pila`, `TablaSimbolos` y `ErrorHandler`. |
| `core/lexer.py` | Implementa la clase `Lexer` con clasificación por regex y conteo exacto de líneas. |
| `core/parser.py` | Implementa la clase `Parser` LL(1) factorizado por la izquierda y validación de expresiones. |
| `core/sdt.py` | Implementa `deducir_tipo_constante` y la clase `AnalizadorSDT` para reglas semánticas. |
| `core/executor.py` | Implementa la clase `Ejecutor` con evaluación postfija mediante `Pila` y salida de `printf`/`print`. |
| `core/interpreter.py` | Orquesta las cuatro fases mediante `ejecutar_codigo(codigo_fuente)` y genera la respuesta JSON/dict. |
| `web/index.html` | Estructura HTML5 de la interfaz web con editor y cuatro paneles de inspección. |
| `web/styles.css` | Hoja de estilos CSS3 pura para el editor, barra de fases y tablas de resultados. |
| `web/app.js` | Lógica JavaScript vanilla para cargar archivos `.txt`, consultar `/api/ejecutar` y renderizar resultados. |
| `examples/prueba_40_tokens.txt` | Caso base del curso (49 tokens) con declaraciones simples, asignaciones e impresiones válidas. |
| `examples/ejemplo_aritmetica.txt` | Caso válido con expresiones aritméticas (`+`, `-`, `*`, `/`, paréntesis), reasignación y `printf`/`print`. |
| `examples/ejemplo_error_semantico.txt` | Caso sintácticamente válido con error semántico por incompatibilidad de tipos (`float` asignado a `int`). |
| `examples/ejemplo_error_sintactico.txt` | Caso con error sintáctico por omisión de `;`. |

---

## 3. Gramática e Instrucciones Soportadas

### Producciones principales (factorizadas por la izquierda)

```text
Programa  -> Sentencia Programa | ε
Sentencia -> Decl | Asig | Call

Decl      -> type id Decl'
Decl'     -> ; | = Expr ;
type      -> int | float | char | void

Asig      -> id = Expr ;

Call      -> printf ( Arg Call' | print ( Arg Call'
Call'     -> ) ; | , Arg ) ;
```

### Alcance del lenguaje

- **Declaraciones simples y con asignación:** `int`, `float`, `char` (y validación semántica que rechaza `void` en variables).
  ```c
  int a;
  float promedio = (10.5 + 4.5) / 2.0;
  char grupo = 'A';
  ```
- **Reasignación de variables existentes:**
  ```c
  a = (a + 5) * 2;
  ```
- **Expresiones aritméticas:** operadores `+`, `-`, `*`, `/`, signo unario `-` y paréntesis `(` `)`.
- **Impresión en consola:** `printf` y `print` con uno o dos argumentos (`printf("Texto");` o `printf("Valor: ", variable);`).
- **Comentarios ignorados:** de línea (`// ...`) y multilínea (`/* ... */`).

---

## 4. Instrucciones de Ejecución

### Opción A: Interfaz Web Local

1. Abrir una terminal dentro de la carpeta del paquete (o desde la raíz del repositorio):
   ```bash
   cd unam.fi.compilers.g5.05
   python server.py
   ```
2. Abrir en el navegador web:
   ```text
   http://localhost:8000
   ```
3. Escribir código en el editor, seleccionar un ejemplo precargado o cargar un `.txt` y presionar **Ejecutar** (`Ctrl + Enter`).

### Opción B: Versión de Consola (CLI)

```bash
cd unam.fi.compilers.g5.05
python main_cli.py
```

Seleccionar `1` para escribir código en consola o `2` para indicar un archivo de `examples/` (por ejemplo `prueba_40_tokens.txt` o `ejemplo_aritmetica.txt`).
