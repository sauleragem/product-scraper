"""
Módulo de histórico de produtos
Armazena produtos processados com agregação de duplicatas
"""

import json
import os
import shutil
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

from parser import ProductData
from config import OUTPUT_DIR


class ProductHistory:
    """Gerencia histórico persistente de produtos processados"""
    
    HISTORY_FILE = "product_history.json"
    IMAGES_DIR = "history_images"
    
    def __init__(self):
        self.history_path = Path(self.HISTORY_FILE)
        self.images_path = Path(OUTPUT_DIR) / self.IMAGES_DIR
        self.images_path.mkdir(parents=True, exist_ok=True)
        self._load()
    
    def _load(self):
        """Carrega histórico do disco"""
        if self.history_path.exists():
            try:
                with open(self.history_path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except:
                self.data = {"products": {}, "last_updated": None}
        else:
            self.data = {"products": {}, "last_updated": None}
    
    def _save(self):
        """Salva histórico no disco"""
        self.data["last_updated"] = datetime.now().isoformat()
        with open(self.history_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
    
    def _get_product_key(self, product: ProductData) -> str:
        """Gera chave única para o produto (SKU preferido, senão nome)"""
        if product.sku:
            return f"sku:{product.sku}"
        elif product.nome:
            # Normaliza nome para criar chave
            return f"nome:{product.nome.lower().strip()}"
        else:
            return f"unknown:{hash(str(product.to_dict()))}"
    
    def add_products(self, products: List[ProductData], source_site: str = ""):
        """
        Adiciona produtos ao histórico
        Duplicatas são agregadas (soma quantidade, mantém preço unitário)
        """
        for product in products:
            key = self._get_product_key(product)
            
            if key in self.data["products"]:
                # Produto já existe - agregar
                existing = self.data["products"][key]
                existing["quantidade"] += product.quantidade
                existing["subtotal"] = existing["quantidade"] * existing["preco_unitario"]
                
                # Mantém imagens se não tinha antes
                if not existing.get("imagens") and product.imagens:
                    existing["imagens"] = product.imagens
                    
            else:
                # Novo produto
                self.data["products"][key] = {
                    "nome": product.nome,
                    "sku": product.sku,
                    "variacao": {
                        "cor": product.cor,
                        "pedra": product.pedra,
                        "diametro": product.diametro,
                        "espessura": product.espessura,
                        "tamanho": product.tamanho
                    },
                    "preco_unitario": product.preco_unitario,
                    "quantidade": product.quantidade,
                    "subtotal": product.subtotal,
                    "descricao": product.descricao,
                    "url": product.url,
                    "imagens": product.imagens if isinstance(product.imagens, list) else [],
                    "site": source_site,
                    "added_at": datetime.now().isoformat()
                }
        
        self._save()
    
    def get_all(self) -> List[Dict]:
        """Retorna todos os produtos agregados"""
        products = []
        for key, data in self.data["products"].items():
            product = data.copy()
            product["key"] = key
            products.append(product)
        
        # Ordena por nome
        products.sort(key=lambda p: (p.get("nome") or "").lower())
        return products
    
    def get_summary(self) -> Dict:
        """Retorna resumo do histórico"""
        products = self.get_all()
        total_items = sum(p["quantidade"] for p in products)
        total_value = sum(p.get("subtotal", 0) for p in products)
        
        return {
            "total_products": len(products),
            "total_items": total_items,
            "total_value": total_value,
            "last_updated": self.data.get("last_updated")
        }
    
    def clear(self):
        """Limpa todo o histórico"""
        self.data = {"products": {}, "last_updated": None}
        self._save()
        
        # Limpa imagens do histórico
        if self.images_path.exists():
            shutil.rmtree(self.images_path)
            self.images_path.mkdir(parents=True, exist_ok=True)
    
    def export_zip(self, filename: str = "historico_completo.zip") -> Path:
        """Exporta histórico completo em ZIP"""
        import tempfile
        import requests
        
        # Cria diretório temporário para montar o ZIP
        temp_dir = Path(tempfile.mkdtemp())
        
        try:
            products = self.get_all()
            
            # Salva JSON resumo
            summary = {
                "total_produtos": len(products),
                "total_itens": sum(p["quantidade"] for p in products),
                "valor_total": sum(p.get("subtotal", 0) for p in products),
                "produtos": products
            }
            
            with open(temp_dir / "resumo_historico.json", "w", encoding="utf-8") as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)
            
            # Salva CSV
            self._export_csv(products, temp_dir / "resumo_historico.csv")
            
            # Baixa imagens para cada produto
            for product in products:
                if product.get("imagens"):
                    product_folder = temp_dir / self._normalize_folder_name(product)
                    product_folder.mkdir(exist_ok=True)
                    
                    # Salva JSON do produto
                    with open(product_folder / "produto.json", "w", encoding="utf-8") as f:
                        json.dump(product, f, ensure_ascii=False, indent=2)
                    
                    # Baixa imagens
                    for i, img_url in enumerate(product["imagens"], 1):
                        if img_url.startswith("http"):
                            try:
                                response = requests.get(img_url, timeout=30)
                                if response.status_code == 200:
                                    ext = os.path.splitext(img_url.split("?")[0])[1] or ".jpg"
                                    img_path = product_folder / f"imagem_{i:02d}{ext}"
                                    with open(img_path, "wb") as f:
                                        f.write(response.content)
                            except:
                                pass
            
            # Cria ZIP
            zip_base = Path(OUTPUT_DIR) / filename.replace(".zip", "")
            shutil.make_archive(str(zip_base), 'zip', temp_dir)
            
            return Path(f"{zip_base}.zip")
            
        finally:
            # Limpa temp
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    def _normalize_folder_name(self, product: Dict) -> str:
        """Normaliza nome para pasta"""
        import re
        name = product.get("sku") or product.get("nome") or "produto"
        name = re.sub(r'[<>:"/\\|?*]', '', name)
        name = re.sub(r'[\s/]+', '-', name)
        return name[:50].strip('-')
    
    def _export_csv(self, products: List[Dict], path: Path):
        """Exporta produtos para CSV"""
        import csv
        
        headers = ["SKU", "Nome", "Cor", "Tamanho", "Preço Unit.", "Quantidade", "Subtotal", "Site"]
        
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            
            for p in products:
                var = p.get("variacao", {})
                writer.writerow([
                    p.get("sku", ""),
                    p.get("nome", ""),
                    var.get("cor", ""),
                    var.get("tamanho", ""),
                    f"R$ {p.get('preco_unitario', 0):.2f}",
                    p.get("quantidade", 0),
                    f"R$ {p.get('subtotal', 0):.2f}",
                    p.get("site", "")
                ])


# Singleton instance
_history_instance = None

def get_history() -> ProductHistory:
    """Retorna instância singleton do histórico"""
    global _history_instance
    if _history_instance is None:
        _history_instance = ProductHistory()
    return _history_instance
