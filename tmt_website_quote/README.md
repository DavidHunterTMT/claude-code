# Website Quote Builder (Inside Sales) — Odoo 19

Inside sales can browse tmttoolbox.com and add products straight to a
customer's quotation, using the website's categories, filters and product
pages instead of the backend product list.

## Using it

There are two ways in.

**From the quotation:** on the *Order Lines* tab, click **Website** (next to
*Catalog*). The shop opens in the same tab, already filling that quotation
(the quotation number in the quote bar takes you back to it).

**From the website:** while logged in as a salesperson, click **Quote mode**
(bottom-left of every page). Then either:

* pick one of your open quotations (or search any open quotation by number,
  customer or customer reference) and click **Fill this one**, or
* find the customer under *New quotation* and click **Start quote**. This
  creates a quotation for that customer, assigned to you.

While quote mode is on, a bar at the bottom of every page shows
**Quoting S01234 for Customer**, with:

| Button | What it does |
|---|---|
| S01234 (link) | Opens the quotation in Odoo in a new tab |
| Switch | Back to the picker, to fill another quotation or start a new one, without leaving the website |
| Exit quote mode | Back to normal shopping. The bar goes back to the small *Quote mode* button |

Every *Add to cart* button reads **Add to quote**: on product pages, on the
shop grid, in the options and combo dialogs, and in suggested products.
After each add, a pop-up confirms which quotation it went to, with an
**Open quotation** button.

![Picking a quotation](static/description/quote_picker.png)
![Adding to a quotation](static/description/add_to_quote.png)

## What happens to the quotation

* Lines are priced with the **quotation's pricelist** (the customer's), not
  the salesperson's. The pop-up shows that price. The price shown on the
  product page itself is still the website price for the logged-in user.
* Variants, custom attribute values, optional products and combos come
  through exactly as the website would put them in a cart.
* Products the website sells by the pack come over in the product's own
  unit: 1 × *Pack of 10* is added as 10 × *Each*, priced per each.
* Adding a product that's already on the quotation increases its quantity,
  the same as a cart.
* **Stock does not limit quotes.** The product page still shows the stock
  message, but quantity isn't capped and out-of-stock items can be added.
  Other quantity rules still apply.
* Delivery and promotions are **not** recomputed (the website does that for
  carts). Use *Add shipping* and *Promotions* on the quotation as usual.
* Each add leaves an internal note in the quotation's chatter
  ("Added from the website: 2 × …"). Notes are never e-mailed to the customer.
* The salesperson's own website cart is not touched.

If the quotation is open in another tab, reload it to see the new lines.

## Who can use it

Only users with *Sales: User* (own or all documents). Record rules apply as
usual: a salesperson limited to their own documents only sees and fills their
own quotations. Customers, portal users and visitors never see any of this.

Only open quotations qualify: draft or sent, not locked, and in the same
company as the website (so the website's products are allowed on them).
Once a quotation is confirmed, quote mode turns off by itself.

## Technical notes

* Depends on `sale_management`, `website_sale`, `website_sale_stock` and
  `website_sale_loyalty`.
* The website's own add-to-cart code (`/shop/cart/add`) is reused. The new
  `/tmt_quote/cart/add` route points `request.cart` at the active quotation for
  that request, read with the salesperson's rights (not sudo), under the
  context key `tmt_quote_mode`.
* The front end patches `CartService._makeRequest` to call that route when
  `session.tmt_quote` is set. Everything before the request (variant pickers,
  configurator dialogs) is untouched.
* `tmt_quote_mode` turns off the stock check (`_get_cart_and_free_qty`) and the
  cart follow-ups (`_verify_cart_after_update`: delivery rate, loyalty
  rewards). On the product page and in the configurator, quantities aren't
  capped by stock while a quotation is active.
* The active quotation is stored in the website session (`tmt_quote_order_id`).
