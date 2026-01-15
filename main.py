#!/usr/bin/env python3
"""
Product Scraper - Aplicação de raspagem de dados de produtos
Suporta sites com autenticação como mypiercing.com.br
"""

import sys
from typing import List

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from parser import parse_products, ProductData
from auth import AuthManager
from scraper import ProductScraper
from storage import ProductStorage


console = Console()


def show_banner():
    """Exibe banner do aplicativo"""
    banner = """
╔═══════════════════════════════════════════════════════════╗
║                   PRODUCT SCRAPER                         ║
║          Raspagem de Dados com Autenticação               ║
╚═══════════════════════════════════════════════════════════╝
    """
    console.print(Panel(banner, style="bold cyan"))


def get_credentials() -> tuple:
    """Solicita credenciais do usuário"""
    console.print("\n[yellow]📧 Credenciais de Login[/yellow]")
    username = Prompt.ask("Email/Usuário")
    password = Prompt.ask("Senha", password=True)
    return username, password


def get_product_input() -> str:
    """Solicita input de produtos do usuário"""
    console.print("\n[yellow]📦 Dados dos Produtos[/yellow]")
    console.print("Cole os dados dos produtos (formatos aceitos: tabela, SKUs, URLs)")
    console.print("Pressione [bold]Enter duas vezes[/bold] para finalizar:\n")
    
    lines = []
    empty_count = 0
    
    while True:
        try:
            line = input()
            if line == "":
                empty_count += 1
                if empty_count >= 2:
                    break
            else:
                empty_count = 0
            lines.append(line)
        except EOFError:
            break
    
    return "\n".join(lines)


def show_products_table(products: List[ProductData]):
    """Exibe tabela com produtos detectados"""
    table = Table(title="Produtos Detectados", show_header=True, header_style="bold magenta")
    
    table.add_column("Nome", style="cyan", max_width=40)
    table.add_column("SKU", style="green")
    table.add_column("Cor", style="yellow")
    table.add_column("Preço", justify="right", style="red")
    table.add_column("Qtd", justify="right")
    table.add_column("Subtotal", justify="right", style="bold red")
    
    total = 0
    for p in products:
        nome = p.nome[:38] + "..." if len(p.nome) > 40 else p.nome
        table.add_row(
            nome,
            p.sku or "-",
            p.cor or "-",
            f"R$ {p.preco_unitario:.2f}" if p.preco_unitario > 0 else "-",
            str(p.quantidade),
            f"R$ {p.subtotal:.2f}" if p.subtotal > 0 else "-"
        )
        total += p.subtotal
    
    console.print(table)
    if total > 0:
        console.print(f"\n[bold green]Total: R$ {total:.2f}[/bold green]")


import asyncio

async def main():
    """Função principal (Async)"""
    show_banner()
    
    # 1. Pegar dados dos produtos
    product_input = get_product_input()
    
    if not product_input.strip():
        console.print("[red]Nenhum dado informado. Saindo...[/red]")
        return
    
    # 2. Parse dos dados
    with console.status("[bold green]Analisando dados..."):
        products = parse_products(product_input)
    
    if not products:
        console.print("[red]Nenhum produto encontrado nos dados informados.[/red]")
        return
    
    console.print(f"\n[green]✓ {len(products)} produto(s) encontrado(s)[/green]")
    show_products_table(products)
    
    # 3. Perguntar se quer buscar dados adicionais no site
    fetch_details = Confirm.ask(
        "\nBuscar informações adicionais no site (descrição, imagens)?",
        default=True
    )
    
    storage = ProductStorage()
    
    if fetch_details:
        # 4. Login
        username, password = get_credentials()
        
        async with AuthManager() as auth:
            with console.status("[bold green]Fazendo login..."):
                await auth.start(headless=True)
                success = await auth.login(username, password)
            
            if not success:
                console.print("[red]✗ Falha no login. Verifique suas credenciais.[/red]")
                console.print("[yellow]Salvando dados sem informações adicionais...[/yellow]")
            else:
                console.print("[green]✓ Login realizado com sucesso![/green]")
                
                # 5. Scraping
                scraper = ProductScraper(auth)
                
                with Progress(
                    SpinnerColumn(),
                    TextColumn("[progress.description]{task.description}"),
                    console=console,
                ) as progress:
                    task = progress.add_task("Buscando dados dos produtos...", total=len(products))
                    
                    enriched_products = []
                    for i, product in enumerate(products, 1):
                        progress.update(task, description=f"Produto {i}/{len(products)}: {product.nome[:30] or product.sku or 'Buscando...'}")
                        enriched = await scraper.scrape_product(product)
                        enriched_products.append(enriched)
                        progress.advance(task)
                    
                    products = enriched_products
    
    # 6. Salvar produtos
    download_images = fetch_details and Confirm.ask("Baixar imagens dos produtos?", default=True)
    
    with console.status("[bold green]Salvando produtos..."):
        folders = storage.save_products(products, download_images=download_images)
        csv_path = storage.export_csv(products)
        json_path = storage.export_json(products)
    
    # 7. Resumo final
    console.print("\n[bold green]═══ CONCLUÍDO ═══[/bold green]")
    console.print(f"✓ {len(products)} produtos salvos")
    console.print(f"📁 Pastas criadas em: [cyan]{storage.output_dir}[/cyan]")
    console.print(f"📄 Resumo CSV: [cyan]{csv_path}[/cyan]")
    console.print(f"📄 Resumo JSON: [cyan]{json_path}[/cyan]")
    
    # Lista pastas criadas
    console.print("\n[yellow]Produtos organizados:[/yellow]")
    for folder in folders:
        console.print(f"  📂 {folder.name}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Operação cancelada pelo usuário.[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"\n[red]Erro: {e}[/red]")
        import traceback
        traceback.print_exc()
        sys.exit(1)

