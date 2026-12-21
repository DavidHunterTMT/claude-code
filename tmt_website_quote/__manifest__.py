{
    'name': 'Website Quote Builder (Inside Sales)',
    'version': '19.0.1.0.3',
    'category': 'Sales/Sales',
    'summary': 'Let inside sales add products to a quotation while browsing the website',
    'description': """
Website Quote Builder
=====================
Inside sales can pick products on the website and have them land on a
customer's quotation instead of their own cart.

* *Website* button beside *Catalog* on the quotation lines opens the shop in
  quote mode for that quotation.
* Or start from the website: the *Quote mode* button (salespeople only)
  lets you pick an open quotation or start a new one for a customer, and
  switch between quotations without going back to the backend.
* In quote mode every *Add to cart* button becomes *Add to quote*. Variants,
  configurators and optional products work as usual, lines are priced
  with the customer's pricelist, and stock limits do not apply.
""",
    'author': 'Tennessee Machine Tool',
    'license': 'LGPL-3',
    'depends': [
        'sale_management',
        'website_sale',
        'website_sale_stock',
        'website_sale_loyalty',
    ],
    'data': [
        'views/sale_order_views.xml',
        'views/website_templates.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'tmt_website_quote/static/src/js/quote_mode.js',
            'tmt_website_quote/static/src/xml/quote_mode.xml',
            'tmt_website_quote/static/src/scss/quote_mode.scss',
        ],
    },
    'installable': True,
    'application': False,
}
