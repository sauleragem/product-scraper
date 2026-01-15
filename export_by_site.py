"""
Script para exportar produtos do histórico organizados por site
Cria pastas separadas para cada site com JSONs e baixa imagens
"""

import json
import os
import requests
import re
from pathlib import Path

def sanitize_filename(name):
    """Remove caracteres inválidos do nome do arquivo"""
    name = re.sub(r'[<>:"/\\|?*]', '', name)
    name = name.replace(' ', '_')
    return name[:100]

def export_by_site():
    # Load history
    history_file = Path("product_history.json")
    if not history_file.exists():
        print("Arquivo product_history.json não encontrado!")
        return
    
    with open(history_file) as f:
        data = json.load(f)
    
    products = data.get("products", {})
    print(f"Total produtos no histórico: {len(products)}")
    
    # Group by site
    by_site = {}
    for key, product in products.items():
        site = product.get("site", "unknown")
        if site not in by_site:
            by_site[site] = []
        by_site[site].append(product)
    
    print(f"\nProdutos por site:")
    for site, prods in by_site.items():
        print(f"  {site}: {len(prods)} produtos")
    
    # Create folders and export
    base_dir = Path("produtos")
    base_dir.mkdir(exist_ok=True)
    
    for site, products in by_site.items():
        site_folder = base_dir / sanitize_filename(site)
        site_folder.mkdir(exist_ok=True)
        
        print(f"\n=== Exportando {site} ===")
        
        for i, product in enumerate(products, 1):
            name = product.get("nome", "produto")
            safe_name = sanitize_filename(name)
            product_folder = site_folder / f"{i:03d}_{safe_name}"
            product_folder.mkdir(exist_ok=True)
            
            # Save JSON
            json_file = product_folder / "produto.json"
            with open(json_file, "w", encoding="utf-8") as f:
                json.dump(product, f, ensure_ascii=False, indent=2)
            
            # Download images
            images = product.get("imagens", [])
            for j, img_url in enumerate(images[:3], 1):  # Max 3 images
                if img_url and img_url.startswith("http"):
                    try:
                        ext = Path(img_url.split("?")[0]).suffix or ".jpg"
                        img_file = product_folder / f"imagem_{j}{ext}"
                        response = requests.get(img_url, timeout=10)
                        if response.status_code == 200:
                            with open(img_file, "wb") as f:
                                f.write(response.content)
                    except Exception as e:
                        print(f"  Erro ao baixar imagem: {e}")
            
            if i % 20 == 0:
                print(f"  {i}/{len(products)} produtos exportados...")
        
        print(f"  ✅ {len(products)} produtos exportados para {site_folder}")
    
    # Summary
    print(f"\n=== Exportação concluída! ===")
    print(f"Pasta: {base_dir.absolute()}")

if __name__ == "__main__":
    export_by_site()
