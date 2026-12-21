import { patch } from '@web/core/utils/patch';
import { registry } from '@web/core/registry';
import { _t } from '@web/core/l10n/translation';
import { Interaction } from '@web/public/interaction';
import { session } from '@web/session';
import { CartService } from '@website_sale/js/cart_service';
import {
    AddToCartNotification
} from '@website_sale/js/notification/add_to_cart_notification/add_to_cart_notification';

/**
 * Inside sales "quote mode".
 *
 * When a salesperson has picked a quotation (``session.tmt_quote`` is set by
 * the server), every add to cart on the website goes to that quotation
 * instead of the salesperson's own cart. Product configurators, variants and
 * optional products keep working because only the final request is redirected.
 */

patch(CartService.prototype, {
    async _makeRequest({
        productTemplateId,
        productId,
        quantity,
        uomId = undefined,
        productCustomAttributeValues = [],
        noVariantAttributeValues = [],
        shouldRedirectToCart = false,
        ...rest
    }) {
        if (!session.tmt_quote) {
            return super._makeRequest(...arguments);
        }
        // Same payload as `/shop/cart/add`; "Buy now" and "go to cart"
        // redirections don't apply to a quotation.
        const data = await this.rpc('/tmt_quote/cart/add', {
            product_template_id: productTemplateId,
            product_id: productId,
            quantity: quantity,
            uom_id: uomId,
            product_custom_attribute_values: productCustomAttributeValues,
            no_variant_attribute_value_ids: noVariantAttributeValues,
            ...rest,
        });
        session.tmt_quote = data.tmt_quote;
        this._showCartNotification(data.notification_info || {});
        return data.quantity;
    },
});

patch(AddToCartNotification.prototype, {
    setup() {
        super.setup();
        this.tmtQuote = session.tmt_quote;
    },
});

const ADD_TO_CART_RE = /add to cart/i;
const BUTTON_SELECTOR = [
    '#add_to_cart',
    '.o_wsale_product_btn_primary',
    '.js_add_suggested_products',
    // TMT spec table on leaf category pages (dip_custom_tmt): button and header.
    '.tmt_products_table_cart_btn',
    '.tmt_products_table thead th',
    // Product and combo configurator dialogs (optional products, combos).
    'button[name=website_sale_product_configurator_continue_button]',
    'button[name=website_sale_combo_configurator_continue_button]',
].join(', ');

/**
 * Relabel the website's "Add to cart" buttons while a quotation is active.
 *
 * Product lists and snippets can render new buttons after the page loads, so
 * new content is watched and relabelled too.
 */
export class QuoteModeLabels extends Interaction {
    static selector = '.o_tmt_quote_bar';

    setup() {
        this.label = _t("Add to quote");
        this.observer = new MutationObserver(() => this.relabel());
    }

    start() {
        document.body.classList.add('o_tmt_quote_mode');
        this.relabel();
        this.observer.observe(document.body, { childList: true, subtree: true });
    }

    destroy() {
        this.observer.disconnect();
        document.body.classList.remove('o_tmt_quote_mode');
    }

    relabel() {
        for (const button of document.querySelectorAll(BUTTON_SELECTOR)) {
            if (button.dataset.tmtQuoteLabel) {
                continue;
            }
            button.dataset.tmtQuoteLabel = '1';
            for (const attr of ['title', 'aria-label']) {
                if (ADD_TO_CART_RE.test(button.getAttribute(attr) || '')) {
                    button.setAttribute(attr, this.label);
                }
            }
            const walker = document.createTreeWalker(button, NodeFilter.SHOW_TEXT);
            while (walker.nextNode()) {
                const node = walker.currentNode;
                if (ADD_TO_CART_RE.test(node.textContent)) {
                    node.textContent = node.textContent.replace(ADD_TO_CART_RE, this.label);
                }
            }
            for (const icon of button.querySelectorAll('.fa-shopping-cart')) {
                icon.classList.replace('fa-shopping-cart', 'fa-file-text-o');
            }
        }
    }
}

registry.category('public.interactions').add('tmt_website_quote.quote_mode_labels', QuoteModeLabels);
