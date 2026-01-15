"""
Módulo para buscar histórico de pedidos dos sites
Extrai produtos de todas as compras anteriores
"""

import asyncio
import re
from typing import List, Dict, Callable, Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from auth import AuthManager
from parser import ProductData
from config import SITES_CONFIG


class OrderScraper:
    """Scraper para extrair histórico de pedidos"""
    
    def __init__(self, auth: AuthManager, config: Dict):
        self.auth = auth
        self.config = config
        self.base_url = config["base_url"]
        self.orders_url = config.get("orders_url", "")
        self.selectors = config["selectors"]
        self.delays = config.get("delays", {})
    
    async def fetch_all_orders(self, progress_callback: Optional[Callable] = None) -> List[ProductData]:
        """
        Busca todos os pedidos e extrai os produtos.
        Retorna lista de ProductData agregados.
        """
        all_products: List[ProductData] = []
        
        if not self.orders_url:
            if progress_callback:
                await progress_callback(0, 0, "URL de pedidos não configurada para este site")
            return all_products
        
        if progress_callback:
            await progress_callback(0, 0, f"Acessando página de pedidos...")
        
        # Get orders list page
        success = await self.auth.navigate(self.orders_url)
        if not success:
            if progress_callback:
                await progress_callback(0, 0, "Erro ao acessar página de pedidos")
            return all_products
        
        html = await self.auth.get_html()
        
        # Debug: save orders list HTML
        with open("debug_orders_list.html", "w") as f:
            f.write(html)
        
        soup = BeautifulSoup(html, "html.parser")
        
        # Find order links
        order_links = self._extract_order_links(soup)
        
        # Debug: print order links found
        print(f"[DEBUG] Order links found: {order_links[:3]}...")
        
        if progress_callback:
            await progress_callback(0, len(order_links), f"Encontrados {len(order_links)} pedidos")
        
        if not order_links:
            # Try to extract products directly from the orders list page
            # Some sites show products inline
            products = self._extract_products_from_page(soup)
            if products:
                all_products.extend(products)
                if progress_callback:
                    await progress_callback(1, 1, f"Extraídos {len(products)} produtos da página de pedidos")
            else:
                if progress_callback:
                    await progress_callback(0, 0, "Nenhum pedido encontrado. Verifique se há pedidos registrados.")
            return all_products
        
        # Fetch each order details
        for i, order_url in enumerate(order_links, 1):
            if progress_callback:
                await progress_callback(i, len(order_links), f"Processando pedido {i} de {len(order_links)}...")
            
            # Delay between requests
            await asyncio.sleep(self.delays.get("between_requests", 1))
            
            success = await self.auth.navigate(order_url)
            if success:
                order_html = await self.auth.get_html()
                order_soup = BeautifulSoup(order_html, "html.parser")
                products = self._extract_products_from_page(order_soup)
                all_products.extend(products)
                
                # Debug: save HTML if no products found
                if not products and i == 1:
                    with open(f"debug_order_{i}.html", "w") as f:
                        f.write(order_html)
                
                if progress_callback:
                    await progress_callback(i, len(order_links), 
                        f"Pedido {i}: {len(products)} produtos encontrados")
        
        if progress_callback:
            await progress_callback(len(order_links), len(order_links), 
                f"Concluído! Total: {len(all_products)} produtos em {len(order_links)} pedidos")
        
        return all_products
    
    def _extract_order_links(self, soup: BeautifulSoup) -> List[str]:
        """Extrai links para páginas de detalhe de pedidos"""
        links = []
        
        # Try configured selector first
        order_link_selector = self.selectors.get("order_link", "")
        if order_link_selector:
            for elem in soup.select(order_link_selector):
                href = elem.get("href")
                if href:
                    full_url = urljoin(self.base_url, href)
                    if full_url not in links:
                        links.append(full_url)
        
        # Also try common WooCommerce patterns
        if not links:
            for a in soup.select("a[href*='view-order'], a[href*='/order/']"):
                href = a.get("href")
                if href:
                    full_url = urljoin(self.base_url, href)
                    if full_url not in links:
                        links.append(full_url)
        
        return links
    
    def _extract_products_from_page(self, soup: BeautifulSoup) -> List[ProductData]:
        """Extrai produtos de uma página de pedido"""
        products = []
        
        # Try WooCommerce order table first
        order_items = soup.select(".order_item, .woocommerce-table__line-item, tr.cart_item")
        
        if order_items:
            for item in order_items:
                product = self._parse_woocommerce_order_item(item)
                if product:
                    products.append(product)
        else:
            # Try generic selectors from config
            row_selector = self.selectors.get("order_product_row", "")
            if row_selector:
                rows = soup.select(row_selector)
                for row in rows:
                    product = self._parse_generic_order_row(row)
                    if product:
                        products.append(product)
        
        return products
    
    def _parse_woocommerce_order_item(self, item) -> Optional[ProductData]:
        """Parse um item de pedido WooCommerce"""
        product = ProductData()
        
        # Nome do produto
        name_elem = item.select_one(".product-name, .woocommerce-table__product-name")
        if name_elem:
            # Remove variation details from name
            name_text = name_elem.get_text(strip=True)
            # Clean up name
            name_text = re.sub(r'\s*×\s*\d+', '', name_text)  # Remove "× 2" etc
            product.nome = name_text.strip()
        
        # Link do produto
        link_elem = item.select_one(".product-name a, a[href*='/produto/'], a[href*='/product/']")
        if link_elem:
            product.url = urljoin(self.base_url, link_elem.get("href", ""))
        
        # Quantidade
        qty_elem = item.select_one(".product-quantity, .quantity")
        if qty_elem:
            qty_text = qty_elem.get_text(strip=True)
            qty_match = re.search(r'(\d+)', qty_text)
            if qty_match:
                product.quantidade = int(qty_match.group(1))
        
        # Quantidade também pode estar no nome como "× 2"
        if product.quantidade == 1 and name_elem:
            qty_in_name = re.search(r'×\s*(\d+)', name_elem.get_text())
            if qty_in_name:
                product.quantidade = int(qty_in_name.group(1))
        
        # Preço
        price_elem = item.select_one(".product-total, .woocommerce-Price-amount")
        if price_elem:
            price_text = price_elem.get_text(strip=True)
            price_match = re.search(r'[\d.,]+', price_text.replace('.', '').replace(',', '.'))
            if price_match:
                try:
                    total_price = float(price_match.group())
                    # Calculate unit price
                    if product.quantidade > 0:
                        product.preco_unitario = round(total_price / product.quantidade, 2)
                        product.subtotal = total_price
                except ValueError:
                    pass
        
        # Variações (buscar em strong ou dl dentro do item)
        variation_elems = item.select(".variation, .wc-item-meta li, dd")
        for var in variation_elems:
            var_text = var.get_text(strip=True).lower()
            if "cor" in var_text or "color" in var_text:
                product.cor = var_text.split(":")[-1].strip() if ":" in var_text else var_text
            elif "tamanho" in var_text or "size" in var_text:
                product.tamanho = var_text.split(":")[-1].strip() if ":" in var_text else var_text
        
        # Só retorna se tiver nome
        if product.nome:
            return product
        return None
    
    def _parse_generic_order_row(self, row) -> Optional[ProductData]:
        """Parse genérico para linha de pedido"""
        product = ProductData()
        
        # Nome
        name_selector = self.selectors.get("order_product_name", "")
        if name_selector:
            name_elem = row.select_one(name_selector)
            if name_elem:
                product.nome = name_elem.get_text(strip=True)
        
        # Quantidade
        qty_selector = self.selectors.get("order_product_qty", "")
        if qty_selector:
            qty_elem = row.select_one(qty_selector)
            if qty_elem:
                qty_text = qty_elem.get_text(strip=True)
                qty_match = re.search(r'(\d+)', qty_text)
                if qty_match:
                    product.quantidade = int(qty_match.group(1))
        
        # Preço
        price_selector = self.selectors.get("order_product_price", "")
        if price_selector:
            price_elem = row.select_one(price_selector)
            if price_elem:
                price_text = price_elem.get_text(strip=True)
                price_match = re.search(r'[\d.,]+', price_text.replace('.', '').replace(',', '.'))
                if price_match:
                    try:
                        product.preco_unitario = float(price_match.group())
                        product.subtotal = product.preco_unitario * product.quantidade
                    except ValueError:
                        pass
        
        if product.nome:
            return product
        return None
