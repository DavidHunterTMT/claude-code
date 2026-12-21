from odoo import api, models

from odoo.addons.website.models import ir_http


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    @api.model
    def _tmt_in_quote_mode(self):
        website = ir_http.get_request_website()
        return bool(website and website._tmt_get_active_quote())

    def _get_additionnal_combination_info(self, product_or_template, quantity, uom, date, website):
        """In quote mode the product page doesn't cap quantities to the stock.

        The availability message still shows, so the salesperson sees the stock
        situation, but the quantity field and the button are not limited.
        """
        res = super()._get_additionnal_combination_info(
            product_or_template, quantity, uom, date, website
        )
        if res.get('is_storable') or 'max_combo_quantity' in res:
            if self._tmt_in_quote_mode():
                res['allow_out_of_stock_order'] = True
                res.pop('max_combo_quantity', None)
        return res

    @api.model
    def _get_additional_configurator_data(
        self, product_or_template, date, currency, pricelist, *, uom=None, **kwargs
    ):
        """Same for the product configurator dialog (optional products)."""
        data = super()._get_additional_configurator_data(
            product_or_template, date, currency, pricelist, uom=uom, **kwargs
        )
        if 'free_qty' in data and self._tmt_in_quote_mode():
            del data['free_qty']
        return data
