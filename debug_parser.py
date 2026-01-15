from parser import ProductParser, ProductData
from typing import List
import re

data = """
LBT FLOR MINI 3.5MM ZIRC TIT (CX13)
Cor:
Natural

Pedra:
Branco

Espessura x Comprimento:
1.2 x 8 mm

1	R$29,00
LBT FLOR MINI 3.5MM ZIRC TIT (CX13)
Cor:
PVD Gold

Pedra:
Branco

Espessura x Comprimento:
1.2 x 8 mm

1	R$29,00
LBT PIN.P TRILLION CZ TIT (PCX8)
Cor:
Natural

Pedra:
Branco

Espessura x Comprimento x Diâmetro:
1.2x8x2.5

3	R$69,00
LBT PIN.P TRILLION CZ TIT (PCX8)
Cor:
PVD Gold

Pedra:
Branco

Espessura x Comprimento x Diâmetro:
1.2x8x2.5

4	R$108,00
HASTE LBT TIT R/I
Cor:
Natural

Espessura x Comprimento:
1.6 x 8 mm

3	R$15,00
HASTE LBT TIT R/I
Cor:
Natural

Espessura x Comprimento:
1.6 x 10 mm

4	R$20,00
ARGOLA CLICKER D CRA ZIRC TIT (ACX19)
Cor:
Natural

Diâmetro Interno:
8 mm

Espessura:
1.2 mm

3	R$102,00
ARGOLA CLICKER D CRA ZIRC TIT (ACX19)
Cor:
PVD Gold

Diâmetro Interno:
8 mm

Espessura:
1.2 mm

3	R$105,00
SEGMENTO CLICKER LISO TIT
Cor:
Natural

Diâmetro Interno:
8 mm

Espessura:
0.8 mm

4	R$50,00
SEGMENTO CLICKER LISO TIT
Cor:
Natural

Diâmetro Interno:
8 mm

Espessura:
1.2 mm

6	R$75,00
ACESSORIO CRYSTAL TIT (CX5)
Cor:
PVD Gold

Pedra:
Branco

Espessura/Pedra:
1.6x4

4	R$40,00
BASE MICRO DERMAL TIT (HASTE 1.6 ROSCA 0.9) - V2	5	R$60,00
HASTE UMBIGO TIT EXTRA (HASTE 1.6 ROSCA 0.9)
Cor:
Natural

Espessura x Comprimento:
1.6X12 (ROSCA 0.9M)

Tipo:
HASTE DISCO

6	R$72,00
HASTE UMBIGO TIT EXTRA (HASTE 1.6 ROSCA 0.9)
Cor:
PVD Gold

Espessura x Comprimento:
1.6X12 (ROSCA 0.9M)

Tipo:
HASTE DISCO

3	R$45,00
BNN TIT FLAT ZIRC R/I (UCX4)
Cor:
Natural

Pedra:
Branco

Tamanho:
1.6x10x4/6

5	R$115,00
BNN BASICA ZIRCONIA TIT
Cor:
Natural

Fecho:
ROSCA INTERNA

Tamanho:
1.6x10x4/6

3	R$45,00
Agulha Americana Reta Caixa 100un - 16G (1.2mm)	1	R$99,00
LBT ZIRC GARRA TIT R/I
Cor:
Natural

Pedra:
Azul Escuro

Espessura x Comprimento x Diâmetro:
1.2x8x2.5

2	R$25,80
LBT ZIRC GARRA TIT R/I
Cor:
Natural

Pedra:
Branco

Espessura x Comprimento x Diâmetro:
1.2x8x3

4	R$51,60
LBT ZIRC GARRA TIT R/I
Cor:
PVD Gold

Pedra:
Branco

Espessura x Comprimento x Diâmetro:
1.2x8x3

4	R$54,00
LBT ZIRC SEM GARRA TIT R/I
Espessura x Comprimento x Diâmetro:
1.2x6x2

Cor:
Natural

4	R$51,60
LBT ZIRC SEM GARRA TIT R/I
Espessura x Comprimento x Diâmetro:
1.2x6x3

Cor:
Natural

6	R$77,40
ACESSORIO CRYSTAL TIT (CX5)
Cor:
PVD Gold

Pedra:
Branco

Espessura/Pedra:
1.6x5

2	R$20,00
ARGOLA CLICKER SLIM CRA ZIRC LATERAL TIT (ACX9/15/16/25)
Cor:
PVD Gold

Pedra:
Branco

Diâmetro Interno:
10 mm

Espessura:
1.2 mm

2	R$76,00
ARGOLA CLICKER SLIM CRA ZIRC LATERAL TIT (ACX9/15/16/25)
Cor:
PVD Gold

Pedra:
Branco

Diâmetro Interno:
12 mm

Espessura:
1.2 mm

2	R$76,00
HASTE LBT PIN PUSH TIT
Cor:
Natural

Espessura x Comprimento:
1.0 x 6 mm

3	R$17,40
HASTE LBT PIN PUSH TIT
Cor:
PVD Gold

Espessura x Comprimento:
1.0 x 5 mm

5	R$37,50
"""

class ImprovedParser(ProductParser):
    def _parse_table_format(self, text: str) -> List[ProductData]:
        products = []
        
        # Regex mais flexivel para encontrar "Quantidade R$ Preço"
        # Aceita quebra de linha, espaços ou tabs antes do número
        # pattern = re.compile(r'(?:\n|\t|\s|^)(\d+)\s+R\$\s*([\d.,]+)')
        
        # Na verdade, como estamos procurando o final do bloco, vamos focar no padrão "Digitos + R$ + Digitos"
        pattern = re.compile(r'(\d+)\s+R\$\s*([\d.,]+)')
        
        matches = list(pattern.finditer(text))
        print(f"DEBUG: Found {len(matches)} matches for price/qty pattern")
        
        last_end = 0
        for i, match in enumerate(matches):
            # O fim do match é o fim deste produto
            start, end = match.span()
            
            # O inicio do produto é o fim do anterior
            block_content = text[last_end:end]
            
            print(f"DEBUG: Block {i} length: {len(block_content)}")
            # print(f"DEBUG: Block content start: {block_content[:20]}...")
            
            # O match atual tem a qtd e preço
            qtd = match.group(1)
            preco = match.group(2)
            
            # Se o bloco for muito pequeno, pode ser cabeçalho ou lixo
            if len(block_content.strip()) > 2:
                product = self._extract_product_from_block(block_content)
                
                # Check why name might be empty
                if not product.nome:
                    print(f"DEBUG: Name missing for block {i}. Content first line: {block_content.strip().splitlines()[0]}")
                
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
        # Use a lógica original, mas com override para Nome
        product = super()._extract_product_from_block(block)
        
        # Se falhou em pegar o nome via regex, tenta pegar a primeira linha não vazia
        if not product.nome:
            lines = [l.strip() for l in block.strip().splitlines() if l.strip()]
            if lines:
                candidate = lines[0]
                # Verifica se não é um atributo (Cor:, Pedra:, etc)
                if ":" not in candidate or "Produto:" in candidate:
                    # Limpa prefixo "Produto:" se existir
                    clean_name = re.sub(r'^Produto[:\s]*', '', candidate, flags=re.IGNORECASE)
                    product.nome = clean_name
                    
        return product

parser = ImprovedParser()
products = parser.parse_text(data)

print(f"Total found: {len(products)}")
for i, p in enumerate(products):
    print(f"{i+1}. {p.nome} - {p.sku} (R$ {p.preco_unitario})")
