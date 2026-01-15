"""
Módulo de armazenamento para organização de produtos
Cria pastas por produto e salva dados/imagens
"""

import csv
import json
import os
import re
from pathlib import Path
from typing import List
from urllib.parse import urlparse

import requests

from config import OUTPUT_DIR
from parser import ProductData


class ProductStorage:
    """Gerencia armazenamento de produtos em disco"""
    
    def __init__(self, output_dir: str = None, job_id: str = None):
        # Base output directory
        base_dir = Path(output_dir or OUTPUT_DIR)
        base_dir.mkdir(parents=True, exist_ok=True)
        
        # If job_id provided, create a job-specific subfolder
        if job_id:
            self.output_dir = base_dir / f"job_{job_id}"
            self.job_id = job_id
        else:
            self.output_dir = base_dir
            self.job_id = None
        
        self.output_dir.mkdir(parents=True, exist_ok=True)
        print(f"[ProductStorage] Output directory: {self.output_dir}")
    
    def _normalize_name(self, name: str) -> str:
        """Normaliza nome para uso em pasta"""
        # Remove caracteres especiais
        name = re.sub(r'[<>:"/\\|?*]', '', name)
        # Substitui espaços e barras por hífen
        name = re.sub(r'[\s/]+', '-', name)
        # Remove hífens duplicados
        name = re.sub(r'-+', '-', name)
        # Limita tamanho
        return name[:50].strip('-')
    
    def _get_product_folder(self, product: ProductData) -> Path:
        """Retorna caminho da pasta do produto"""
        # Usa SKU + nome ou só nome
        if product.sku:
            sku_clean = self._normalize_name(product.sku)
            name_clean = self._normalize_name(product.nome) if product.nome else ""
            folder_name = f"{sku_clean}_{name_clean}" if name_clean else sku_clean
        else:
            folder_name = self._normalize_name(product.nome) or "produto_sem_nome"
        
        folder = self.output_dir / folder_name
        folder.mkdir(parents=True, exist_ok=True)
        return folder
    
    def save_product(self, product: ProductData, download_images: bool = True) -> Path:
        """
        Salva produto em pasta própria
        Retorna caminho da pasta
        """
        folder = self._get_product_folder(product)
        
        # Salva JSON
        json_path = folder / "produto.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(product.to_dict(), f, ensure_ascii=False, indent=2)
        
        # Download de imagens
        if download_images and product.imagens:
            self._download_images(product, folder)
        
        return folder
    
    def _download_images(self, product: ProductData, folder: Path):
        """Baixa imagens do produto"""
        downloaded = []
        
        for i, url in enumerate(product.imagens, 1):
            try:
                # Determina extensão
                parsed = urlparse(url)
                path = parsed.path
                ext = os.path.splitext(path)[1] or ".jpg"
                
                # Nome do arquivo
                filename = f"imagem_{i:02d}{ext}"
                filepath = folder / filename
                
                # Download
                response = requests.get(url, timeout=30)
                response.raise_for_status()
                
                with open(filepath, "wb") as f:
                    f.write(response.content)
                
                downloaded.append(filename)
                
            except Exception as e:
                print(f"Erro ao baixar imagem {url}: {e}")
        
        # Atualiza lista de imagens com nomes locais
        product.imagens = downloaded
    
    def save_products(self, products: List[ProductData], download_images: bool = True) -> List[Path]:
        """Salva lista de produtos"""
        folders = []
        for product in products:
            folder = self.save_product(product, download_images)
            folders.append(folder)
        return folders
    
    def export_csv(self, products: List[ProductData], filename: str = "resumo_pedido.csv"):
        """Exporta resumo de produtos em CSV"""
        csv_path = self.output_dir / filename
        
        headers = [
            "Nome", "SKU", "Cor", "Pedra", "Diâmetro", "Espessura", 
            "Tamanho", "Preço Unitário", "Quantidade", "Subtotal", "URL"
        ]
        
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            
            for p in products:
                writer.writerow([
                    p.nome, p.sku, p.cor, p.pedra, p.diametro, p.espessura,
                    p.tamanho, f"R$ {p.preco_unitario:.2f}", p.quantidade,
                    f"R$ {p.subtotal:.2f}", p.url
                ])
        
        return csv_path
    
    def export_json(self, products: List[ProductData], filename: str = "resumo_pedido.json"):
        """Exporta resumo de produtos em JSON"""
        json_path = self.output_dir / filename
        
        data = {
            "total_produtos": len(products),
            "valor_total": sum(p.subtotal for p in products),
            "produtos": [p.to_dict() for p in products]
        }
        
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        return json_path
    
    def create_zip(self, products: List[ProductData], filename: str = "produtos.zip") -> Path:
        """Cria um arquivo ZIP com todas as pastas dos produtos processados"""
        import shutil
        
        # Put zip file in the parent directory (not inside job folder)
        if self.job_id:
            zip_path = self.output_dir.parent / filename
        else:
            zip_path = self.output_dir / filename
        
        # Remove extensão .zip se o usuario colocou, pois make_archive coloca auto
        base_name = str(zip_path).replace(".zip", "")
        
        # Limpar zips antigos com mesmo nome
        if zip_path.exists():
            try:
                os.remove(zip_path)
            except:
                pass
                
        # Zip only the current job's output directory
        shutil.make_archive(base_name, 'zip', self.output_dir)
        print(f"[ProductStorage] Created ZIP: {base_name}.zip")
        return Path(f"{base_name}.zip")


if __name__ == "__main__":
    # Teste básico
    from parser import ProductData
    
    product = ProductData(
        nome="ARGOLA CLICKER SLIM",
        sku="ACX9/15/16/25",
        cor="PVD Gold",
        pedra="Branco",
        preco_unitario=24.90,
        quantidade=2,
        subtotal=49.80
    )
    
    storage = ProductStorage()
    folder = storage.save_product(product, download_images=False)
    print(f"Produto salvo em: {folder}")
