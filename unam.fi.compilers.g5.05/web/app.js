/*
 * Lógica de interfaz en JavaScript puro para el Intérprete (UNAM FI · Grupo 5 · Equipo 05).
 * Gestiona ejemplos precargados y archivos .txt, envía POST /api/ejecutar con el código
 * fuente y renderiza los cuatro paneles a partir de la respuesta JSON de server.py.
 */

const EJEMPLOS = {
  aritmetica: `// Prueba válida: declaraciones, operaciones aritméticas, reasignación y printf
int a = 10;
int b = 4;
int resultado = (a + b) * 2 - 3;
float promedio = (10.5 + 4.5) / 2.0;
char grupo = 'A';

resultado = resultado + 5;

printf("Resultado final: ", resultado);
printf("Promedio calculado: ", promedio);
print("Grupo asignado: ", grupo);`,

  prueba40: `// Prueba base del curso (49 tokens en total): declaraciones y llamadas printf/print
int a;
int x = 10;
int copia = x;
float promedio = 30.5;
char letra = 'A';

printf("This is an example");
printf("El valor de x es: ", x);
printf("El promedio final es: ", promedio);
print("Fin de la prueba con exito: ", letra);`,

  error_sintactico: `// Prueba de error sintáctico: falta ';' al final de la línea 3
int x = 10;
int y = 20
printf("Valor de x: ", x);`,

  error_semantico: `// Prueba de error semántico: incompatibilidad de tipos (float asignado a int)
int a = 10;
float b = 2.5;
int resultado = a + b;
printf("Resultado: ", resultado);`,

  error_ejecucion: `// Prueba de error de ejecución: división entre cero
int numerador = 50;
int divisor = 0;
int cociente = numerador / divisor;
printf("Cociente: ", cociente);`
};

const editor = document.getElementById('code-editor');
const lineNumbers = document.getElementById('line-numbers');
const exampleSelect = document.getElementById('example-select');
const fileInput = document.getElementById('file-input');
const runBtn = document.getElementById('run-btn');
const clearBtn = document.getElementById('clear-btn');

const totalTokensBadge = document.getElementById('total-tokens-badge');
const categorySummary = document.getElementById('category-summary');
const tokensTbody = document.getElementById('tokens-tbody');
const parserStatusBadge = document.getElementById('parser-status-badge');
const parserTree = document.getElementById('parser-tree');
const sdtStatusBadge = document.getElementById('sdt-status-badge');
const symbolsTbody = document.getElementById('symbols-tbody');
const executionStatusBadge = document.getElementById('execution-status-badge');
const consoleOutput = document.getElementById('console-output');
const errorPanel = document.getElementById('error-panel');

