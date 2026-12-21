from odoo import models
from odoo.fields import Domain
from odoo.http import request

QUOTE_SESSION_KEY = 'tmt_quote_order_id'
SALESMAN_GROUP = 'sales_team.group_sale_salesman'


class Website(models.Model):
    _inherit = 'website'

    def _tmt_user_can_quote(self):
        """Whether the visitor is a salesperson allowed to use quote mode."""
        user = request.env.user if request else self.env.user
        return not user._is_public() and user.has_group(SALESMAN_GROUP)

    def _tmt_quote_domain(self):
        """Quotations that can be filled from this website.

        Open (draft/sent), not locked, same company as the website so the
        website's products are allowed on it, and not a customer's shop cart.
        """
        self.ensure_one()
        return Domain([
            ('state', 'in', ('draft', 'sent')),
            ('locked', '=', False),
            ('company_id', '=', self.company_id.id),
        ]) & (Domain('website_id', '=', False) | Domain('state', '=', 'sent'))

    def _tmt_get_active_quote(self):
        """Return the quotation the salesperson is filling, or an empty recordset.

        Read with the salesperson's own access rights, so record rules such as
        "Own Documents Only" apply. Cached for the request.
        """
        self.ensure_one()
        if not request:
            return self.env['sale.order']
        cached = getattr(request, '_tmt_active_quote', None)
        if cached is not None:
            return cached
        Order = request.env['sale.order']
        quote = Order
        order_id = request.session.get(QUOTE_SESSION_KEY)
        if order_id and self._tmt_user_can_quote():
            quote = Order.search(
                Domain('id', '=', int(order_id)) & self._tmt_quote_domain(), limit=1
            )
            if not quote:
                # Confirmed, cancelled, locked or no longer accessible.
                request.session.pop(QUOTE_SESSION_KEY, None)
        request._tmt_active_quote = quote
        return quote

    def _tmt_set_active_quote(self, quote):
        self.ensure_one()
        if quote:
            request.session[QUOTE_SESSION_KEY] = quote.id
        else:
            request.session.pop(QUOTE_SESSION_KEY, None)
        request._tmt_active_quote = quote

    def _tmt_quote_info(self, quote):
        """Values the website's JavaScript needs about the active quotation."""
        quote.ensure_one()
        return {
            'id': quote.id,
            'name': quote.name,
            'partner_name': quote.partner_id.display_name,
            'backend_url': f'/odoo/sale.order/{quote.id}',
        }
