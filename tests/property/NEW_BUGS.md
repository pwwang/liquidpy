# New bug found while writing property tests

## `liquid_equal` fails on `ShopifyHash` mappings

In Shopify mode `shopify_context()` converts mappings passed to `render()` into
`ShopifyHash`, whose `__iter__` yields `(key, value)` pairs (so template
`{% for pair in d %}` works). However `liquid_equal()` iterates mappings with
`for key in left` and then does `left[key]`, so comparing two context mappings
iterates `(key, value)` tuples as keys and raises.

Minimal reproducer:

```python
from liquid import Liquid

tpl = Liquid("{% if a == b %}yes{% else %}no{% endif %}", from_file=False, mode="shopify")
print(tpl.render(a={"k": 1}, b={"k": 1}))
```

Expected: `yes` (the two mappings are Liquid-equal).
Actual: `KeyError: ('k', 1)` (raised from `liquid/filters/shopify.py` in
`liquid_equal`, when `left[key]` is indexed with the `(key, value)` pair).