function escaparHtml(texto) {
  return String(texto)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function actualizarNumerosLinea(lineaError = null) {
  const totalLineas = Math.max(1, editor.value.split('\n').length);
  const fragmentos = [];
  for (let n = 1; n <= totalLineas; n++) {
    const clase = lineaError === n ? 'line-num error-line' : 'line-num';
    fragmentos.push(`<div class="${clase}">${n}</div>`);
  }
  lineNumbers.innerHTML = fragmentos.join('');
}

function actualizarIndicadorFase(elemento, estado, texto = null) {
  elemento.classList.remove('pending', 'ok', 'error');
  elemento.classList.add(estado);
  if (texto !== null) {
    elemento.textContent = texto;
  }
}

function actualizarBarraFases(fases, errores) {
  const faseConError = errores.length > 0 ? errores[0].fase : null;
  const mapa = [
    { id: 'phase-lexer', clave: 'lexer', nombre: 'Léxico' },
    { id: 'phase-parser', clave: 'parser', nombre: 'Sintáctico' },
    { id: 'phase-sdt', clave: 'sdt', nombre: 'Semántico' },
    { id: 'phase-ejecucion', clave: 'ejecucion', nombre: 'Ejecución' }
  ];

  for (const paso of mapa) {
    const pill = document.getElementById(paso.id);
    if (fases[paso.clave]) {
      actualizarIndicadorFase(pill, 'ok');
    } else if (faseConError === paso.nombre) {
      actualizarIndicadorFase(pill, 'error');
    } else {
      actualizarIndicadorFase(pill, 'pending');
    }
  }
}

function renderizarLexer(lexerData) {
  totalTokensBadge.textContent = `Total: ${lexerData.total_tokens}`;

  const categorias = ['keyword', 'identifier', 'operator', 'constant', 'punctuation', 'no_reconocido'];
  categorySummary.innerHTML = categorias
    .map((cat) => {
      const cantidad = (lexerData.por_categoria[cat] || []).length;
      return `<span class="cat-chip">${escaparHtml(cat)}: <strong>${cantidad}</strong></span>`;
    })
    .join('');

  if (!lexerData.lista_tokens.length) {
    tokensTbody.innerHTML = '<tr><td colspan="4" class="empty-cell">No se encontraron tokens.</td></tr>';
    return;
  }

  tokensTbody.innerHTML = lexerData.lista_tokens
    .map((tok, indice) => `
      <tr>
        <td>${indice + 1}</td>
        <td>${tok.linea}</td>
        <td>${escaparHtml(tok.lexema)}</td>
        <td><span class="badge-cat cat-${escaparHtml(tok.categoria)}">${escaparHtml(tok.categoria)}</span></td>
      </tr>
    `)
    .join('');
}

function describirInstruccion(nodo) {
  if (nodo.tipo_instruccion === 'declaracion_simple') {
    return `${nodo.tipo_dato} ${nodo.variable};`;
  }
  if (nodo.tipo_instruccion === 'declaracion_asignacion') {
    return `${nodo.tipo_dato} ${nodo.variable} = ${nodo.expresion_texto};`;
  }
  if (nodo.tipo_instruccion === 'reasignacion') {
    return `${nodo.variable} = ${nodo.expresion_texto};`;
  }
  if (nodo.tipo_instruccion === 'llamada_simple') {
    return `${nodo.funcion}(${nodo.arg1});`;
  }
  if (nodo.tipo_instruccion === 'llamada_con_arg') {
    return `${nodo.funcion}(${nodo.arg1}, ${nodo.arg2});`;
  }
  return JSON.stringify(nodo);
}

function renderizarParser(parserData, exitoParser, huboError) {
  if (exitoParser) {
    actualizarIndicadorFase(parserStatusBadge, 'ok', parserData.mensaje);
  } else if (huboError) {
    actualizarIndicadorFase(parserStatusBadge, 'error', parserData.mensaje);
  } else {
    actualizarIndicadorFase(parserStatusBadge, 'pending', 'Pendiente');
  }

  if (!parserData.arbol_instrucciones.length) {
    parserTree.innerHTML = '<p class="empty-msg">No se construyó el árbol de instrucciones debido a un error previo.</p>';
    return;
  }

  parserTree.innerHTML = parserData.arbol_instrucciones
    .map((nodo, idx) => `
      <div class="ast-node">
        <div class="ast-node-header">
          <span class="ast-type">#${idx + 1} · ${escaparHtml(nodo.tipo_instruccion)}</span>
          <span class="ast-line">Línea ${nodo.linea}</span>
        </div>
        <div class="ast-detail">${escaparHtml(describirInstruccion(nodo))}</div>
      </div>
    `)
    .join('');
}

function renderizarTablaSimbolos(sdtData, fases, errores) {
  const falloSdt = errores.some((e) => e.fase === 'Semántico');
  if (fases.sdt) {
    actualizarIndicadorFase(sdtStatusBadge, 'ok', sdtData.mensaje);
  } else if (falloSdt) {
    actualizarIndicadorFase(sdtStatusBadge, 'error', sdtData.mensaje);
  } else {
    actualizarIndicadorFase(sdtStatusBadge, 'pending', 'Pendiente');
  }

  if (!sdtData.tabla_simbolos.length) {
    symbolsTbody.innerHTML = '<tr><td colspan="4" class="empty-cell">La tabla de símbolos está vacía.</td></tr>';
    return;
  }

  symbolsTbody.innerHTML = sdtData.tabla_simbolos
    .map((sim) => {
      const valorMostrado = sim.valor === null || sim.valor === undefined ? 'sin inicializar' : String(sim.valor);
      return `
        <tr>
          <td>${escaparHtml(sim.nombre)}</td>
          <td>${escaparHtml(sim.tipo)}</td>
          <td>${escaparHtml(valorMostrado)}</td>
          <td>${sim.linea}</td>
        </tr>
      `;
    })
    .join('');
}

function renderizarConsolaYErrores(data) {
  const falloEjecucion = data.errores.some((e) => e.fase === 'Ejecución');
  if (data.fases.ejecucion) {
    actualizarIndicadorFase(executionStatusBadge, 'ok', 'Ejecución completa');
  } else if (falloEjecucion) {
    actualizarIndicadorFase(executionStatusBadge, 'error', 'Error en ejecución');
  } else if (data.errores.length > 0) {
    actualizarIndicadorFase(executionStatusBadge, 'error', `Detenido en ${data.errores[0].fase}`);
  } else {
    actualizarIndicadorFase(executionStatusBadge, 'pending', 'Pendiente');
  }

  if (data.ejecucion.consola.length > 0) {
    consoleOutput.innerHTML = data.ejecucion.consola
      .map((linea) => `<div class="console-line">&gt; ${escaparHtml(linea)}</div>`)
      .join('');
  } else if (data.fases.ejecucion) {
    consoleOutput.innerHTML = '<span class="empty-msg">El programa finalizó sin llamadas a printf/print.</span>';
  } else {
    consoleOutput.innerHTML = '<span class="empty-msg">No se ejecutó el programa debido a errores anteriores.</span>';
  }

  if (data.errores.length > 0) {
    errorPanel.innerHTML = data.errores
      .map((err) => `
        <div class="error-card">
          <strong>[${escaparHtml(err.fase)}] · Línea ${err.linea}</strong>
          <span>${escaparHtml(err.mensaje)}</span>
        </div>
      `)
      .join('');
  } else {
    errorPanel.innerHTML = '<span class="ok-note">✓ Todas las fases completaron sin errores.</span>';
  }
}

async function ejecutarCodigoEnServidor() {
  const codigo = editor.value;
  runBtn.disabled = true;
  runBtn.textContent = 'Analizando...';

  try {
    const respuesta = await fetch('/api/ejecutar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ codigo })
    });

    if (!respuesta.ok) {
      throw new Error(`HTTP ${respuesta.status}`);
    }

    const data = await respuesta.json();
    const lineaError = data.errores.length > 0 ? data.errores[0].linea : null;

    actualizarNumerosLinea(lineaError);
    actualizarBarraFases(data.fases, data.errores);
    renderizarLexer(data.lexer);
    renderizarParser(data.parser, data.fases.parser, data.errores.length > 0);
    renderizarTablaSimbolos(data.sdt, data.fases, data.errores);
    renderizarConsolaYErrores(data);
  } catch (err) {
    errorPanel.innerHTML = `
      <div class="error-card">
        <strong>[Conexión] · Servidor no disponible</strong>
        <span>No se pudo conectar con /api/ejecutar (${escaparHtml(err.message)}). Verifica que server.py esté activo.</span>
      </div>
    `;
  } finally {
    runBtn.disabled = false;
    runBtn.textContent = '▶ Ejecutar';
  }
}

