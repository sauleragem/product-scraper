"""
Parser multi-formato para dados de produtos
Suporta: tabela colada, lista de SKUs, URLs
"""

import re
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ProductData:
    """Estrutura de dados de um produto"""
    nome: str = ""
    sku: str = ""
    cor: str = ""
    pedra: str = ""
    diametro: str = ""
    espessura: str = ""
    tamanho: str = ""
    preco_unitario: float = 0.0
    quantidade: int = 1
    subtotal: float = 0.0
    descricao: str = ""
    url: str = ""
    imagens: List[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        return {
            "nome": self.nome,
            "sku": self.sku,
            "variacao": {
                "cor": self.cor,
                "pedra": self.pedra,
                "diametro": self.diametro,
                "espessura": self.espessura,
                "tamanho": self.tamanho,
            },
            "preco_unitario": self.preco_unitario,
            "quantidade": self.quantidade,
            "subtotal": self.subtotal,
            "descricao": self.descricao,
            "url": self.url,
            "imagens": self.imagens,
        }


class ProductParser:
    """Parser para extrair dados de produtos de texto em diferentes formatos"""
    
    # Padrões regex para extração
    PATTERNS = {
        # Nome agora pega a primeira linha se não tiver label
        "nome": r"(?:Produto[:\s]*)?^([^\n]+)", 
        "sku": r"\(([A-Z0-9/\-]+)\)|SKU[:\s]*([A-Z0-9/\-]+)",
        "cor": r"Cor:?\s*\n?([^\n]+)",
        "pedra": r"Pedra:?\s*\n?([^\n]+)",
        "diametro": r"(?:Diâmetro|Diametro)[^\n:]*:?\s*\n?([^\n]+)",
        "espessura": r"Espessura:?\s*\n?([^\n]+)",
        "tamanho": r"Tamanho:?\s*\n?([^\n]+)",
        "preco": r"(?:Valor\s*Uni\.?|Preço)[:\s]*R?\$?\s*([\d.,]+)",
        "quantidade": r"(?:Quant\.?|Quantidade)[:\s]*[x×]?\s*(\d+)",
        "subtotal": r"Subtotal[:\s]*R?\$?\s*([\d.,]+)",
        "url": r"(https?://[^\s]+/produto/[^\s]+)",
        
        # Fallback para linha final "1 R$29,00"
        "qtd_preco_final": r"(\d+)\s+R\$\s*([\d.,]+)$"
    }
    
    def parse_text(self, text: str) -> List[ProductData]:
        """
        Analisa texto e extrai produtos
        Detecta automaticamente o formato
        """
        text = text.strip()
        
        # Detectar formato
        if "https://" in text and "/produto/" in text:
            return self._parse_urls(text)
        elif "Produto" in text or "Cor:" in text or "Valor" in text:
            return self._parse_table_format(text)
        else:
            return self._parse_sku_list(text)
    
    def _parse_table_format(self, text: str) -> List[ProductData]:
        """
        Parse formato tabela/pedido do site
        Quebra o texto procurando o padrão de preço final "Qtd R$ Preço"
        """
        products = []
        
        # Padrão: Digitos + R$ + Digitos (ex: "1 R$29,00")
        pattern = re.compile(r'(\d+)\s+R\$\s*([\d.,]+)')
        
        matches = list(pattern.finditer(text))
        
        last_end = 0
        for match in matches:
            start, end = match.span()
            
            # O texto do produto vai do fim do anterior até o fim deste match
            block_content = text[last_end:end]
            
            # O match atual tem a qtd e preço
            qtd = match.group(1)
            preco = match.group(2)
            
            if len(block_content.strip()) > 2:
                product = self._extract_product_from_block(block_content)
                
                # Força o uso da qtd/preço encontrados no divisor
                try:
                    product.quantidade = int(qtd)
                    product.preco_unitario = float(preco.replace(".", "").replace(",", "."))
                    product.subtotal = product.preco_unitario * product.quantidade
                except:
                    pass
                    
                if product.nome or product.sku:
                    products.append(product)
            
            last_end = end
            
        return products
    
    def _extract_product_from_block(self, block: str) -> ProductData:
        """Extrai dados de um bloco de texto"""
        product = ProductData()
        
        # 1. Tenta extrair campos via Regex padrão
        # Nome
        nome_match = re.search(self.PATTERNS["nome"], block)
        if nome_match:
            product.nome = nome_match.group(1).strip()
        
        # SKU
        sku_match = re.search(self.PATTERNS["sku"], block)
        if sku_match:
            product.sku = (sku_match.group(1) or sku_match.group(2) or "").strip()
            
        # Se falhou em pegar o nome via regex e não tem label "Produto:",
        # assume que a primeira linha não vazia é o nome
        if not product.nome:
            lines = [l.strip() for l in block.strip().splitlines() if l.strip()]
            if lines:
                candidate = lines[0]
                # Verifica se não é um atributo conhecido (Cor:, Pedra:, etc) e nem a linha de preço
                if ":" not in candidate or "Produto:" in candidate:
                     # Evita pegar a linha "1 R$29,00" se ela for a única coisa
                    if "R$" not in candidate:
                        clean_name = re.sub(r'^Produto[:\s]*', '', candidate, flags=re.IGNORECASE)
                        product.nome = clean_name
        
        # Cor
        cor_match = re.search(self.PATTERNS["cor"], block, re.IGNORECASE)
        if cor_match:
            product.cor = cor_match.group(1).strip()
        
        # Pedra
        pedra_match = re.search(self.PATTERNS["pedra"], block, re.IGNORECASE)
        if pedra_match:
            product.pedra = pedra_match.group(1).strip()
        
        # Diâmetro
        diametro_match = re.search(self.PATTERNS["diametro"], block, re.IGNORECASE)
        if diametro_match:
            product.diametro = diametro_match.group(1).strip()
        
        # Espessura
        espessura_match = re.search(self.PATTERNS["espessura"], block, re.IGNORECASE)
        if espessura_match:
            product.espessura = espessura_match.group(1).strip()
        
        # Tamanho
        tamanho_match = re.search(self.PATTERNS["tamanho"], block, re.IGNORECASE)
        if tamanho_match:
            product.tamanho = tamanho_match.group(1).strip()
        
        # Preço unitário
        preco_match = re.search(self.PATTERNS["preco"], block, re.IGNORECASE)
        if preco_match:
            preco_str = preco_match.group(1).replace(".", "").replace(",", ".")
            try:
                product.preco_unitario = float(preco_str)
            except ValueError:
                pass
        
        # Quantidade
        quant_match = re.search(self.PATTERNS["quantidade"], block, re.IGNORECASE)
        if quant_match:
            try:
                product.quantidade = int(quant_match.group(1))
            except ValueError:
                pass
        
        # Subtotal
        subtotal_match = re.search(self.PATTERNS["subtotal"], block, re.IGNORECASE)
        if subtotal_match:
            subtotal_str = subtotal_match.group(1).replace(".", "").replace(",", ".")
            try:
                product.subtotal = float(subtotal_str)
            except ValueError:
                pass
        
        # Se não tem subtotal, calcula
        if product.subtotal == 0 and product.preco_unitario > 0:
            product.subtotal = product.preco_unitario * product.quantidade
        
        return product
    
    def _parse_urls(self, text: str) -> List[ProductData]:
        """Parse lista de URLs de produtos"""
        products = []
        urls = re.findall(self.PATTERNS["url"], text)
        
        for url in urls:
            product = ProductData()
            product.url = url.strip()
            
            # Extrai nome do slug da URL
            slug_match = re.search(r'/produto/([^/]+)/?', url)
            if slug_match:
                slug = slug_match.group(1)
                product.nome = slug.replace("-", " ").upper()
            
            products.append(product)
        
        return products
    
    def _parse_sku_list(self, text: str) -> List[ProductData]:
        """Parse lista de SKUs ou nomes de produtos"""
        products = []
        lines = text.strip().split("\n")
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            product = ProductData()
            
            # Verifica se parece um SKU (alfanumérico com barras/hífens)
            if re.match(r'^[A-Z0-9/\-]+$', line, re.IGNORECASE):
                product.sku = line.upper()
            else:
                product.nome = line
            
            products.append(product)
        
        return products


def parse_products(text: str) -> List[ProductData]:
    """Função de conveniência para parsing de produtos"""
    parser = ProductParser()
    return parser.parse_text(text)


if __name__ == "__main__":
    # Teste com dados de exemplo
    test_data = """
    ARGOLA CLICKER SLIM CRA ZIRC LATERAL TIT (ACX9/15/16/25)
    Cor: PVD Gold
    Pedra: Branco
    Diâmetro Interno: 6 mm
    Espessura: 1.0 mm
    Valor Uni.: R$24,90
    Quant.: x2
    Subtotal: R$49,80
    """
    
    products = parse_products(test_data)
    for p in products:
        print(p.to_dict())
