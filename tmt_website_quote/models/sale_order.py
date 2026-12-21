from odoo import models

# Free quantity reported to the shop's stock checks while filling a quotation:
# large enough that nothing is ever capped, small enough to round safely.
UNLIMITED_QTY = 1e12


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _get_cart_and_free_qty(self, product):
        """Quotations may include items that are out of stock.

        The shop would cap the quantity (or refuse the product) when stock is
        short. Inside sales quote lead times instead, so in quote mode the stock
        check always passes. Other quantity rules still apply.
        """
        if self.env.context.get('tmt_quote_mode'):
            self.ensure_one()
            return self._get_cart_qty(product.id), UNLIMITED_QTY
        return super()._get_cart_and_free_qty(product)

    def _verify_cart_after_update(self):
        """Skip shop-only follow-ups on a quotation.

        After an add to cart the shop recomputes the delivery line and
        auto-applies loyalty/promotion rewards. On a quotation the salesperson
        manages delivery and promotions from the backend, as usual.
        """
        if self.env.context.get('tmt_quote_mode'):
            return
        return super()._verify_cart_after_update()
