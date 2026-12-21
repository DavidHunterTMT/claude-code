from markupsafe import Markup, escape

from odoo import _
from odoo.exceptions import AccessError, UserError
from odoo.fields import Domain
from odoo.http import request, route

from odoo.addons.website_sale.controllers.cart import Cart

PICKER_URL = '/tmt_quote'
PICKER_LIMIT = 40


def _safe_local_url(url, default='/shop'):
    """Only redirect within the website, and never back to the picker."""
    is_local = bool(url) and url.startswith('/') and not url.startswith('//')
    if is_local and not url.startswith(PICKER_URL):
        return url
    return default


class WebsiteQuoteBuilder(Cart):

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _tmt_check_salesperson(self):
        if not request.website._tmt_user_can_quote():
            raise AccessError(_("Only salespeople can build quotations from the website."))

    def _tmt_in_product_uom(self, data):
        """Express an added product in the product's own unit (e.g. 1 × Pack of 10 → 10 × Each).

        The website sells some products by the pack. A quotation is kept per
        unit, priced per unit by the customer's pricelist: TMT's cost markup
        pricing returns a per-unit price, which would otherwise be applied to
        the whole pack.
        """
        product = request.env['product.product'].browse(int(data.get('product_id') or 0)).exists()
        uom = request.env['uom.uom'].browse(int(data.get('uom_id') or 0)).exists()
        if not product or not uom or uom == product.uom_id:
            return data
        quantity = uom._compute_quantity(
            float(data.get('quantity') or 1), product.uom_id, raise_if_failure=False
        )
        return {**data, 'quantity': quantity, 'uom_id': product.uom_id.id}

    def _tmt_get_quote(self, order_id):
        """Return an open quotation of this website's company the user can access."""
        self._tmt_check_salesperson()
        quote = request.env['sale.order'].search(
            Domain('id', '=', int(order_id)) & request.website._tmt_quote_domain(), limit=1
        )
        if not quote:
            raise UserError(_(
                "This quotation can't be filled from the website. It may be confirmed, locked,"
                " belong to another company, or be assigned to someone else."
            ))
        return quote

    # ------------------------------------------------------------------
    # Pick, start and leave quote mode
    # ------------------------------------------------------------------

    @route(PICKER_URL, type='http', auth='user', website=True, sitemap=False)
    def tmt_quote_picker(self, search='', customer_search='', redirect=None, **kwargs):
        """Choose which quotation the website fills, or start a new one."""
        self._tmt_check_salesperson()
        website = request.website
        search = (search or '').strip()
        customer_search = (customer_search or '').strip()

        quote_domain = website._tmt_quote_domain()
        if search:
            quote_domain &= Domain.OR([
                Domain('name', 'ilike', search),
                Domain('client_order_ref', 'ilike', search),
                Domain('partner_id.commercial_partner_id.name', 'ilike', search),
                Domain('partner_id.name', 'ilike', search),
            ])
        else:
            quote_domain &= Domain('user_id', '=', request.env.uid)
        quotes = request.env['sale.order'].search(
            quote_domain, order='write_date desc', limit=PICKER_LIMIT
        )

        customers = request.env['res.partner']
        if customer_search:
            customers = customers.search(
                Domain('company_id', 'in', [False, website.company_id.id]) & Domain.OR([
                    Domain('complete_name', 'ilike', customer_search),
                    Domain('email', 'ilike', customer_search),
                    Domain('ref', 'ilike', customer_search),
                    Domain('phone', 'ilike', customer_search),
                ]),
                order='is_company desc, complete_name',
                limit=PICKER_LIMIT,
            )

        return request.render('tmt_website_quote.quote_picker', {
            'active_quote': website._tmt_get_active_quote(),
            'quotes': quotes,
            'search': search,
            'customers': customers,
            'customer_search': customer_search,
            'redirect': _safe_local_url(redirect),
        })

    @route('/tmt_quote/start/<int:order_id>', type='http', auth='user', website=True,
           sitemap=False)
    def tmt_quote_start(self, order_id, **kwargs):
        """Entry point of the *Website* button on the quotation."""
        quote = self._tmt_get_quote(order_id)
        request.website._tmt_set_active_quote(quote)
        return request.redirect('/shop')

    @route('/tmt_quote/activate', type='http', auth='user', methods=['POST'], website=True,
           sitemap=False)
    def tmt_quote_activate(self, order_id, redirect=None, **kwargs):
        quote = self._tmt_get_quote(order_id)
        request.website._tmt_set_active_quote(quote)
        return request.redirect(_safe_local_url(redirect))

    @route('/tmt_quote/new', type='http', auth='user', methods=['POST'], website=True,
           sitemap=False)
    def tmt_quote_new(self, partner_id, redirect=None, **kwargs):
        """Start a new quotation for a customer and fill it from the website."""
        self._tmt_check_salesperson()
        website = request.website
        partner = request.env['res.partner'].browse(int(partner_id)).exists()
        if not partner:
            raise UserError(_("This customer no longer exists."))
        quote = request.env['sale.order'].with_company(website.company_id).create({
            'partner_id': partner.id,
            'company_id': website.company_id.id,
            'user_id': request.env.uid,
        })
        quote.message_post(
            body=_("Quotation started from the website."), subtype_xmlid='mail.mt_note',
        )
        website._tmt_set_active_quote(quote)
        return request.redirect(_safe_local_url(redirect))

    @route('/tmt_quote/exit', type='http', auth='user', methods=['POST'], website=True,
           sitemap=False)
    def tmt_quote_exit(self, redirect=None, **kwargs):
        request.website._tmt_set_active_quote(request.env['sale.order'])
        return request.redirect(_safe_local_url(redirect))

    # ------------------------------------------------------------------
    # Add to quote
    # ------------------------------------------------------------------

    @route('/tmt_quote/cart/add', type='jsonrpc', auth='user', methods=['POST'], website=True,
           sitemap=False)
    def tmt_quote_add(self, **kwargs):
        """Same as ``/shop/cart/add``, but the lines go on the active quotation.

        The shop's own add-to-cart logic is reused (variants, attributes,
        optional products, combos) by pointing ``request.cart`` at the
        quotation for this request. The quotation is read with the
        salesperson's access rights, not sudo, and ``tmt_quote_mode`` turns off
        the shop's stock caps and cart follow-ups (see ``sale.order``).
        """
        self._tmt_check_salesperson()
        website = request.website
        if not website._tmt_get_active_quote():
            raise UserError(_(
                "No quotation is selected, or it was confirmed in the meantime. Pick a quotation"
                " again from the Quote mode bar."
            ))

        # The shop keeps the salesperson's own cart count in the session; the
        # quotation must not overwrite it.
        session_cart_qty = request.session.get('website_sale_cart_quantity')
        request.update_context(tmt_quote_mode=True)
        quote = request.env['sale.order'].browse(website._tmt_get_active_quote().id)
        request.cart = quote
        kwargs = self._tmt_in_product_uom(kwargs)
        if kwargs.get('linked_products'):
            kwargs['linked_products'] = [
                self._tmt_in_product_uom(linked) for linked in kwargs['linked_products']
            ]
        try:
            result = self.add_to_cart(**kwargs)
        finally:
            if session_cart_qty is None:
                request.session.pop('website_sale_cart_quantity', None)
            else:
                request.session['website_sale_cart_quantity'] = session_cart_qty

        added_lines = (result.get('notification_info') or {}).get('lines') or []
        if added_lines:
            items = Markup('').join(
                Markup('<li>%s × %s</li>') % (line['quantity'], line['name'])
                for line in added_lines
            )
            quote.message_post(
                body=Markup('%s<ul>%s</ul>') % (escape(_("Added from the website:")), items),
                # Internal note: never e-mail the customer about it.
                subtype_xmlid='mail.mt_note',
            )

        result.pop('cart_quantity', None)
        result['tmt_quote'] = website._tmt_quote_info(quote)
        return result
