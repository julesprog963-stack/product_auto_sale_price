from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


def validate_formula_values(records, type_field, value_field, label):
    for rec in records:
        ftype = rec[type_field]
        fval = rec[value_field] or 0.0
        if ftype == "percent" and fval < -100.0:
            raise ValidationError(
                _("%s: el porcentaje no puede ser menor a -100 %%.") % label
            )
        if ftype == "factor" and fval < 0.0:
            raise ValidationError(
                _("%s: el coeficiente no puede ser negativo.") % label
            )


class ProductCategory(models.Model):
    _inherit = "product.category"

    x_default_auto_price_enabled = fields.Boolean(
        string="Activar cálculo automático por defecto",
        help="Si está activo, los productos nuevos en esta categoría habilitan el cálculo automático.",
    )
    x_default_formula_type = fields.Selection(
        selection=[
            ("percent", "Porcentaje"),
            ("factor", "Coeficiente"),
            ("fixed", "Suma fija"),
        ],
        string="Tipo de fórmula por defecto",
        help="Configuración heredable para productos sin fórmula propia.",
    )
    x_default_formula_value = fields.Float(
        string="Valor de fórmula por defecto",
        digits="Product Price",
    )

    @api.constrains("x_default_formula_type", "x_default_formula_value")
    def _check_default_formula_values(self):
        validate_formula_values(
            self,
            "x_default_formula_type",
            "x_default_formula_value",
            _("Fórmula por defecto de categoría"),
        )

    def _get_inheriting_products(self):
        return self.env["product.template"].search(
            [
                ("categ_id", "in", self.ids),
                ("x_auto_price_enabled", "=", True),
                ("x_formula_type", "=", False),
            ]
        )

    def write(self, vals):
        res = super().write(vals)
        trigger_fields = {"x_default_formula_type", "x_default_formula_value"}
        if trigger_fields.intersection(vals):
            products = self._get_inheriting_products()
            if products:
                products._apply_auto_sale_price(force=False)
        return res

    def action_recompute_category_products(self):
        products = self._get_inheriting_products()
        updated = products._apply_auto_sale_price(force=True)
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Precios de categoría recalculados"),
                "message": _(
                    "%(updated)s producto(s) actualizados de %(total)s heredando la fórmula."
                )
                % {"updated": updated, "total": len(products)},
                "type": "success" if updated else "info",
                "sticky": False,
            },
        }
