# Product Automatic Sale Price (`17.0.2.0.0`)

Calcula automáticamente `list_price` en productos de Odoo 17 a partir del costo (`standard_price`) con fórmulas heredables dinámicamente desde la categoría.

## Mejoras en `17.0.2.0.0`
- **Herencia dinámica real:** al crear o cambiar de categoría, solo se activa `x_auto_price_enabled` si la categoría lo define por defecto; **no** se copian los campos de fórmula al producto, manteniendo `x_formula_source = 'category'` para que los cambios en la categoría propaguen automáticamente.
- **Sincronización de variantes:** actualiza el precio cuando cambia `standard_price` directamente en `product.product` (en productos de una variante).
- **Validaciones y seguridad:** impide coeficientes negativos y porcentajes menores a `-100 %`, evita precios negativos (`max(0.0, ...)`) y respeta el contexto `skip_auto_sale_price`.
- **Interfaz y acción masiva:** bloque a ancho completo en producto, badge de origen (*Categoría* / *Producto*), filtros de búsqueda, botones *Recalcular ahora* / *Recalcular productos* y notificación con conteo de registros actualizados.
- **Pruebas automatizadas:** suite `tests/test_auto_sale_price.py` (`7/7` pruebas OK en Odoo 17).

## Fórmulas
- **Porcentaje:** `costo * (1 + valor / 100)`
- **Coeficiente:** `costo * valor`
- **Suma fija:** `costo + valor`

## Licencia
LGPL-3 · JDA SOLUTIONS · https://julesprog963-stack.github.io/odoo-modulos-jda/#/modulo/product_auto_sale_price