function limpiarTodo() {
  editor.value = '';
  exampleSelect.value = '';
  actualizarNumerosLinea();
  totalTokensBadge.textContent = 'Total: 0';
  categorySummary.innerHTML = '<span class="empty-msg">Ejecuta un programa para ver los tokens por categoría.</span>';
  tokensTbody.innerHTML = '<tr><td colspan="4" class="empty-cell">Sin tokens analizados todavía.</td></tr>';
  parserTree.innerHTML = '<p class="empty-msg">Aquí aparecerá cada instrucción validada por la gramática.</p>';
  symbolsTbody.innerHTML = '<tr><td colspan="4" class="empty-cell">Sin símbolos registrados todavía.</td></tr>';
  consoleOutput.innerHTML = '<span class="empty-msg">Esperando ejecución...</span>';
  errorPanel.innerHTML = '<span class="empty-msg">Sin errores reportados.</span>';

  ['phase-lexer', 'phase-parser', 'phase-sdt', 'phase-ejecucion'].forEach((id) => {
    actualizarIndicadorFase(document.getElementById(id), 'pending');
  });
  actualizarIndicadorFase(parserStatusBadge, 'pending', 'Pendiente');
  actualizarIndicadorFase(sdtStatusBadge, 'pending', 'Pendiente');
  actualizarIndicadorFase(executionStatusBadge, 'pending', 'Pendiente');
}

editor.addEventListener('input', () => actualizarNumerosLinea());
editor.addEventListener('scroll', () => { lineNumbers.scrollTop = editor.scrollTop; });
editor.addEventListener('keydown', (evento) => {
  if (evento.ctrlKey && evento.key === 'Enter') {
    evento.preventDefault();
    ejecutarCodigoEnServidor();
  }
});

exampleSelect.addEventListener('change', (evento) => {
  const clave = evento.target.value;
  if (clave && EJEMPLOS[clave]) {
    editor.value = EJEMPLOS[clave];
    actualizarNumerosLinea();
    ejecutarCodigoEnServidor();
  }
});

fileInput.addEventListener('change', (evento) => {
  const archivo = evento.target.files[0];
  if (!archivo) return;
  const lector = new FileReader();
  lector.onload = (e) => {
    editor.value = e.target.result;
    actualizarNumerosLinea();
    ejecutarCodigoEnServidor();
  };
  lector.readAsText(archivo, 'UTF-8');
  fileInput.value = '';
});

runBtn.addEventListener('click', ejecutarCodigoEnServidor);
clearBtn.addEventListener('click', limpiarTodo);

// Precarga el ejemplo aritmético al abrir la página
editor.value = EJEMPLOS.aritmetica;
exampleSelect.value = 'aritmetica';
actualizarNumerosLinea();
