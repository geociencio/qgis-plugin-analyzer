# Plan de Implementación: `docs validate` (Roadmap P0)

> **Estado**: ✅ implementado (v1.20.0, 2026-11-29) — fase 1; `--fix`/baseline/tipos en fase 2.
> **Alcance**: implementar el ítem **1.2 `docs validate`** de
> [CLI_COMMANDS_ROADMAP.md](../research/CLI_COMMANDS_ROADMAP.md), no el roadmap
> completo de comandos.
> **Meta**: validar estructura de docstrings (`Args`, `Returns`, `Raises`) contra
> la firma real y el cuerpo de cada función, con soporte Google/NumPy/Sphinx,
> salida humana/JSON y modo estricto para CI.
> **Origen**: el analyzer actual solo detecta presencia de docstring y estilo con
> una regex; no interpreta secciones.

## Diagnóstico actual

- `MetricsVisitor` comprueba presencia (`MISSING_DOCSTRING`) y estilo con regex
  ([metrics_visitor.py](../../src/analyzer/visitors/metrics_visitor.py)).
- No hay parser de secciones ni comparación con `node.args`/`return`/`raise`.
- No existía un parser/validador de docstrings; ahora vive en `src/analyzer/docstrings/`.
- El roadmap ya define la interfaz:
  ```bash
  qgis-analyzer docs validate [path]
  qgis-analyzer docs validate --style=google
  qgis-analyzer docs validate --strict
  qgis-analyzer docs validate --fix
  ```

## Referencias analizadas y qué adoptamos

