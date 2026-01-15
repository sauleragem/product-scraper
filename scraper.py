"""
Módulo de scraping para extração de dados de produtos
"""

import asyncio
import re
import time
from typing import List, Optional
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from config import SITES_CONFIG, DEFAULT_SITE
from parser import ProductData
from auth import AuthManager


class ProductScraper:
    """Extrai dados detalhados de produtos do site"""
    
    def __init__(self, auth_manager: AuthManager, config: dict = None):
        self.auth = auth_manager
        self.config = config or SITES_CONFIG[DEFAULT_SITE]
        self.selectors = self.config["selectors"]
        self.base_url = self.config["base_url"]
        print(f"[ProductScraper] Initialized with base_url: {self.base_url}")
    
    async def scrape_product(self, product: ProductData) -> ProductData:
        """
        Busca informações adicionais de um produto no site
        Atualiza o objeto ProductData com dados do site
        """
        # Valida se a URL do produto pertence ao site atual
        if product.url:
            parsed_product = urlparse(product.url)
            parsed_base = urlparse(self.base_url)
            if parsed_product.netloc and parsed_base.netloc and parsed_product.netloc != parsed_base.netloc:
                # URL não pertence a este site, ignora
                product.url = None

        # Determina URL do produto
        url = product.url
        if not url and (product.sku or product.nome):
            url = await self._find_product_url(product)
        
        if not url:
            return product
        
        # Navega para página do produto
        if not await self.auth.navigate(url):
            return product
        
        # Aguarda carregamento
        await asyncio.sleep(self.config["delays"]["page_load"])
        
        # Parse do HTML
        html = await self.auth.get_html()
        soup = BeautifulSoup(html, "lxml")
        
        # Extrai dados
        product.url = url
        
        # Nome do produto
        title_elem = soup.select_one(self.selectors["product_title"])
        if title_elem and not product.nome:
            product.nome = title_elem.get_text(strip=True)
        
        # SKU
        sku_elem = soup.select_one(self.selectors["product_sku"])
        if sku_elem and not product.sku:
            product.sku = sku_elem.get_text(strip=True)
        
        # Descrição
        desc_elem = soup.select_one(self.selectors["product_description"])
        if desc_elem:
            product.descricao = desc_elem.get_text(strip=True)
        
        # Preço (se não tiver)
        if product.preco_unitario == 0:
            price_elem = soup.select_one(self.selectors["product_price"])
            if price_elem:
                price_text = price_elem.get_text(strip=True)
                price_match = re.search(r'[\d.,]+', price_text.replace(".", "").replace(",", "."))
                if price_match:
                    try:
                        product.preco_unitario = float(price_match.group())
                    except ValueError:
                        pass
        
        # Imagens
        # 1. Primeiro tenta usar os selectors específicos do config
        img_elements = soup.select(self.selectors["product_images"])
        for img in img_elements:
            # Prioridade: data-large_image > data-src > src
            src = img.get("data-large_image") or img.get("data-src") or img.get("data-zoom-image") or img.get("src")
            
            # Se não encontrou, tenta pegar do link pai (WooCommerce padrão)
            if not src:
                parent_link = img.find_parent("a")
                if parent_link:
                    src = parent_link.get("href")
            
            if src:
                if not src.startswith("http"):
                    src = urljoin(self.base_url, src)
                # Limpa query strings de redimensionamento
                src = src.split("?")[0]
                if src not in product.imagens:
                    product.imagens.append(src)
        
        # 2. Fallback para galeria WooCommerce (para sites como Infinity/MyPiercing)
        if not product.imagens:
            gallery_items = soup.select(".woocommerce-product-gallery__image")
            for item in gallery_items:
                # Tenta o atributo de imagem grande do container
                large_url = item.get("data-large_image")
                if not large_url:
                    # Tenta o link que envolve a imagem (href do <a>)
                    link = item.select_one("a[href]")
                    if link:
                        large_url = link.get("href")
                
                # Fallback para a própria imagem
                if not large_url:
                    img = item.select_one("img")
                    if img:
                        large_url = img.get("src") or img.get("data-src")
                
                if large_url:
                    if not large_url.startswith("http"):
                        large_url = urljoin(self.base_url, large_url)
                    large_url = large_url.split("?")[0]
                    if large_url not in product.imagens:
                        product.imagens.append(large_url)
        
        # Atributos adicionais (material, pedra, etc)
        attrs_elem = soup.select_one(self.selectors["product_attributes"])
        if attrs_elem:
            self._extract_attributes(attrs_elem, product)
        
        return product
    
    def _extract_attributes(self, attrs_elem, product: ProductData):
        """Extrai atributos do produto da tabela de especificações"""
        rows = attrs_elem.select("tr")
        for row in rows:
            label_elem = row.select_one("th, .woocommerce-product-attributes-item__label")
            value_elem = row.select_one("td, .woocommerce-product-attributes-item__value")
            
            if not label_elem or not value_elem:
                continue
            
            label = label_elem.get_text(strip=True).lower()
            value = value_elem.get_text(strip=True)
            
            if "cor" in label and not product.cor:
                product.cor = value
            elif "pedra" in label and not product.pedra:
                product.pedra = value
            elif "diâmetro" in label or "diametro" in label:
                if not product.diametro:
                    product.diametro = value
            elif "espessura" in label and not product.espessura:
                product.espessura = value
            elif "tamanho" in label and not product.tamanho:
                product.tamanho = value
    
    async def _find_product_url(self, product: ProductData) -> Optional[str]:
        """
        Tenta encontrar URL do produto baseado em SKU ou nome
        Pode usar busca no site
        """
        search_term = product.sku or product.nome
        if not search_term:
            return None
        
        # Monta URL de busca
        search_url = self.config["search_url_template"].format(
            base_url=self.base_url,
            term=search_term.replace(' ', '+')
        )
        print(f"[ProductScraper] Searching at: {search_url}")
        
        if not await self.auth.navigate(search_url):
            return None
        
        await asyncio.sleep(self.config["delays"]["page_load"])
        
        html = await self.auth.get_html()
        soup = BeautifulSoup(html, "lxml")
        
        # Procura primeiro resultado
        product_link = soup.select_one(self.selectors["product_link"])
        if product_link:
            href = product_link.get("href")
            if href:
                return href if href.startswith("http") else urljoin(self.base_url, href)
        
        return None
    
    async def scrape_products(self, products: List[ProductData], progress_callback=None) -> List[ProductData]:
        """
        Processa lista de produtos
        :param progress_callback: Função async para reportar progresso (current, total, status)
        """
        results = []
        total = len(products)
        
        for i, product in enumerate(products):
            # Reporta progresso antes
            if progress_callback:
                await progress_callback(i, total, f"Processando: {product.nome or product.sku}")
                
            try:
                enriched = await self.scrape_product(product)
                results.append(enriched)
                
                # Delay amigável
                if i < total - 1: # Não precisa esperar no último
                    await asyncio.sleep(self.config["delays"]["between_requests"])
                    
            except Exception as e:
                print(f"Erro ao processar {product.nome or product.sku}: {e}")
                results.append(product)
        
        # Reporta finalização
        if progress_callback:
            await progress_callback(total, total, "Concluído!")
            
        return results



if __name__ == "__main__":
    # Teste com URL específica
    from parser import ProductData
    
    product = ProductData(
        url="https://mypiercing.com.br/produto/lbt-zirc-garra-tit-r-i/"
    )
    
    print(f"Teste: {product.url}")
