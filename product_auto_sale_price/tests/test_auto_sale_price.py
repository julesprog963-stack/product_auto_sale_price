from odoo.exceptions import ValidationError
from odoo.tests import Form, TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestProductAutoSalePrice(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.category = cls.env["product.category"].create(
            {
                "name": "Auto Price Cat",
                "x_default_auto_price_enabled": True,
                "x_default_formula_type": "percent",
                "x_default_formula_value": 25.0,
            }
        )

    def test_01_product_percent_factor_fixed(self):
        p = self.env["product.template"].create(
            {
                "name": "Filtro Test",
                "standard_price": 100.0,
                "x_auto_price_enabled": True,
                "x_formula_type": "percent",
                "x_formula_value": 30.0,
            }
        )
        self.assertEqual(p.x_formula_source, "product")
        self.assertEqual(p.list_price, 130.0)

        p.write({"x_formula_type": "factor", "x_formula_value": 1.45})
        self.assertEqual(p.list_price, 145.0)

        p.write({"x_formula_type": "fixed", "x_formula_value": 17.5})
        self.assertEqual(p.list_price, 117.5)

    def test_02_dynamic_category_inheritance_create_and_update(self):
        # Do NOT copy formula fields: product must stay linked to category
        p_inherit = self.env["product.template"].create(
            {
                "name": "Producto Heredado",
                "categ_id": self.category.id,
                "standard_price": 200.0,
            }
        )
        p_override = self.env["product.template"].create(
            {
                "name": "Producto Propio",
                "categ_id": self.category.id,
                "standard_price": 200.0,
                "x_auto_price_enabled": True,
                "x_formula_type": "fixed",
                "x_formula_value": 50.0,
            }
        )
        self.assertTrue(p_inherit.x_auto_price_enabled)
        self.assertFalse(p_inherit.x_formula_type)
        self.assertEqual(p_inherit.x_formula_source, "category")
        self.assertEqual(p_inherit.list_price, 250.0)  # 200 * 1.25
        self.assertEqual(p_override.list_price, 250.0)  # 200 + 50

        # Updating category must recalculate p_inherit but leave p_override intact
        self.category.write(
            {"x_default_formula_type": "percent", "x_default_formula_value": 40.0}
        )
        self.assertEqual(p_inherit.list_price, 280.0)
        self.assertEqual(p_override.list_price, 250.0)

    def test_03_onchange_preserves_category_inheritance(self):
        with Form(self.env["product.template"]) as f:
            f.name = "Onchange Cat"
            f.categ_id = self.category
            f.standard_price = 100.0
            self.assertTrue(f.x_auto_price_enabled)
            self.assertFalse(f.x_formula_type)
            self.assertEqual(f.list_price, 125.0)
        rec = f.save()
        self.assertEqual(rec.x_formula_source, "category")
        self.assertEqual(rec.list_price, 125.0)

    def test_04_variant_standard_price_triggers_recompute(self):
        p = self.env["product.template"].create(
            {
                "name": "Variante Única",
                "categ_id": self.category.id,
                "standard_price": 80.0,
            }
        )
        self.assertEqual(p.list_price, 100.0)  # 80 * 1.25
        p.product_variant_id.write({"standard_price": 120.0})
        self.assertEqual(p.list_price, 150.0)  # 120 * 1.25

    def test_05_validation_and_negative_clamp(self):
        with self.assertRaises(ValidationError):
            self.env["product.template"].create(
                {
                    "name": "Factor Malo",
                    "x_auto_price_enabled": True,
                    "x_formula_type": "factor",
                    "x_formula_value": -1.0,
                }
            )
        with self.assertRaises(ValidationError):
            self.category.write(
                {"x_default_formula_type": "percent", "x_default_formula_value": -150.0}
            )

        p = self.env["product.template"].create(
            {
                "name": "Clamp Cero",
                "standard_price": 10.0,
                "x_auto_price_enabled": True,
                "x_formula_type": "fixed",
                "x_formula_value": -50.0,
            }
        )
        self.assertEqual(p.list_price, 0.0)

    def test_06_mass_action_and_category_button_notifications(self):
        p = self.env["product.template"].create(
            {
                "name": "Masivo",
                "categ_id": self.category.id,
                "standard_price": 100.0,
            }
        )
        p.with_context(skip_auto_sale_price=True).write({"list_price": 999.0})
        action = p.action_recompute_sale_price()
        self.assertEqual(action["type"], "ir.actions.client")
        self.assertEqual(action["tag"], "display_notification")
        self.assertEqual(p.list_price, 125.0)

        p.with_context(skip_auto_sale_price=True).write({"list_price": 777.0})
        cat_action = self.category.action_recompute_category_products()
        self.assertEqual(cat_action["tag"], "display_notification")
        self.assertEqual(p.list_price, 125.0)

    def test_07_skip_context_prevents_recompute(self):
        p = self.env["product.template"].create(
            {
                "name": "Skip Test",
                "standard_price": 100.0,
                "x_auto_price_enabled": True,
                "x_formula_type": "percent",
                "x_formula_value": 50.0,
            }
        )
        p.with_context(skip_auto_sale_price=True).write({"standard_price": 200.0})
        self.assertEqual(p.list_price, 150.0)
