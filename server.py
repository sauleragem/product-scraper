import asyncio
import uuid
import os
import time

from typing import Dict, Any, List
from fastapi import FastAPI, Request, BackgroundTasks, Form
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel

from config import SITES_CONFIG, OUTPUT_DIR, DEFAULT_SITE
from auth import AuthManager
from parser import parse_products
from scraper import ProductScraper
from storage import ProductStorage
from credentials import SITE_CREDENTIALS
from history import get_history
from orders import OrderScraper

app = FastAPI(title="Product Scraper Web App")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# In-memory storage for jobs
# job_id -> { "status": str, "progress": int, "total": int, "logs": [], "result_file": str }
jobs: Dict[str, Dict[str, Any]] = {}

class ScrapeRequest(BaseModel):
    username: str
    password: str
    product_data: str
    site: str

async def process_scraping_job(job_id: str, username: str, password: str, product_data: str, site: str):
    """Background task to run the scraping process"""
    jobs[job_id]["status"] = "running"
    jobs[job_id]["logs"].append("Iniciando análise de dados...")
    
    # Select config
    site_config = SITES_CONFIG.get(site, SITES_CONFIG[DEFAULT_SITE])
    site_name = site_config["name"]
    jobs[job_id]["logs"].append(f"Site selecionado: {site_name}")

    try:
        # 1. Parse Input
        products = parse_products(product_data)
        if not products:
            jobs[job_id]["status"] = "error"
            jobs[job_id]["logs"].append("Nenhum produto identificado no texto.")
            return

        jobs[job_id]["total"] = len(products)
        jobs[job_id]["logs"].append(f"Identificados {len(products)} produtos.")
        
        # 2. Login
        jobs[job_id]["logs"].append(f"Realizando login no {site_name}...")
        jobs[job_id]["logs"].append(f"[DEBUG] Base URL: {site_config['base_url']}")
        async with AuthManager(config=site_config, site_key=site) as auth:
            # Override config if needed, but usually default is fine
            await auth.start(headless=True)
            success = await auth.login(username, password)
            
            if not success:
                jobs[job_id]["status"] = "error"
                jobs[job_id]["logs"].append("Falha no login. Verifique as credenciais.")
                return
            
            jobs[job_id]["logs"].append("Login realizado com sucesso!")
            
            # 3. Scraping with progress
            scraper = ProductScraper(auth, config=site_config)
            
            async def progress_callback(current, total, msg):
                jobs[job_id]["progress"] = current
                jobs[job_id]["logs"].append(msg)
                # Keep only last 50 logs to save memory if list is huge
                if len(jobs[job_id]["logs"]) > 100:
                    jobs[job_id]["logs"] = jobs[job_id]["logs"][-100:]
            
            enriched_products = await scraper.scrape_products(products, progress_callback)
            
            # 4. Save and Zip
            jobs[job_id]["logs"].append("Salvando arquivos e baixando imagens...")
            storage = ProductStorage(job_id=job_id)  # Each job gets its own folder
            storage.save_products(enriched_products, download_images=True)
            
            storage.export_csv(enriched_products)
            storage.export_json(enriched_products)
            
            jobs[job_id]["logs"].append("Gerando arquivo ZIP...")
            zip_path = storage.create_zip(enriched_products, filename=f"extracao_{job_id}.zip")
            
            # Save to history for future reference
            jobs[job_id]["logs"].append("Salvando no histórico...")
            history = get_history()
            history.add_products(enriched_products, source_site=site_name)
            
            jobs[job_id]["result_file"] = str(zip_path)
            jobs[job_id]["status"] = "completed"
            jobs[job_id]["progress"] = len(products)
            jobs[job_id]["logs"].append("Concluído com sucesso!")

    except Exception as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["logs"].append(f"Erro inesperado: {str(e)}")
        import traceback
        traceback.print_exc()

@app.get("/")
async def index(request: Request):
    return templates.TemplateResponse("index.html", {
        "request": request,
        "sites": SITES_CONFIG,
        "default_site": DEFAULT_SITE,
        "credentials": SITE_CREDENTIALS
    })

@app.get("/favicon.ico")
async def favicon():
    return FileResponse("static/favicon.png")

@app.post("/api/scrape")
async def start_scrape(
    background_tasks: BackgroundTasks,
    username: str = Form(...),
    password: str = Form(...),
    product_data: str = Form(...),
    site: str = Form(...)
):
    job_id = str(uuid.uuid4())[:8]
    jobs[job_id] = {
        "status": "pending",
        "progress": 0,
        "total": 0,
        "logs": [],
        "result_file": None
    }
    
    background_tasks.add_task(process_scraping_job, job_id, username, password, product_data, site)
    
    return {"job_id": job_id, "message": "Job started"}

@app.get("/api/progress/{job_id}")
async def get_progress(job_id: str):
    if job_id not in jobs:
        return JSONResponse(status_code=404, content={"message": "Job not found"})
    return jobs[job_id]

