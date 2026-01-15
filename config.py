"""
Configurações do sistema de scraping de produtos
"""

# Configurações dos sites suportados
SITES_CONFIG = {
    "angel": {
        "name": "Angel Piercings",
        "base_url": "https://www.angelpiercings.com.br",
        "login_url": "https://www.angelpiercings.com.br/conta/login",
        "orders_url": "https://www.angelpiercings.com.br/conta/pedidos",
        "search_url_template": "{base_url}/buscar?q={term}",
        "selectors": {
            # Login form
            "username_field": "#id_email",
            "password_field": "#id_senha",
            "login_button": "button.principal",
            "login_success": "a[href*='logout'], .minha-conta",
            
            # Search Results
            "product_card": ".listagem-item",
            "product_link": ".produto-sobrepor",
            
            # Product page
            "product_title": "h1.nome-produto",
            "product_sku": ".codigo-produto span[itemprop='sku'], .codigo-produto b",
            "product_description": "#descricao",
            "product_price": ".preco-venda, .preco-promocional, .preco-produto",
            "product_images": "#imagemProduto, .foto-produto img, #gallery img, .zoom-produto img",
            "product_attributes": "#caracteristicas, .caracteristicas",
            "variation_color": ".atributo-cor",
            "variation_size": ".atributo-tamanho",
            
            # Order history (Loja Integrada)
            "order_row": ".pedido, .listagem-item, tr[class*='pedido']",
            "order_link": "a[href*='pedido'], a[href*='/conta/']",
            "order_product_row": ".item-pedido, .produto-pedido, tr",
            "order_product_name": ".nome-produto, .produto-nome, td:first-child",
            "order_product_qty": ".quantidade, td:nth-child(2)",
            "order_product_price": ".preco, .valor, td:last-child",
        },
        "delays": {
            "page_load": 2,
            "between_requests": 1,
            "after_login": 3,
        }
    },
    "infinity": {
        "name": "Infinity Piercing",
        "base_url": "https://www.infinitypiercing.com.br",
        "login_url": "https://www.infinitypiercing.com.br/minha-conta/",
        "orders_url": "https://www.infinitypiercing.com.br/minha-conta/pedidos/",
        "search_url_template": "{base_url}/?s={term}&post_type=product",
        "selectors": {
            # Login form (WooCommerce standard)
            "username_field": "#username",
            "password_field": "#password",
            "login_button": "button.woocommerce-form-login__submit",
            "login_success": "a[href*='logout'], .woocommerce-MyAccount-content",
            
            # Search Results (WoodMart theme)
            "product_card": ".product, .product-grid-item", 
            "product_link": ".product-image-link, .wd-entities-title a, a[href*='/produto/']",
            
            # Product page
            "product_title": "h1.product_title",
            "product_sku": ".sku",
            "product_description": ".woocommerce-product-details__short-description, #tab-description",
            "product_price": ".price .woocommerce-Price-amount, .price",
            "product_images": ".woocommerce-product-gallery__image img",
            "product_attributes": ".woocommerce-product-attributes",
            "variation_color": "select#pa_cor, input[name='attribute_pa_cor']",
            "variation_size": "select#pa_tamanho, input[name='attribute_pa_tamanho']",
            
            # Order history (WooCommerce)
            "order_row": ".woocommerce-orders-table__row, tr.order",
            "order_link": ".woocommerce-orders-table__cell-order-number a, a.woocommerce-button",
            "order_product_row": ".order_item, tr.order_item",
            "order_product_name": ".product-name, td.product-name",
            "order_product_qty": ".product-quantity, td.product-quantity",
            "order_product_price": ".product-total, td.product-total",
        },
        "delays": {
            "page_load": 2,
            "between_requests": 1,
            "after_login": 3,
        }
    },
    "mypiercing": {
        "name": "My Piercing",
        "base_url": "https://mypiercing.com.br",
        "login_url": "https://mypiercing.com.br/minha-conta/",
        "orders_url": "https://mypiercing.com.br/minha-conta/orders/",
        "search_url_template": "{base_url}/?s={term}&post_type=product",
        "selectors": {
            # Login form
            "username_field": "#username",
            "password_field": "#password",
            "login_button": "button.myp-button--primary",
            "login_success": "a[href*='logout'], .woocommerce-MyAccount-content",
            
            # Search Results (WooCommerce default)
            "product_card": ".product",
            "product_link": ".woocommerce-LoopProduct-link",
            
            # Product page
            "product_title": ".product_title",
            "product_sku": ".sku",
            "product_description": "#tab-description",
            "product_price": ".woocommerce-Price-amount",
            "product_images": ".woocommerce-product-gallery__image img",
            "product_attributes": ".woocommerce-product-attributes",
            "variation_color": "select#pa_cor, input[name='attribute_pa_cor']",
            "variation_size": "select#pa_tamanho, input[name='attribute_pa_tamanho']",
            
            # Order history (WooCommerce)
            "order_row": ".woocommerce-orders-table__row, tr.order",
            "order_link": ".woocommerce-orders-table__cell-order-number a, a.woocommerce-button",
            "order_product_row": ".order_item, tr.order_item",
            "order_product_name": ".product-name, td.product-name",
            "order_product_qty": ".product-quantity, td.product-quantity",
            "order_product_price": ".product-total, td.product-total",
        },
        "delays": {
            "page_load": 2,
            "between_requests": 1,
            "after_login": 3,
        }
    }
}

# Configuração padrão
DEFAULT_SITE = "angel"

# Diretório de saída padrão
OUTPUT_DIR = "produtos"

# Arquivo de cookies para sessão persistente
COOKIES_FILE = ".session_cookies.json"

# Formatos de exportação suportados
EXPORT_FORMATS = ["json", "csv"]