| Herramienta | Qué tomamos como referencia | Qué no adoptamos |
|---|---|---|
| [pydoclint](https://github.com/jsh9/pydoclint) | Detección de estilo por indentación base, taxonomía de casos límite (`*args`, `@property`, `@overload`, `__init__`, `yield`, `assert`, stubs), baseline, `# noqa`, separación detectar/corregir | Dependencia de `docstring_parser_fork`/Click, sus 39 reglas completas, estructura monolítica, type hints verbatim en fase 1 |
| [Ruff DOC/D417](https://docs.astral.sh/ruff/rules/#pydoclint-doc) | `D417` y reglas `DOC` como baseline rápido y salida JSON ya disponible | Cobertura incompleta de Returns/Raises, Sphinx, tipos y atributos de clase |
| [Pylint `docparams`](https://pylint.readthedocs.io/en/latest/user_guide/checkers/extensions.html) | Códigos `missing-param-doc`, `missing-return-doc`, `missing-raises-doc`; comparación con firma y soporte de estilos | Añadir Pylint al runtime; es una dependencia pesada |
| [darglint](https://github.com/terrencepreilly/darglint) | Comparación Args/Returns/Raises con firma; casos de Google/NumPy/Sphinx | Proyecto original sin mantenimiento activo; no depender de él |
| [pydocstyle](https://www.pydocstyle.org/en/stable/error_codes.html) | PEP 257, `D417` para argumentos no documentados | No valida Returns/Raises; no es suficiente |
| [numpydoc.validate](https://numpydoc.readthedocs.io/en/stable/validation.html) | Validación estricta de secciones NumPy | Estilo científico único; no general para QGIS |
| [interrogate](https://interrogate.readthedocs.io/) / docstr-coverage | Porcentaje de cobertura de docstrings | No valida estructura |
| [docformatter](https://github.com/PyCQA/docformatter) / [format-docstring](https://github.com/jsh9/format-docstring) | Formato y sincronización de tipos/defaults | No son validadores; no meterlos en fase 1 |

**Decisión**: pydoclint es la referencia funcional principal; Ruff/Pylint/darglint sirven para contrastar códigos y casos; no se copia código ni se añaden dependencias. Si se reutiliza una idea o fragmento MIT, se deja atribución.

## Decisiones de diseño

1. **Validador puro, CLI delgada.** El parser/validador no hace I/O; el comando
   descubre archivos y presenta resultados.
2. **No tocar el scoring en la primera entrega.** `docs validate` será un comando
   independiente, no una regla nueva del catálogo ni parte de `project_context.json`.
   Así se evita alterar la calidad de proyectos existentes sin consenso.
3. **Integración mínima con `MetricsVisitor`.** Reutilizar el parser para
   `detected_docstring_styles` y dejar la validación estructural fuera del visitor
   hasta una fase posterior.
4. **Fase 1 sin `--fix`.** pydoclint tampoco corrige; recomienda
   `format-docstring` como herramienta separada. El auto-fix se difiere a fase 2/3
   para no mezclar validación con reescritura de docstrings.
5. **Comando nuevo `1.20.0` (minor).** Es una funcionalidad nueva; no un patch.
6. **Cero dependencias nuevas en fase 1.** El parser es nativo; pydoclint puede
   ser backend opcional en fase 3, nunca obligatorio.
7. **Fase 1 acotada.** Args/Returns/Raises + estilos + JSON/strict. Tipos,
   atributos de clase, stubs, baseline y `# noqa` van a fase 2.

## Arquitectura propuesta

```text
src/analyzer/
├── docstrings/
│   ├── __init__.py
│   ├── docstring_models.py       # dataclasses puras
│   ├── docstring_parser.py       # Google / NumPy / Sphinx
│   └── docstring_validator.py    # AST + comparación con firma/cuerpo
├── docs_commands.py              # handler del comando (I/O, salida, exit code)
└── cli/commands/docs.py          # DocsCommand (argparse + dispatch)
```

### Modelos (`docstring_models.py`)

```python
@dataclass(frozen=True)
class DocstringSection:
    kind: str                 # args | returns | yields | raises | other
    entries: dict[str, str]   # nombre -> descripción/tipo
    line: int

@dataclass(frozen=True)
class DocstringDocument:
    style: str                # google | numpy | sphinx | unknown
    summary: str
    sections: list[DocstringSection]

@dataclass(frozen=True)
class DocstringFinding:
    file: str
    line: int
    symbol: str
    code: str                 # DOCSTRING_*
    severity: str             # error | warning
    message: str
    section: str | None = None
    expected: str | None = None
    found: str | None = None
```

### Parser (`docstring_parser.py`)

API:

```python
def parse_docstring(doc: str, *, style: str = "auto") -> DocstringDocument: ...
def detect_style(doc: str) -> str: ...
```

Soporte:

| Estilo | Cabeceras / campos |
|---|---|
| Google | `Args:`, `Arguments:`, `Keyword Args:`, `Returns:`, `Yields:`, `Raises:`; entradas `name (type): desc` o `name: desc`. |
| NumPy | `Parameters`, `Returns`, `Yields`, `Raises` con subrayado `---`; entradas `name : type`. |
| Sphinx | `:param name:`, `:type name:`, `:returns:`, `:rtype:`, `:raises Type:`. |

Reglas del parser:

- `ast.get_docstring(node)` como entrada; no analizar el string crudo del fuente.
- Ignorar líneas de resumen, ejemplos, notas y bloques de código.
- Soportar nombres con `*args`/`**kwargs`, tipos compuestos y descripciones
  multilínea.
- `auto`: detectar el estilo por **indentación base**, como pydoclint; no usar
  una regex global. Si hay más de un estilo reconocible, devolver `unknown` y
  emitir `DOCSTRING_MIXED_STYLE` (warning).
- No ejecutar código ni importar el módulo analizado; solo AST y texto.
- Nunca lanzar excepción por un docstring malformado; devolver `unknown` con
  findings.

### Validador (`docstring_validator.py`)

API:

```python
def validate_function(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    *,
    file: str,
    style: str,
    include_private: bool = False,
) -> list[DocstringFinding]: ...
```

Comprobaciones:

| Código | Condición | Severidad |
|---|---|---|
| `DOCSTRING_MISSING` | Elemento público sin docstring | warning |
| `DOCSTRING_UNDOCUMENTED_PARAM` | Parámetro de firma no documentado en `Args` | error |
| `DOCSTRING_UNKNOWN_PARAM` | `Args` documenta un nombre inexistente | error |
| `DOCSTRING_MISSING_RETURN` | Hay `return <valor>`/`yield` y falta `Returns`/`Yields` | error |
| `DOCSTRING_MISSING_RAISES` | Hay `raise X` directo y falta `Raises` | warning |
| `DOCSTRING_UNKNOWN_RAISE` | `Raises` documenta una excepción que no se lanza | warning |
| `DOCSTRING_STYLE_MISMATCH` | `--style` no coincide con el detectado | warning |
| `DOCSTRING_MIXED_STYLE` | Mezcla Google/NumPy/Sphinx | warning |

Detalles de comparación:

- Parámetros: `posonlyargs`, `args` (excluyendo `self`/`cls`), `kwonlyargs`,
  `vararg`, `kwarg`.
- Retorno: exigir `Returns` solo si hay `return` con valor o `yield`; si la
  anotación es `-> None`, no exigirlo.
- `Raises`: recorrer `ast.Raise` del cuerpo; solo nombres directos
  (`raise ValueError(...)`) y `raise ValueError`; ignorar `raise` desnudo y
  expresiones dinámicas.
- `__init__`: validar si tiene docstring; comparar parámetros contra el
  docstring de la clase o del propio `__init__` (decisión: contra `__init__`).
- Funciones privadas (`_foo`): excluidas por defecto; `--include-private` las
  incluye.
- `@overload`: no validar cuerpos vacíos; validar solo la implementación final.
- Clases: validar docstring de clase y, si existe `__init__`, sus parámetros.

### Correspondencia orientativa con pydoclint

No se copian sus códigos; esta tabla sirve para testear comportamiento:

| Nuestro código | Equivalente pydoclint |
|---|---|
| `DOCSTRING_UNDOCUMENTED_PARAM` | `DOC101` / `DOC103` |
| `DOCSTRING_UNKNOWN_PARAM` | `DOC102` / `DOC103` |
| `DOCSTRING_MISSING_RETURN` | `DOC201` |
| `DOCSTRING_MISSING_RAISES` | `DOC501` |
| `DOCSTRING_UNKNOWN_RAISE` | `DOC502` / `DOC503` |
| `DOCSTRING_STYLE_MISMATCH` | `DOC003` |

## CLI

### Comando

`DocsCommand` se registra en `CLIApp._discover_commands()` y en
`cli/commands/__init__.py`.

```text
qgis-analyzer docs validate [path]
  --style {auto,google,numpy,sphinx}   default: auto
  --strict                             exit 1 si hay findings
  --json                               envelope machine-readable
  --include-private                    incluir funciones/métodos privados
  --exclude PATTERN                    mismo matcher que analyze
  --skip-short-docstrings              no validar docstrings solo-resumen
  --baseline FILE                      [fase 2] adoptar proyecto legacy
  --check-types                        [fase 2] contrastar tipos doc/firma
  --engine {native,pydoclint}          [fase 3] backend opcional
```

`configure_parser` añade un subparser `validate`; `execute` despacha a
`handle_docs_validate(args)` en `docs_commands.py`. No se añade lógica de
análisis al CLI.

### Configuración

La fase 2 añade configuración aditiva:

```toml
[tool.qgis-analyzer.profiles.default.rules.DOCSTRING]
style = "auto"                 # auto | google | numpy | sphinx
strict = false
skip_short_docstrings = false  # docs validate valida todo por defecto
check_types = false            # fase 2
ignore_codes = []
ignore_paths = []
baseline = ""                  # fase 2
```

En fase 1 solo se usan `style`, `strict`, `skip_short_docstrings` e
`ignore_codes`; el resto queda documentado pero inactivo.

### Exit codes

| Código | Significado |
|---|---|
| `0` | Sin findings, o findings en modo no estricto |
| `1` | Findings en `--strict` |
| `2` | Ruta inválida / error de uso (argparse) |

### Salida humana

```text
📄 Docstring validation — 12 files, 48 public functions

❌ src/plugin.py:42  Plugin.run  DOCSTRING_UNDOCUMENTED_PARAM
   Missing Args entry: layer
   Documented: value

⚠️ src/plugin.py:88  helper  DOCSTRING_MISSING_RAISES
   raise ValueError at line 91 not documented

Summary: 2 errors, 1 warning
```

### JSON (nuevo envelope, aditivo)

```json
{
  "schema": "qgis-analyzer-docs",
  "schema_version": 1,
  "command": "docs validate",
  "path": ".",
  "style": "google",
  "strict": true,
  "summary": {
    "files": 12,
    "public_items": 48,
    "errors": 2,
    "warnings": 1,
    "by_code": {"DOCSTRING_UNDOCUMENTED_PARAM": 2}
  },
  "findings": [
    {
      "file": "src/plugin.py",
      "line": 42,
      "symbol": "Plugin.run",
      "code": "DOCSTRING_UNDOCUMENTED_PARAM",
      "severity": "error",
      "message": "Missing Args entry: layer",
      "section": "args",
      "expected": "layer",
      "found": null
    }
  ],
  "exit_code": 1
}
```

No se modifica `project_context.json` ni `schema_version`.

## Integración con `MetricsVisitor`

Fase 1 (incluida):

- Sustituir la regex privada `_check_docstring_style` por
  `detect_style()` del parser.
- Mantener `detected_docstring_styles` y `docstring_coverage` con el mismo
  contrato JSON.
- No emitir nuevos `ast_issues` ni cambiar el scoring.

Fase 2 (opcional, no en esta entrega):

- Añadir `DOCSTRING_STRUCTURE` al catálogo con `emit=false` por defecto.
- Añadir métricas `docstring_sections` al `research_metrics` (aditivas).
- Integrar findings en `--signals`-style opt-in.

## Fase 2 — paridad parcial con pydoclint

Se implementa después de estabilizar fase 1:

- `--check-types`: comparar tipos del docstring con anotaciones; por defecto
  **off** para evitar el ruido de `Optional[int]` vs `int | None`.
- `Yields` y `assert` como posibles `Raises`.
- `@property`, `@overload`, `__init__` y clase/constructor.
- `--baseline FILE` con `--generate-baseline` / auto-regeneración.
- `# noqa: DOCSTRING_*` inline.
- `--skip-short-docstrings` y `--include-private`.
- Códigos adicionales: `DOCSTRING_MISSING_YIELD`, `DOCSTRING_UNKNOWN_YIELD`,
  `DOCSTRING_ASSERT_RAISES`.
- Tests de regresión con los fixtures de pydoclint como referencia, sin
  importar pydoclint en CI.

## Fase 3 — backend opcional

Solo si se necesita cobertura total:

```bash
qgis-analyzer docs validate . --engine pydoclint
```

- `pydoclint` se instala como extra opcional `[docs]`, no como dependencia base.
- El comando nativo sigue siendo el default.
- El adaptador convierte la salida de pydoclint a nuestro envelope JSON.
- Se documenta que pierde el control de estilo/config de qgis-analyzer y que
  añade Click + `docstring_parser_fork`.

## `--fix` (fase 2/3, no en 1.20.0)

pydoclint no corrige docstrings; el ecosistema usa `format-docstring` para
sincronizar tipos/defaults. Por eso no incluimos `--fix` en la primera entrega.

Alcance seguro futuro:

- Normalizar `Arguments:` → `Args:` y `Return:` → `Returns:` en Google.
- Corregir indentación de entradas de `Args`/`Returns`/`Raises`.
- Añadir línea en blanco entre resumen y primera sección.
- No añadir parámetros, descripciones ni excepciones que no existan.
- Escribir solo si hay cambios; mostrar diff; `--dry-run`.
- Tests de round-trip: docstring válido y AST sin cambios.

Alternativa: documentar `format-docstring` como herramienta externa y no
implementar `--fix`.

## Tests

### Parser (`tests/test_docstring_parser.py`)

- Google con `Args`, `Returns`, `Raises`, tipos y multiline.
- NumPy con subrayados.
- Sphinx con `:param:`/`:returns:`/`:raises:`.
- Docstring vacío, solo resumen, secciones mal indentadas.
- Mezcla de estilos → `unknown` + finding.
- `*args`/`**kwargs`, parámetros con tipos compuestos.

### Validador (`tests/test_docstring_validator.py`)

- Firma/documentación exacta → sin findings.
- Parámetro no documentado / documentado inexistente.
- `return` con valor sin `Returns`; `-> None` sin `Returns` → OK.
- `yield` sin `Yields`.
- `raise ValueError` sin `Raises`; `raise` desnudo ignorado.
- `__init__`, métodos privados, `@overload`, `async def`.
- Estilo forzado incorrecto.

### CLI (`tests/test_docs_command.py`)

- `docs validate` con proyecto temporal limpio → exit 0.
- Proyecto con error + `--strict` → exit 1.
- `--json` → envelope válido y findings.
- `--style=google` y `--style=sphinx`.
- `--include-private`.
- `--exclude` respeta el matcher.
- `--skip-short-docstrings` (fase 1: flag; default valida todo).
- Fase 2: baseline, `# noqa`, `--check-types`; sin `--fix` en 1.20.0.

### Integración

- `MetricsVisitor` sigue detectando Google/NumPy con el parser.
- `project_context.json` no cambia de forma.
- `RULES.md` no cambia si no se añaden reglas.

### Oráculo de comportamiento

- Usar fixtures mínimos inspirados en pydoclint (no copiados) para comparar
  expectativas de Args/Returns/Raises.
- No añadir pydoclint como dependencia de tests; si se ejecuta localmente, es
  una comprobación opcional, no parte de CI.

## Secuencia de implementación

1. **Modelos + parser** (`docstring_models.py`, `docstring_parser.py`).
2. **Validador AST** (`docstring_validator.py`).
3. **Handler + CLI** (`docs_commands.py`, `cli/commands/docs.py`,
   registro en `CLIApp`/`commands/__init__.py`).
4. **Salida humana + JSON**.
5. **Integración con `MetricsVisitor`** (solo detección de estilo).
6. **Fase 2 opcional**: baseline, `noqa`, tipos, yields/assert, clases.
7. **Tests y documentación**:
   - README (`docs validate`).
   - `COMMANDS_GUIDE.md`.
   - CHANGELOG/release notes.
   - Roadmap: marcar 1.2.
8. **Calidad y release**:
   - `ruff`, `ruff format`, `mypy`, `pytest`, self-analysis.
   - Release **1.20.0** (minor).

## Criterios de aceptación

- [x] `qgis-analyzer docs validate .` funciona sin `--json`.
- [x] `qgis-analyzer docs validate . --style=google --strict` falla con exit 1
      ante un parámetro no documentado.
- [x] `--json` devuelve el envelope definido y no altera `project_context.json`.
- [x] Google, NumPy y Sphinx se parsean; un docstring malformado no lanza
      excepción.
- [x] `MetricsVisitor` usa el parser y mantiene `detected_docstring_styles`.
- [x] `--fix` no forma parte de 1.20.0; se documenta como fase 2/3.
- [x] Baseline/`noqa`/tipos quedan documentados como fase 2, no bloquean 1.20.0.
- [x] Tests nuevos y existentes en verde; cobertura ≥ 80 %.
- [x] `ruff`/`mypy`/self-analysis `--max-cc 15` en verde.
- [x] Ningún módulo nuevo supera 400 líneas ni CC 15.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Falsos positivos por decoradores, wrappers o `*args` | Default no estricto; `--strict` explícito; tests de casos dinámicos |
| Parser demasiado complejo | Separar parser y validador; límite 400 líneas/CC 15 |
| `--fix` destructivo | Diferido a fase 2/3; pydoclint tampoco corrige |
| Cambio de scoring | Fase 1 no toca scoring ni catálogo |
| Dependencia de pydoclint/Pylint | Fase 1 nativa; backend opcional solo en fase 3 |
| Tipos verbatim generan ruido | `--check-types` off por defecto; fase 2 |
| Diferencias Google/NumPy/Sphinx | `--style=auto` + códigos de estilo; documentar ejemplos |
| Confusión con `MISSING_DOCSTRING` | Códigos `DOCSTRING_*` independientes; no reutilizar la regla existente |

## Fuera de alcance

- Validar contenido semántico de las descripciones.
- Generar docstrings completos automáticamente.
- Integrar findings en el scoring o en `RULES.md` (fase 2).
- Implementar el resto de comandos del roadmap (`search`, `graph` avanzado,
  `serve`, etc.).