@app.get("/api/download/{job_id}")
async def download_result(job_id: str):
    if job_id not in jobs or not jobs[job_id]["result_file"]:
        return JSONResponse(status_code=404, content={"message": "File not found"})
    
    return FileResponse(
        jobs[job_id]["result_file"], 
        filename=os.path.basename(jobs[job_id]["result_file"]),
        media_type="application/zip"
    )

# ============ HISTORY ENDPOINTS ============

@app.get("/history")
async def history_page(request: Request):
    """Página de histórico de produtos"""
    history = get_history()
    products = history.get_all()
    summary = history.get_summary()
    
    return templates.TemplateResponse("history.html", {
        "request": request,
        "products": products,
        "summary": summary
    })

@app.get("/api/history")
async def get_history_api():
    """Retorna lista de produtos do histórico"""
    history = get_history()
    return {
        "products": history.get_all(),
        "summary": history.get_summary()
    }

@app.delete("/api/history")
async def clear_history_api():
    """Limpa todo o histórico"""
    history = get_history()
    history.clear()
    return {"message": "Histórico limpo com sucesso"}

@app.get("/api/history/export")
async def export_history():
    """Exporta histórico completo como ZIP"""
    history = get_history()
    
    if not history.get_all():
        return JSONResponse(status_code=404, content={"message": "Histórico vazio"})
    
    zip_path = history.export_zip()
    return FileResponse(
        str(zip_path),
        filename="historico_completo.zip",
        media_type="application/zip"
    )

# ============ ORDER FETCHING ENDPOINTS ============

async def process_fetch_orders_job(job_id: str, username: str, password: str, site: str):
    """Background task to fetch all orders from a site"""
    jobs[job_id]["status"] = "running"
    jobs[job_id]["logs"].append("Iniciando busca de pedidos...")
    
    site_config = SITES_CONFIG.get(site)
    if not site_config:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["logs"].append(f"Site '{site}' não encontrado")
        return
    
    site_name = site_config["name"]
    jobs[job_id]["logs"].append(f"Site selecionado: {site_name}")
    
    try:
        jobs[job_id]["logs"].append(f"Realizando login no {site_name}...")
        
        async with AuthManager(config=site_config, site_key=site) as auth:
            await auth.start(headless=True)
            success = await auth.login(username, password)
            
            if not success:
                jobs[job_id]["status"] = "error"
                jobs[job_id]["logs"].append("Falha no login. Verifique as credenciais.")
                return
            
            jobs[job_id]["logs"].append("Login realizado com sucesso!")
            jobs[job_id]["logs"].append("Acessando histórico de pedidos...")
            
            # Create order scraper
            order_scraper = OrderScraper(auth, config=site_config)
            
            async def progress_callback(current, total, msg):
                jobs[job_id]["progress"] = current
                jobs[job_id]["total"] = total
                jobs[job_id]["logs"].append(msg)
                if len(jobs[job_id]["logs"]) > 100:
                    jobs[job_id]["logs"] = jobs[job_id]["logs"][-100:]
            
            # Fetch all orders
            products = await order_scraper.fetch_all_orders(progress_callback)
            
            if products:
                jobs[job_id]["logs"].append(f"Salvando {len(products)} produtos no histórico...")
                history = get_history()
                history.add_products(products, source_site=site_name)
                jobs[job_id]["logs"].append(f"✅ {len(products)} produtos adicionados ao histórico!")
            else:
                jobs[job_id]["logs"].append("Nenhum produto encontrado nos pedidos.")
            
            jobs[job_id]["status"] = "completed"
            jobs[job_id]["logs"].append("Busca de pedidos concluída!")
    
    except Exception as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["logs"].append(f"Erro: {str(e)}")
        import traceback
        traceback.print_exc()

@app.post("/api/fetch-orders")
async def start_fetch_orders(
    background_tasks: BackgroundTasks,
    username: str = Form(...),
    password: str = Form(...),
    site: str = Form(...)
):
    """Inicia job para buscar todos os pedidos de um site"""
    job_id = str(uuid.uuid4())[:8]
    jobs[job_id] = {
        "status": "pending",
        "progress": 0,
        "total": 0,
        "logs": [],
        "result_file": None
    }
    
    background_tasks.add_task(process_fetch_orders_job, job_id, username, password, site)
    
    return {"job_id": job_id, "message": "Fetch orders job started"}

if __name__ == "__main__":
    import uvicorn
    # Create static/templates dirs if not exist
    os.makedirs("static", exist_ok=True)
    os.makedirs("templates", exist_ok=True)
    
    with open("debug_startup.txt", "w") as f:
        f.write(f"Startup at {time.time()}\n")
        f.write(f"Sites: {list(SITES_CONFIG.keys())}\n")
    
    print("Iniciando servidor em http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
