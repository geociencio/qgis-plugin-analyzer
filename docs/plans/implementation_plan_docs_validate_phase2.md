# Plan de Implementación: `docs validate` — Fase 2

> **Estado**: ✅ implementado (v1.21.0, 2026-11-29). Type hints, yields/assert, baseline, noqa y config; `--fix` sigue en fase 3.
> **Base**: v1.20.0, fase 1 nativa ya publicada.
> **Implementación**: 364 tests; `--check-types` off por defecto; `--check-asserts` on;
> baseline JSON y `# noqa` operativos.
> **Alcance**: paridad funcional parcial con pydoclint para funciones:
> type hints, `Yields`, `assert`, propiedades, baseline, `# noqa` y configuración
> de perfil. No incluye `--fix`, atributos de clase ni stubs `.pyi`.
> **Versión objetivo**: **1.21.0** (minor; nuevas flags/config, JSON aditivo).

## Estado de partida

La fase 1 (v1.20.0) ya tiene:

- Parser Google/NumPy/Sphinx en [docstrings/parser.py](../../src/analyzer/docstrings/parser.py).
- Validación de `Args`, `Returns`/`Yields`, `Raises` y estilo en
  [docstrings/validator.py](../../src/analyzer/docstrings/validator.py).
- `docs validate` con `--style`, `--strict`, `--json`, `--include-private`,
  `--skip-short-docstrings`, `--exclude`.
- JSON `qgis-analyzer-docs` v1.
- 364 tests, 10 LOW de self-analysis.

Limitaciones conocidas de fase 1:

- No compara tipos del docstring con anotaciones.
- No separa `Yields` de `Returns` en el código de finding.
- Ignora `assert` como posible `Raises`.
- Un `@property` con `return` se marca erróneamente como `DOCSTRING_MISSING_RETURN`.
- No hay baseline, `# noqa` ni configuración `DOCSTRING`.
- El parser guarda entradas como `dict[str, str]`; no hay tipo estructurado.

## Objetivos de fase 2

1. **Tipos opcionales** (`--check-types`, default off).
2. **Yields explícito**: `DOCSTRING_MISSING_YIELD` y `DOCSTRING_UNKNOWN_YIELD`.
3. **Assert**: `DOCSTRING_ASSERT_RAISES`.
4. **Propiedades**: `@property`/`@setter` no exigen `Returns`; validar solo si
   tienen sección.
5. **Baseline**: `--baseline`, `--generate-baseline`,
   `--auto-regenerate-baseline` para adopción legacy.
6. **`# noqa`**: supresión inline por código.
7. **Configuración**: `[tool.qgis-analyzer.profiles.<p>.rules.DOCSTRING]`.
8. **JSON aditivo**: `summary.baseline_ignored`, `summary.noqa_ignored`.
9. **Compatibilidad**: no romper la salida de fase 1; `schema_version` sigue 1.

## Decisiones de diseño

| Decisión | Elección | Motivo |
|---|---|---|
| `--fix` | **Fase 3, no 1.21.0** | pydoclint no corrige; `format-docstring` es otra herramienta. No mezclar validación y reescritura. |
| Tipos | **Opt-in, normalizados** | Evitar el ruido `Optional[int]` vs `int | None` en código QGIS legacy. |
| Tipo de dato del parser | `DocstringEntry` | Necesitamos nombre, tipo y descripción por separado. |
| Baseline | **JSON estable sin líneas** | Las líneas cambian con frecuencia; usar `file + symbol + code + section + expected`. |
| Configuración | Perfil `DOCSTRING` | Sigue el patrón de otros comandos; CLI > perfil > defaults. |
| `property` | No exigir `Returns` | El valor de una property no es un retorno de función normal. |
| `assert` | Warning, no error | `assert` puede desaparecer con `-O`; no debe bloquear por defecto. |
| `__init__` | Mantener docstring propio | La fase 1 ya valida `__init__`; cambiar la convención sería breaking. |

## Cambios de modelo

### `docstrings/models.py`

Introducir:

```python
@dataclass(frozen=True)
class DocstringEntry:
    name: str
    type_hint: str | None = None
    description: str = ""

@dataclass(frozen=True)
class DocstringSection:
    kind: str
    entries: dict[str, DocstringEntry]
    line: int = 0
```

`DocstringSection.entries` cambia de `dict[str, str]` a
`dict[str, DocstringEntry]`; es API interna (no publicada en `analyzer.__init__`).
Actualizar parser, validador y tests de fase 1.

Añadir helpers:

```python
def section_entries(document, kind) -> dict[str, DocstringEntry]
```

## Parser

### Google

