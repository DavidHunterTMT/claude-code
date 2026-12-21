from odoo import api, models
from odoo.http import request


class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    @api.model
    def get_frontend_session_info(self):
        session_info = super().get_frontend_session_info()
        website = getattr(request, 'website', None) if request else None
        if website:
            quote = website._tmt_get_active_quote()
            if quote:
                session_info['tmt_quote'] = website._tmt_quote_info(quote)
        return session_info
