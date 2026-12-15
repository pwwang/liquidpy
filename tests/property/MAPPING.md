# Property-test mapping for liquidpy

- Repo: liquidpy
- Branch: property-tests
- Base: origin/master
- Command: `/home/pwwang/github/liquidpy/.venv/bin/python -m pytest tests/property -p no:cacheprovider -o addopts="" -q`
- Test count: 30 invariant tests (44 collected pytest cases including parametrized variants)

## Tests

### `tests/property/test_property_fixes.py::test_sandboxed_env_overlay`

- Invariant: When a Jinja environment is supplied, sandboxed=True still yields a SandboxedEnvironment that blocks unsafe attribute access while preserving parent globals, and from_env() accepts the same option.
- Primary fix: `e89c147bff91242278da993936eddaa8e6671dd8`
- Pre-fix buggy behaviour the test should expose: When env= was passed, Liquid constructed a fresh Environment and silently ignored sandboxed=True; from_env had no sandboxed parameter, so untrusted templates rendered unsandboxed.
- Related commits:
  - `e89c147bff91242278da993936eddaa8e6671dd8` fix: honour sandboxed with env, clamp truncate, and late-bind hot filters (#65)

### `tests/property/test_property_fixes.py::test_truncate_clamps_prefix`

- Invariant: Truncating a string to a length shorter than the ellipsis never emits a negated slice suffix; the result is base[:max(0, length - len(ellipsis))] + ellipsis, or base when it fits.
- Primary fix: `e89c147bff91242278da993936eddaa8e6671dd8`
- Pre-fix buggy behaviour the test should expose: When length was shorter than the ellipsis, truncate passed a negative stop to Python slicing, which is read from the end of the string and produced extra characters.
- Related commits:
  - `e89c147bff91242278da993936eddaa8e6671dd8` fix: honour sandboxed with env, clamp truncate, and late-bind hot filters (#65)

### `tests/property/test_property_fixes.py::test_get_prop_nil_propagation`

- Invariant: Missing keys, out-of-range sequence indices, and non-string lookup keys in attr, map, and where resolve to nil instead of raising IndexError or TypeError.
- Primary fix: `e89c147bff91242278da993936eddaa8e6671dd8`
- Pre-fix buggy behaviour the test should expose: attr/map/where let IndexError escape for out-of-range indices and then TypeError escape from getattr() for non-string keys instead of returning nil.
- Related commits:
  - `e89c147bff91242278da993936eddaa8e6671dd8` fix: honour sandboxed with env, clamp truncate, and late-bind hot filters (#65)

### `tests/property/test_property_fixes.py::test_empty_drop_hash_contract`

- Invariant: EmptyDrop instances are mutually equal, share one hash, and remain usable as set members and dictionary keys while preserving their falsy equality contract.
- Primary fix: `e89c147bff91242278da993936eddaa8e6671dd8`
- Pre-fix buggy behaviour the test should expose: EmptyDrop defined __eq__ without __hash__, so hashing raised TypeError and instances could not be set members or dictionary keys.
- Related commits:
  - `e89c147bff91242278da993936eddaa8e6671dd8` fix: honour sandboxed with env, clamp truncate, and late-bind hot filters (#65)

### `tests/property/test_property_fixes.py::test_filter_manager_update_to_env_stability`

- Invariant: FilterManager.update_to_env mutates the environment filter mapping in place, honors overwrite, and a repeated call is a no-op that preserves already-present filters.
- Primary fix: `e89c147bff91242278da993936eddaa8e6671dd8`
- Pre-fix buggy behaviour the test should expose: update_to_env rebuilt the environment filter dict on each call and could overwrite existing environment filters when overwrite=False, breaking mapping identity.
- Related commits:
  - `e89c147bff91242278da993936eddaa8e6671dd8` fix: honour sandboxed with env, clamp truncate, and late-bind hot filters (#65)

### `tests/property/test_property_fixes.py::test_hot_filters_late_bind_swap_and_alias`

- Invariant: Late-bound hot filters resolve the module attribute at call time, aliases map/liquid_map share one wrapper, wrapping is idempotent, and module swaps are visible to compiled templates and revertible.
- Primary fix: `e89c147bff91242278da993936eddaa8e6671dd8`
- Pre-fix buggy behaviour the test should expose: Hot filters were registered by direct function reference and late_bind did not exist, so swapping module attributes never reached compiled templates and aliases were not shared wrappers.
- Related commits:
  - `e89c147bff91242278da993936eddaa8e6671dd8` fix: honour sandboxed with env, clamp truncate, and late-bind hot filters (#65)

### `tests/property/test_property_fixes.py::test_shopify_value_equality_and_contains`

- Invariant: Shopify comparisons distinguish booleans from numbers, normalize Undefined to nil, compare mappings and lists recursively, reject nil/bool in contains, and liquid_equal on plain mappings matches Liquid value equality.
- Primary fix: `9df94030b91237b04925b15a533235a2c316234f`
- Pre-fix buggy behaviour the test should expose: Shopify equality used Python == (treating booleans as numbers), did not normalize Undefined/nil or compare containers recursively, and contains accepted nil/bool operands.
- Related commits:
  - `9df94030b91237b04925b15a533235a2c316234f` fix: align Shopify mode with Golden Liquid semantics (#64)

### `tests/property/test_property_fixes.py::test_shopify_collection_filter_semantics`

- Invariant: Shopify map/where/reject/sort preserve input order, treat nil as a truthiness condition, partition rows consistently, and repeated sort is idempotent.
- Primary fix: `9df94030b91237b04925b15a533235a2c316234f`
- Pre-fix buggy behaviour the test should expose: Shopify collection filters mishandled nil/Undefined, mappings and string bases, used inconsistent truthiness, and did not preserve Liquid ordering semantics.
- Related commits:
  - `9df94030b91237b04925b15a533235a2c316234f` fix: align Shopify mode with Golden Liquid semantics (#64)

### `tests/property/test_property_fixes.py::test_shopify_numeric_filter_semantics`

- Invariant: Shopify round uses half-up decimal rounding with undefined/None mapped to zero, and divided_by uses integer division only for true integer divisors and float division otherwise.
- Primary fix: `9df94030b91237b04925b15a533235a2c316234f`
- Pre-fix buggy behaviour the test should expose: Shopify numeric filters used Python rounding instead of half-up decimal rounding, raised on undefined/None, and divided_by mishandled bool divisors.
- Related commits:
  - `9df94030b91237b04925b15a533235a2c316234f` fix: align Shopify mode with Golden Liquid semantics (#64)

### `tests/property/test_property_fixes.py::test_shopify_string_filter_semantics`

- Invariant: Shopify truncatewords clamps word length to at least one, lstrip/rstrip strip whitespace and treat missing values as empty strings, and truncation preserves the requested prefix.
- Primary fix: `9df94030b91237b04925b15a533235a2c316234f`
- Pre-fix buggy behaviour the test should expose: Shopify truncatewords allowed length 0 to produce a wrong result, and lstrip/rstrip failed on missing values; whitespace and ellipsis handling differed.
- Related commits:
  - `9df94030b91237b04925b15a533235a2c316234f` fix: align Shopify mode with Golden Liquid semantics (#64)

### `tests/property/test_property_fixes.py::test_shopify_hash_iteration`

- Invariant: Iterating a mapping in Shopify mode yields (key, value) pairs in insertion order so loops can read both pair[0] and pair[1].
- Primary fix: `9df94030b91237b04925b15a533235a2c316234f`
- Pre-fix buggy behaviour the test should expose: Shopify dict iteration yielded keys instead of (key, value) pairs, so pair[0]/pair[1] loops did not see values.
- Related commits:
  - `9df94030b91237b04925b15a533235a2c316234f` fix: align Shopify mode with Golden Liquid semantics (#64)

### `tests/property/test_property_fixes.py::test_indent_modifier_multiline[standard-]`

- Invariant: The {{* var }} indent modifier prefixes every line of a multiline value with the template's leading indentation (including none) in all modes.
- Primary fix: `396345391942f77581be1041f5866320d7c4c855`
- Pre-fix buggy behaviour the test should expose: The {{* var }} template with no leading indentation did not match the indentation regex and failed to parse; before the feature the modifier was unavailable in all modes.
- Related commits:
  - `757b9bc7863d2ba7d149c2a79baf32406d009320` 0.8.1 (#54)
  - `396345391942f77581be1041f5866320d7c4c855` fix: fix for "{{*" when there is no leading white spaces

### `tests/property/test_property_fixes.py::test_liquid_env_argument_overlay[{{-}}]`

- Invariant: Liquid(template, env=env) overlays a parent Jinja environment so its delimiters, globals, and filters are honored without changing the parent environment class.
- Primary fix: `eabc153c846ca39e94a48966ac05071d62df2206`
- Pre-fix buggy behaviour the test should expose: When env= was supplied, Liquid ignored it and created a new Environment, losing the parent's custom delimiters, globals, and filters.
- Related commits:
  - `eabc153c846ca39e94a48966ac05071d62df2206` Dev (#53)

### `tests/property/test_property_fixes.py::test_filter_colon_state_reset`

- Invariant: Filter-colon parser state resets at the end of every expression, so colon filters, text literals, and dict/list literals in separate expressions compose without cross-talk.
- Primary fix: `c0e398deec9dc9afd156c2717daa806357a57d38`
- Pre-fix buggy behaviour the test should expose: A filter expression without a colon left the parser flag expecting a colon, so a later dict/list literal colon was rewritten into a filter paren and misparsed.
- Related commits:
  - `c0e398deec9dc9afd156c2717daa806357a57d38` 0.7.6 (#51)

### `tests/property/test_property_fixes.py::test_wild_call_filter`

- Invariant: The wild-mode call filter is equivalent to invoking the supplied callable with positional arguments, and no-argument callables work unchanged.
- Primary fix: `74ab6be554f2d5a8ced4305280a9d3b26bef0185`
- Pre-fix buggy behaviour the test should expose: The wild-mode call filter was absent, so using call raised an unknown filter error.
- Related commits:
  - `74ab6be554f2d5a8ced4305280a9d3b26bef0185` 🔖 0.7.5 (#49)

### `tests/property/test_property_fixes.py::test_default_filter_none`

- Invariant: The default filter returns its fallback exactly when the input is None or an empty string, preserving all other values.
- Primary fix: `9ac12aaf1c088a4751ddca8075ca12e0302029b7`
- Pre-fix buggy behaviour the test should expose: The default filter passed None into Jinja's default filter without the Liquid None branch, returning None instead of the fallback.
- Related commits:
  - `9ac12aaf1c088a4751ddca8075ca12e0302029b7` 0.7.3 (#43)

### `tests/property/test_property_fixes.py::test_attr_filter_dict_equivalence`

- Invariant: The attr filter gives identical results for dict-key and attribute access on objects, and returns nil for absent keys or attributes.
- Primary fix: `9ac12aaf1c088a4751ddca8075ca12e0302029b7`
- Pre-fix buggy behaviour the test should expose: attr only used attribute access, so dict keys were not found and missing attributes/keys could raise instead of returning nil.
- Related commits:
  - `9ac12aaf1c088a4751ddca8075ca12e0302029b7` 0.7.3 (#43)

### `tests/property/test_property_fixes.py::test_wild_liquid_map_alias`

- Invariant: In wild mode liquid_map maps mapping properties while the plain map filter remains Python's builtin map over a callable, matching standard-mode map results for property extraction.
- Primary fix: `9ac12aaf1c088a4751ddca8075ca12e0302029b7`
- Pre-fix buggy behaviour the test should expose: In wild mode the standard map filter was shadowed by Python's builtin map, so property mapping via map failed and liquid_map was not consistently available.
- Related commits:
  - `9ac12aaf1c088a4751ddca8075ca12e0302029b7` 0.7.3 (#43)

### `tests/property/test_property_fixes.py::test_typecasting_filters_and_globals`

- Invariant: The int/float/str/bool filters and globals agree with each other and with Python's corresponding conversions across scalar inputs.
- Primary fix: `6c3705f7a4c06d29f392d8e18f49bab0718e6de1`
- Pre-fix buggy behaviour the test should expose: int/float/str/bool were not installed as both filters and globals across all modes, so some calls were undefined.
- Related commits:
  - `6c3705f7a4c06d29f392d8e18f49bab0718e6de1` 0.7.2 (#41)

### `tests/property/test_property_fixes.py::test_jekyll_filter_invariants`

- Invariant: Jekyll's array_to_sentence_string follows the one/two/many join grammar with the chosen connector, and jsonify round-trips JSON-serializable values through json.loads.
- Primary fix: `6c3705f7a4c06d29f392d8e18f49bab0718e6de1`
- Pre-fix buggy behaviour the test should expose: The jekyll filters array_to_sentence_string and jsonify did not exist yet, causing unknown-filter failures.
- Related commits:
  - `6c3705f7a4c06d29f392d8e18f49bab0718e6de1` 0.7.2 (#41)

### `tests/property/test_property_fixes.py::test_template_pathlib_and_absolute`

- Invariant: Template files supplied as pathlib.Path or as absolute path strings resolve and render identically via the loader's search paths.
- Primary fix: `39177297210c2bf5496278f826d0ce124d6db69d`
- Pre-fix buggy behaviour the test should expose: Liquid failed to accept pathlib.Path or absolute template file paths, raising type or path-lookup errors instead of rendering.
- Related commits:
  - `39177297210c2bf5496278f826d0ce124d6db69d` 0.7.1 (#39)

### `tests/property/test_property_fixes.py::test_date_arithmetic`

- Invariant: Arithmetic on the DateTime object returned by the date filter equals integer arithmetic on the formatted timestamp using the same strftime format.
- Primary fix: `39177297210c2bf5496278f826d0ce124d6db69d`
- Pre-fix buggy behaviour the test should expose: The date filter's DateTime object lacked + and - support, so applying plus/minus to a formatted date failed instead of doing integer arithmetic.
- Related commits:
  - `39177297210c2bf5496278f826d0ce124d6db69d` 0.7.1 (#39)

### `tests/property/test_property_fixes.py::test_wild_filters_as_globals`

- Invariant: With filters_as_globals=True, every unary standard filter is callable as a global with the same result as its pipe form, and filters still work when filters_as_globals=False.
- Primary fix: `39177297210c2bf5496278f826d0ce124d6db69d`
- Pre-fix buggy behaviour the test should expose: Wild mode did not expose standard filters as globals controlled by filters_as_globals, so calling a filter name as a function was undefined.
- Related commits:
  - `39177297210c2bf5496278f826d0ce124d6db69d` 0.7.1 (#39)

### `tests/property/test_property_fixes.py::test_standard_syntax_compatibility`

- Invariant: Standard mode translates .size, contains, forloop, and (a..b) ranges into Jinja constructs with the same results as len, membership, loop indices, and inclusive integer ranges.
- Primary fix: `2a2ded522b7f1fb1fd8bd16f777c660adc445313`
- Pre-fix buggy behaviour the test should expose: Before the Jinja rewrite, standard liquid syntax such as .size, contains, forloop, and (a..b) was not translated to Jinja semantics and failed or rendered differently.
- Related commits:
  - `2a2ded522b7f1fb1fd8bd16f777c660adc445313` Make it compatible with standard liquid (#28)

### `tests/property/test_property_fixes.py::test_cycle_tag_sequence`

- Invariant: The cycle tag emits its argument values periodically by iteration index.
- Primary fix: `7087f2b5cb4a4617f1f697aa6135202e6a45428a`
- Pre-fix buggy behaviour the test should expose: The cycle tag was not implemented, so cycle raised an unknown tag error.
- Related commits:
  - `7087f2b5cb4a4617f1f697aa6135202e6a45428a` Implement cycle #5

### `tests/property/test_property_fixes.py::test_nested_forloop_counters`

- Invariant: Nested for loops keep an independent forloop.index for the inner loop and restore the outer loop's index after the inner loop ends.
- Primary fix: `100097a03b84e57d220478cff04691bed7d0b131`
- Pre-fix buggy behaviour the test should expose: Nested for loops confused the shared forloop counter, so inner iterations corrupted or reported wrong outer/inner indices.
- Related commits:
  - `100097a03b84e57d220478cff04691bed7d0b131` Fix forloop in nested for #7 and compiled source not showing when called in python console.

### `tests/property/test_property_fixes.py::test_unicode_template_roundtrip`

- Invariant: Templates containing unicode literal text and unicode variables from string input render exactly as their source concatenation, without parsing or cursor offset corruption.
- Primary fix: `b75060f9c167431ba78f5e0284e2a232bca64690`
- Pre-fix buggy behaviour the test should expose: Unicode characters in template text caused stream read(1)/length arithmetic errors, yielding parse errors or mangled output for unicode templates.
- Related commits:
  - `a9c04f8ad401fbec437cd2a9fb7fae10833be341` Fix unicode in template causing wrong length of read(1)
  - `b75060f9c167431ba78f5e0284e2a232bca64690` Fix parsing errors when unicode in a template loaded from text

### `tests/property/test_property_fixes.py::test_multiline_template_syntax`

- Invariant: Template expressions and tags can span multiple lines with the same rendered result as their single-line equivalents.
- Primary fix: `fc99b2f505c7a11b1662fbcf5647f2b26ed2d720`
- Pre-fix buggy behaviour the test should expose: The pre-rewrite parser did not support expressions and tags split across multiple lines, so multiline templates failed to parse.
- Related commits:
  - `fc99b2f505c7a11b1662fbcf5647f2b26ed2d720` Rewrote project with major changes: multiple-line support #1; support forloop object #2; remove & modifier; compond tags

### `tests/property/test_property_fixes.py::test_include_extends_render`

- Invariant: Jinja-style include and extends work inside standard mode templates loaded from a search path, concatenating included content and overriding parent blocks.
- Primary fix: `c9a5e6d6acb97b3b1be2614a5f3f6352193e3ee7`
- Pre-fix buggy behaviour the test should expose: Include and extends tags were not implemented, so templates using them failed with unknown tags.
- Related commits:
  - `c9a5e6d6acb97b3b1be2614a5f3f6352193e3ee7` Implement include/extends #4, #5

### `tests/property/test_property_fixes.py::test_extends_rerender_idempotent`

- Invariant: Rendering the same extends-derived Liquid template repeatedly is idempotent and yields the same result each time.
- Primary fix: `a9b3fc57f8f76914bb793b2509da5863eff3f148`
- Pre-fix buggy behaviour the test should expose: Re-rendering an extends-derived template failed because template state was mutated or reused incorrectly on the second render.
- Related commits:
  - `a9b3fc57f8f76914bb793b2509da5863eff3f148` Fix #29: extends re-rendering error.

## All fix commits

| sha | date | module | subject | test nodeid or reason |
|---|---|---|---|---|
| `dedafd837c0629eae64a67068082bf05e37a58a8` | 2026-12-01 | `liquid/__init__.py` | 0.10.2 (#66) | reason: release/version bump and changelog only - only modifies liquid/__init__.py __version__; no runtime behaviour change |
| `e89c147bff91242278da993936eddaa8e6671dd8` | 2026-12-01 | `liquid/filters/standard.py` | fix: honour sandboxed with env, clamp truncate, and late-bind hot filters (#65) | `tests/property/test_property_fixes.py::test_sandboxed_env_overlay` |
| `9df94030b91237b04925b15a533235a2c316234f` | 2026-11-19 | `liquid/filters/shopify.py` | fix: align Shopify mode with Golden Liquid semantics (#64) | `tests/property/test_property_fixes.py::test_shopify_value_equality_and_contains` |
| `3b3be0766a5d9f4491793e7b929d7ee2243ed99c` | 2026-08-10 | `-` | fix: update python-frontmatter dependency for Python 3.9 compatibility | reason: packaging/dependency metadata only (python-frontmatter pin for Python 3.9) - no runtime change |
| `805ab42de2eb0d08691132b0ec01f09f8bb96192` | 2026-04-15 | `liquid/liquid.py` | style: fix type annotation issues | reason: typing/lint/style only - no runtime change |
| `396345391942f77581be1041f5866320d7c4c855` | 2025-10-20 | `liquid/exts/ext.py` | fix: fix for "{{*" when there is no leading white spaces | `tests/property/test_property_fixes.py::test_indent_modifier_multiline[standard-]` |
| `de74992febbaddb8f7edebc0ca944e6d5c842b85` | 2025-03-07 | `-` | fix: update playground to use pyscript 2024.1.1 | reason: docs only (playground HTML/config) |
| `e3b1d80eecf698ce065040bf8512d2ef3258eb66` | 2025-01-15 | `-` | ci: fix jinja2 variable reference in codacy coverage reporter condition | reason: CI configuration only |
| `c69064a4bdd0e775f9b224978d89f0dc5670338f` | 2025-01-15 | `-` | ci: fix variable name formatting in pytest results upload step | reason: CI configuration only |
| `0d113ae892857f88e647e18dd488f2928f1392bd` | 2024-11-22 | `-` | style: fix code styles in tests | reason: tests only (code style in tests) |
| `757b9bc7863d2ba7d149c2a79baf32406d009320` | 2023-06-04 | `liquid/exts/ext.py` | 0.8.1 (#54) | `tests/property/test_property_fixes.py::test_indent_modifier_multiline[standard-]` |
| `5cd52107bcc70da5b211c261bd088d0a7d7437c3` | 2023-03-22 | `-` | 📝 Fix badges in README.md | reason: docs only |
| `eabc153c846ca39e94a48966ac05071d62df2206` | 2023-03-22 | `liquid/liquid.py` | Dev (#53) | `tests/property/test_property_fixes.py::test_liquid_env_argument_overlay[{{-}}]` |
| `c0e398deec9dc9afd156c2717daa806357a57d38` | 2022-10-27 | `liquid/exts/filter_colon.py` | 0.7.6 (#51) | `tests/property/test_property_fixes.py::test_filter_colon_state_reset` |
| `74ab6be554f2d5a8ced4305280a9d3b26bef0185` | 2022-05-23 | `liquid/filters/wild.py` | 🔖 0.7.5 (#49) | `tests/property/test_property_fixes.py::test_wild_call_filter` |
| `dafb358a986d7c0e7eea5665ddf15e90680384df` | 2022-05-03 | `liquid/__init__.py` | 0.7.4 (#48) | reason: release/version bump and tests/dependency pin only for #47 - no library runtime code change |
| `9ac12aaf1c088a4751ddca8075ca12e0302029b7` | 2021-12-06 | `liquid/filters/standard.py` | 0.7.3 (#43) | `tests/property/test_property_fixes.py::test_default_filter_none` |
| `6c3705f7a4c06d29f392d8e18f49bab0718e6de1` | 2021-10-19 | `liquid/filters/standard.py` | 0.7.2 (#41) | `tests/property/test_property_fixes.py::test_typecasting_filters_and_globals` |
| `39177297210c2bf5496278f826d0ce124d6db69d` | 2021-10-05 | `liquid/liquid.py` | 0.7.1 (#39) | `tests/property/test_property_fixes.py::test_template_pathlib_and_absolute` |
| `9cb54ca5d88e5902ffdc731448eade78dbd818c2` | 2021-08-28 | `-` | Fix build CI | reason: CI configuration only |
| `bf84d631a2ecab0c020ba883bf2a09042715f772` | 2020-12-05 | `liquid/python/tags/transformer.py` | Pump to 0.6.3 (#31) | reason: legacy python mode and old renderer removed in 2a2ded5 - no current runtime surface |
| `a9b3fc57f8f76914bb793b2509da5863eff3f148` | 2020-10-02 | `liquid/tags/tag_extends.py` | Fix #29: extends re-rendering error. | `tests/property/test_property_fixes.py::test_extends_rerender_idempotent` |
| `e1d071d8be28d948814bcccce0f516ac3a9d5bb3` | 2020-09-30 | `liquid/python/tags/transformer.py` | Fix emptydrop for variable segment in python mode | reason: legacy python mode removed in 2a2ded5 - no current runtime surface |
| `801aa1d5ffcb41bf4b06567b9ef9f8343fc84b66` | 2020-09-30 | `liquid/python/filters.py` | Fix use of LiquidPython; add getitem filter for python mode; | reason: legacy python mode removed in 2a2ded5 - no current runtime surface |
| `2a2ded522b7f1fb1fd8bd16f777c660adc445313` | 2020-09-27 | `liquid/liquid.py` | Make it compatible with standard liquid (#28) | `tests/property/test_property_fixes.py::test_standard_syntax_compatibility` |
| `f9581d6e168f096d17b41e93789016b21ea59413` | 2020-06-06 | `-` | Update docs to fix #21 | reason: docs only |
| `24f28ed81772bf5a5f0aaf3fbf9d8febb9265f98` | 2020-04-20 | `liquid/nodes.py` | Createtag (#20) | reason: legacy node registration/parser API removed in 2a2ded5 - no current runtime surface |
| `fb1b3244cf27acfa3988706c632d70f8ff72c260` | 2020-01-09 | `liquid/nodes.py` | Implement #13 (#14) | reason: legacy ternary modifier/parser removed in 2a2ded5 - no current runtime surface |
| `abaa5878bf55461e909328833954f35029c75ad9` | 2019-11-21 | `liquid/nodes.py` | Implement #11, pump to 0.3.0 (#12) | reason: legacy ternary/parser module removed in 2a2ded5 - no current runtime surface |
| `b75060f9c167431ba78f5e0284e2a232bca64690` | 2019-11-14 | `liquid/stream.py` | Fix parsing errors when unicode in a template loaded from text | `tests/property/test_property_fixes.py::test_unicode_template_roundtrip` |
| `4323fa6007861a1ef9a7c98ef846a27c441bf686` | 2019-11-08 | `-` | Fix #9 | reason: tests/fixtures only - no library runtime change |
| `a9c04f8ad401fbec437cd2a9fb7fae10833be341` | 2019-11-08 | `liquid/stream.py` | Fix unicode in template causing wrong length of read(1) | `tests/property/test_property_fixes.py::test_unicode_template_roundtrip` |
| `5f78daccf12872997c186630d229bb6bc64bc211` | 2019-10-31 | `liquid/stream.py` | Fix a bug in stream.until not returning the matching_candicates when next char is bracket or quote | reason: legacy stream parser removed in 2a2ded5 - no current runtime surface |
| `100097a03b84e57d220478cff04691bed7d0b131` | 2019-10-31 | `liquid/nodes.py` | Fix forloop in nested for #7 and compiled source not showing when called in python console. | `tests/property/test_property_fixes.py::test_nested_forloop_counters` |
| `818993d89296dca1027d8e2e0cc4b2baca8acfa1` | 2019-10-31 | `-` | Fix tests | reason: tests only - no library runtime change |
| `7087f2b5cb4a4617f1f697aa6135202e6a45428a` | 2019-10-31 | `liquid/nodes.py` | Implement cycle #5 | `tests/property/test_property_fixes.py::test_cycle_tag_sequence` |
| `c9a5e6d6acb97b3b1be2614a5f3f6352193e3ee7` | 2019-10-31 | `liquid/parser.py` | Implement include/extends #4, #5 | `tests/property/test_property_fixes.py::test_include_extends_render` |
| `5142d3ebd9e89b966833463fe14b94f5ac01520e` | 2019-10-28 | `liquid/nodes.py` | Fix styles | reason: typing/lint/style only - no runtime change |
| `fc99b2f505c7a11b1662fbcf5647f2b26ed2d720` | 2019-10-28 | `liquid/parser.py` | Rewrote project with major changes: multiple-line support #1; support forloop object #2; remove & modifier; compond tags | `tests/property/test_property_fixes.py::test_multiline_template_syntax` |
| `3322471a6319a127b8f0d77711778284aa2e482d` | 2018-12-31 | `liquid/__init__.py` | Fix a token parse bug; also print previous exceptions. | reason: legacy token parser/exception handling removed in 2a2ded5 - no current runtime surface |
| `0ef7adee430191fc5ca32857abf4f08b0a8a7b6c` | 2018-09-26 | `-` | Fix debug link in readme | reason: docs only |
| `5ea2ea01e049a0a56be755368ca50eb03b2aeeda` | 2018-09-18 | `liquid/builder.py` | Fix tests. | reason: legacy builder/exception architecture removed - no current runtime surface |
| `4dcef5da5e29c255d585c642a57c2663b4a99c09` | 2018-09-18 | `liquid/filters.py` | Fix tests. | reason: legacy filters module removed in 2a2ded5 and test-only fix - no current runtime surface |

## New bugs discovered

While writing these tests a bug in the current code was found and is documented with a minimal reproducer in `tests/property/NEW_BUGS.md`; library code was not patched here:

- `liquid_equal` fails on `ShopifyHash` mappings

## Pre-fix verification (parent run)

Each test's `pre_fix_commit` was checked out in a temporary git worktree, `tests/property/` was copied there, and the test was run with the repository venv (`PYTHONPATH=<worktree>`). "failed" = an assertion failed on pre-fix code; "errored" = collection/import error because a symbol or API used by the test did not exist yet at the pre-fix commit. Raw results: `tests/property/verification.json`.

| test nodeid | pre-fix commit | result at pre-fix | observed |
|---|---|---|---|
| `tests/property/test_property_fixes.py::test_sandboxed_env_overlay` | `51bfa2c595128952426a643ec917f2bccf65f263` | failed (assertion) at pre-fix | E   Falsifying example: test_sandboxed_env_overlay( |
| `tests/property/test_property_fixes.py::test_truncate_clamps_prefix` | `51bfa2c595128952426a643ec917f2bccf65f263` | failed (assertion) at pre-fix | E     + 00 |
| `tests/property/test_property_fixes.py::test_get_prop_nil_propagation` | `51bfa2c595128952426a643ec917f2bccf65f263` | failed (assertion) at pre-fix | E       keys=['_'],  # or any other generated value |
| `tests/property/test_property_fixes.py::test_empty_drop_hash_contract` | `51bfa2c595128952426a643ec917f2bccf65f263` | failed (assertion) at pre-fix | E   TypeError: unhashable type: 'EmptyDrop' |
| `tests/property/test_property_fixes.py::test_filter_manager_update_to_env_stability` | `51bfa2c595128952426a643ec917f2bccf65f263` | failed (assertion) at pre-fix | E   Falsifying example: test_filter_manager_update_to_env_stability( |
| `tests/property/test_property_fixes.py::test_hot_filters_late_bind_swap_and_alias` | `51bfa2c595128952426a643ec917f2bccf65f263` | failed (assertion) at pre-fix | E   Falsifying example: test_hot_filters_late_bind_swap_and_alias( |
| `tests/property/test_property_fixes.py::test_shopify_value_equality_and_contains` | `1bb120340eb1f8e3d042070783f80f0b217e31ad` | failed (assertion) at pre-fix | E       b=None,  # or any other generated value |
| `tests/property/test_property_fixes.py::test_shopify_collection_filter_semantics` | `1bb120340eb1f8e3d042070783f80f0b217e31ad` | failed (assertion) at pre-fix | 1 failed in 118.45s (0:01:58) |
| `tests/property/test_property_fixes.py::test_shopify_numeric_filter_semantics` | `1bb120340eb1f8e3d042070783f80f0b217e31ad` | failed (assertion) at pre-fix | E   Falsifying example: test_shopify_numeric_filter_semantics( |
| `tests/property/test_property_fixes.py::test_shopify_string_filter_semantics` | `1bb120340eb1f8e3d042070783f80f0b217e31ad` | failed (assertion) at pre-fix | E   Falsifying example: test_shopify_string_filter_semantics( |
| `tests/property/test_property_fixes.py::test_shopify_hash_iteration` | `1bb120340eb1f8e3d042070783f80f0b217e31ad` | failed (assertion) at pre-fix | E     ?    - |
| `tests/property/test_property_fixes.py::test_indent_modifier_multiline[standard-]` | `a3a101cc1128110d9828c85dcdd2f9d070c2ae98` | failed (assertion) at pre-fix | E   jinja2.exceptions.TemplateSyntaxError: unexpected '*' |
| `tests/property/test_property_fixes.py::test_liquid_env_argument_overlay[{{-}}]` | `c0e398deec9dc9afd156c2717daa806357a57d38` | failed (assertion) at pre-fix | E   jinja2.exceptions.TemplateAssertionError: No filter named 'envonly'. |
| `tests/property/test_property_fixes.py::test_filter_colon_state_reset` | `74ab6be554f2d5a8ced4305280a9d3b26bef0185` | failed (assertion) at pre-fix | E   Falsifying example: test_filter_colon_state_reset( |
| `tests/property/test_property_fixes.py::test_wild_call_filter` | `dafb358a986d7c0e7eea5665ddf15e90680384df` | failed (assertion) at pre-fix | E   Falsifying example: test_wild_call_filter( |
| `tests/property/test_property_fixes.py::test_default_filter_none` | `6c3705f7a4c06d29f392d8e18f49bab0718e6de1` | failed (assertion) at pre-fix | 1 failed in 4.53s |
| `tests/property/test_property_fixes.py::test_attr_filter_dict_equivalence` | `6c3705f7a4c06d29f392d8e18f49bab0718e6de1` | failed (assertion) at pre-fix | 1 failed in 12.29s |
| `tests/property/test_property_fixes.py::test_wild_liquid_map_alias` | `6c3705f7a4c06d29f392d8e18f49bab0718e6de1` | failed (assertion) at pre-fix | E   Falsifying example: test_wild_liquid_map_alias( |
| `tests/property/test_property_fixes.py::test_typecasting_filters_and_globals` | `39177297210c2bf5496278f826d0ce124d6db69d` | failed (assertion) at pre-fix | E   Falsifying example: test_typecasting_filters_and_globals( |
| `tests/property/test_property_fixes.py::test_jekyll_filter_invariants` | `39177297210c2bf5496278f826d0ce124d6db69d` | failed (assertion) at pre-fix | E   Falsifying example: test_jekyll_filter_invariants( |
| `tests/property/test_property_fixes.py::test_template_pathlib_and_absolute` | `56eee6c4cb1e0548655a8cb74d6424c1311740e0` | failed (assertion) at pre-fix | E   AttributeError: 'PosixPath' object has no attribute 'split' |
| `tests/property/test_property_fixes.py::test_date_arithmetic` | `56eee6c4cb1e0548655a8cb74d6424c1311740e0` | failed (assertion) at pre-fix | E   Falsifying example: test_date_arithmetic( |
| `tests/property/test_property_fixes.py::test_wild_filters_as_globals` | `56eee6c4cb1e0548655a8cb74d6424c1311740e0` | failed (assertion) at pre-fix | E   jinja2.exceptions.UndefinedError: 'downcase' is undefined |
| `tests/property/test_property_fixes.py::test_standard_syntax_compatibility` | `828d67d1d70de2fe6141fca161c3eb7af3478fd1` | errored at pre-fix | E   ModuleNotFoundError: No module named 'diot' |
| `tests/property/test_property_fixes.py::test_cycle_tag_sequence` | `c9a5e6d6acb97b3b1be2614a5f3f6352193e3ee7` | errored at pre-fix | E   ModuleNotFoundError: No module named 'liquid.filters.standard'; 'liquid.filters' is not a package |
| `tests/property/test_property_fixes.py::test_nested_forloop_counters` | `2035fddf7cbf1c9438210dcdc4dcee4be7740daf` | errored at pre-fix | E   ModuleNotFoundError: No module named 'liquid.filters.standard'; 'liquid.filters' is not a package |
| `tests/property/test_property_fixes.py::test_unicode_template_roundtrip` | `4bb5ba1ccb2f0feb58ed029889eb0e1d77b477a9` | errored at pre-fix | E   ModuleNotFoundError: No module named 'liquid.filters.standard'; 'liquid.filters' is not a package |
| `tests/property/test_property_fixes.py::test_multiline_template_syntax` | `2a2d673251dc31b62ff97bf1256368e1dd990f98` | errored at pre-fix | E   ModuleNotFoundError: No module named 'liquid.filters.standard'; 'liquid.filters' is not a package |
| `tests/property/test_property_fixes.py::test_include_extends_render` | `aa0e9afc411dfdf2d826d0355cb5c29d17709038` | errored at pre-fix | E   ModuleNotFoundError: No module named 'liquid.filters.standard'; 'liquid.filters' is not a package |
| `tests/property/test_property_fixes.py::test_extends_rerender_idempotent` | `b014b318ae48411f8c0af68e042eb56b83d3c7cb` | errored at pre-fix | E   ModuleNotFoundError: No module named 'diot' |

Summary: 30 mapped tests; errored: 7, failed (assertion): 23.
