from odoo import _, models
from odoo.exceptions import UserError


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    def action_tmt_add_from_website(self):
        """Open the website in quote mode for the quotation being edited."""
        order = self.env['sale.order'].browse(self.env.context.get('order_id')).exists()
        if not order:
            raise UserError(_("Save the quotation before adding products from the website."))
        if order.state not in ('draft', 'sent') or order.locked:
            raise UserError(_("Products can only be added from the website to an open quotation."))
        return {
            'type': 'ir.actions.act_url',
            'url': f'/tmt_quote/start/{order.id}',
            'target': 'new',
        }