- `name (type): desc` → `DocstringEntry(name, type, desc)`.
- `name: desc` → tipo `None`.
- `Returns: type: desc` → entrada `return` con `type_hint`.
- `Yields: type: desc` → entrada `yield` con `type_hint`.
- `Raises: Exception: desc` → entrada por excepción.
- Continuaciones multilínea se añaden a `description`.

### NumPy

- `name : type` → entrada con tipo.
- `Returns`/`Yields`: primera línea de tipo, siguientes descripción.
- `Raises`: nombre de excepción y descripción.

### Sphinx

- `:param name:` + `:type name:` → entrada con tipo.
- `:type name:` puede aparecer antes o después de `:param`; resolver al final.
- `:returns:` + `:rtype:` → retorno con tipo.
- `:yield:` + `:ytype:` → yield con tipo.
- `:raises Exception:` → excepción.

### Compatibilidad

- `detect_style` se mantiene.
- `parse_docstring` mantiene su firma.
- Los tests de fase 1 se adaptan a `entry.description`/`entry.type_hint`.

## Validador

### Tipos (`--check-types`)

Nuevas comprobaciones:

| Código | Condición | Severidad |
|---|---|---|
| `DOCSTRING_ARG_TYPE_MISMATCH` | Tipo documentado ≠ anotación del parámetro | error |
| `DOCSTRING_RETURN_TYPE_MISMATCH` | Tipo documentado ≠ anotación de retorno | error |
| `DOCSTRING_MISSING_ARG_TYPE` | `--check-types` y falta tipo documentado | warning |
| `DOCSTRING_MISSING_RETURN_TYPE` | `--check-types` y falta tipo en Returns/Yields | warning |

Normalización:

- Quitar espacios y prefijos `typing.`.
- `Optional[T]` → `T | None`; `Union[A, B]` → `A | B`.
- `List[T]` → `list[T]`, `Dict[K, V]` → `dict[K, V]`.
- Comparar como texto normalizado; **no** resolver imports ni aliases.
- Si la anotación es un string (`from __future__ import annotations`), comparar
  el contenido normalizado.
- Si no se puede normalizar, no emitir mismatch; solo warning de tipo ausente.

### Yields

- `DOCSTRING_MISSING_YIELD` si hay `yield`/`yield from` y no existe `Yields`.
- `DOCSTRING_UNKNOWN_YIELD` si existe `Yields` y no hay yield.
- `DOCSTRING_MISSING_RETURN` queda solo para `return` con valor.
- `return None` explícito no exige `Returns` (comportamiento actual).

### Assert

- `DOCSTRING_ASSERT_RAISES` (warning) si hay `assert` y no se documenta
  `AssertionError` en `Raises`.
- `--check-asserts` default `true`; configurable.

### Propiedades

- Si el decorador exterior es `@property` (o `@cached_property`):
  - no exigir `Returns`;
  - si hay `Returns`, validar tipo opcionalmente;
  - los parámetros son solo `self`.
- `@setter`/`@deleter`: no exigir Returns; validar Args si hay docstring.

### `__init__` y clase

- Mantener el comportamiento de fase 1: se valida el docstring de `__init__`
  contra sus parámetros; el docstring de clase solo se comprueba como presencia.
- No añadir aún `allow_init_docstring` ni atributos de clase.

### `# noqa`

- Aceptar `# noqa: DOCSTRING_UNDOCUMENTED_PARAM` y listas separadas por comas.
- Ubicaciones:
  - línea de `def`/`class`;
  - línea de cierre del docstring (última línea del string).
- Implementación con `tokenize` sobre el fuente en `validate_file`; no usar regex
  sobre todo el archivo.
- Los findings suprimidos no aparecen en `findings`; se cuentan en
  `summary.noqa_ignored`.

## Baseline

Formato:

```json
{
  "schema": "qgis-analyzer-docs-baseline",
  "schema_version": 1,
  "entries": [
    {
      "file": "src/plugin.py",
      "symbol": "Plugin.run",
      "code": "DOCSTRING_UNDOCUMENTED_PARAM",
      "section": "args",
      "expected": "layer",
      "found": null
    }
  ]
}
```

- La clave de comparación **no incluye la línea**.
- `--generate-baseline` escribe todas las findings actuales.
- `--baseline FILE` filtra las que ya existen.
- `--auto-regenerate-baseline` (default true) elimina entradas corregidas.
- Si el baseline no existe o es inválido: error de uso (exit 2), no crash.
- `--strict` sigue fallando solo por findings **nuevos**.

## CLI y configuración

### Flags nuevas

```text
--check-types
--check-asserts / --no-check-asserts
--baseline FILE
--generate-baseline
--auto-regenerate-baseline / --no-auto-regenerate-baseline
--noqa / --no-noqa
--profile NAME
```

### Configuración

```toml
[tool.qgis-analyzer.profiles.default.rules.DOCSTRING]
style = "auto"
strict = false
skip_short_docstrings = false
include_private = false
check_types = false
check_asserts = true
ignore_codes = []
ignore_paths = []
baseline = ""
noqa = true
```

Precedencia: **CLI > perfil > defaults**. Cargar con
`load_profile_config(project_path, profile)` y leer `rules.DOCSTRING`.

### JSON

Añadir al envelope v1, sin romper campos:

```json
"summary": {
  "...": "...",
  "baseline_ignored": 3,
  "noqa_ignored": 1
}
```

No cambiar `schema_version`; los campos son aditivos.

## Tests

### Parser

- Google `name (type): desc`; NumPy `name : type`; Sphinx `:param` + `:type`.
- Returns/Yields con tipo.
- Continuaciones multilínea.
- Tipos ausentes.
- Compatibilidad con fixtures de fase 1.

### Validador

- `--check-types` off no emite tipos; on detecta mismatch.
- `Optional[int]` vs `int | None` → equivalente.
- `List[int]` vs `list[int]` → equivalente.
- Tipo ausente → warning, no error.
- `Yields` correcto/incorrecto.
- `assert` sin Raises → warning; con `AssertionError` → OK.
- `@property` con return no exige Returns.
- `@property` con Returns y tipo incorrecto → mismatch si `--check-types`.
- `# noqa` en def y en cierre de docstring.
- `--no-noqa` desactiva supresión.

### Baseline

- Generar baseline y reejecutar → 0 findings nuevos.
- Corregir una finding → `--auto-regenerate-baseline` la elimina.
- Añadir una finding nueva → falla en strict.
- Baseline inválido → exit 2.
- Cambio de línea sin cambio de finding → sigue suprimido.

### Config/CLI

- Perfil `DOCSTRING` aplica estilo/strict/check_types.
- CLI sobreescribe perfil.
- `--json` incluye `baseline_ignored`/`noqa_ignored`.
- `--profile` inexistente mantiene default (warning).

### Regresión

- 345 tests de fase 1 siguen verdes.
- `MetricsVisitor` sigue detectando estilos.
- `project_context.json` y `RULES.md` no cambian.

## Secuencia de implementación

1. **Modelo + parser**: `DocstringEntry`, tipos y adaptación de tests.
2. **Validador**: yields/assert/property y normalización de tipos.
3. **Noqa**: tokenize + conteo.
4. **Baseline**: modelo, generación, filtrado, auto-regeneración.
5. **Config/CLI**: flags y perfil.
6. **JSON aditivo** y documentación.
7. **Tests de regresión** y actualización del plan de fase 1.
8. **Calidad y release 1.21.0**.

## Criterios de aceptación

- [x] `--check-types` off no cambia la salida de v1.20.0.
- [x] `--check-types` compara tipos normalizados y no falla con
      `Optional[int]`/`int | None`.
- [x] `Yields` y `assert` tienen códigos y tests propios.
- [x] `@property` no genera falsos `DOCSTRING_MISSING_RETURN`.
- [x] Baseline suprime solo findings existentes y detecta nuevas en strict.
- [x] `# noqa: DOCSTRING_*` funciona en definición y cierre de docstring.
- [x] Configuración `DOCSTRING` con precedencia CLI > perfil > default.
- [x] JSON sigue en `schema_version: 1` y añade `baseline_ignored`/`noqa_ignored`.
- [x] 345+ tests verdes; cobertura ≥ 80 %; ruff/mypy/self-analysis verdes.
- [x] Ningún módulo nuevo supera 400 líneas ni CC 15.
- [x] No se modifica `project_context.json` ni `RULES.md`.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Comparación de tipos produce falsos positivos | Opt-in, normalización conservadora, no resolver imports |
| Baseline demasiado sensible a refactors | Clave sin línea; file + symbol + code + section + expected |
| `# noqa` mal implementado | Tokenize; tests en def y cierre de docstring |
| `@property` con docstring incompleto | No exigir Returns; validar solo si existe |
| Cambio de modelo rompe tests | Adaptar parser/validator/tests en el mismo commit |
| `--fix` se cuela en el alcance | Explícitamente fuera; fase 3/format-docstring |
| Aumento de ruido en QGIS legacy | `check_types=false` por defecto; baseline disponible |

## Fuera de alcance (fase 3)

- `--fix` y `format-docstring`.
- Atributos de clase (`DOC6xx`).
- Stubs `.pyi`.
- Backend opcional `pydoclint` (`--engine pydoclint`).
- Validación semántica de descripciones.
