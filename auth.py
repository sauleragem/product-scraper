"""
Módulo de autenticação para sites com login
Usa Playwright para automação de browser
"""

import json
import os
from pathlib import Path
from typing import Optional

from playwright.async_api import async_playwright, Browser, BrowserContext, Page

from config import SITES_CONFIG, DEFAULT_SITE, COOKIES_FILE


class AuthManager:
    """Gerencia autenticação e sessões de browser (Async)"""
    
    def __init__(self, config: dict = None, site_key: str = None):
        self.config = config or SITES_CONFIG[DEFAULT_SITE]
        # Make cookies site-specific to avoid cross-site authentication issues
        site_id = site_key or "default"
        self.cookies_path = Path(f".session_cookies_{site_id}.json")
        self.site_key = site_key
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self._logged_in = False
        print(f"[AuthManager] Initialized for site: {site_id}, cookies: {self.cookies_path}")
    
    async def start(self, headless: bool = True):
        """Inicia o browser"""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=headless)
        
        # Tenta carregar cookies salvos
        if self.cookies_path.exists():
            self.context = await self.browser.new_context(
                storage_state=str(self.cookies_path)
            )
        else:
            self.context = await self.browser.new_context()
        
        self.page = await self.context.new_page()
    
    async def login(self, username: str, password: str) -> bool:
        """
        Realiza login no site
        Retorna True se bem-sucedido
        """
        if not self.page:
            await self.start()
        
        try:
            # Navega para página de login
            await self.page.goto(self.config["login_url"], timeout=60000)
            await self.page.wait_for_load_state("domcontentloaded")
            
            # Verifica se já está logado
            if await self._check_logged_in():
                self._logged_in = True
                return True
            
            # Preenche formulário de login
            selectors = self.config["selectors"]
            
            await self.page.fill(selectors["username_field"], username)
            await self.page.fill(selectors["password_field"], password)
            await self.page.click(selectors["login_button"])
            
            # Aguarda resposta
            await self.page.wait_for_load_state("networkidle")
            await self.page.wait_for_timeout(self.config["delays"]["after_login"] * 1000)
            
            # Verifica sucesso
            if await self._check_logged_in():
                await self._save_session()
                self._logged_in = True
                return True
            
            return False
            
        except Exception as e:
            print(f"Erro no login: {e}")
            return False
    
    async def _check_logged_in(self) -> bool:
        """Verifica se está logado"""
        try:
            success_selector = self.config["selectors"]["login_success"]
            return await self.page.locator(success_selector).count() > 0
        except:
            return False
    
    async def _save_session(self):
        """Salva cookies para sessão persistente"""
        try:
            await self.context.storage_state(path=str(self.cookies_path))
        except Exception as e:
            print(f"Erro ao salvar sessão: {e}")
    
    def is_logged_in(self) -> bool:
        """Retorna status de login"""
        return self._logged_in
    
    def get_page(self) -> Optional[Page]:
        """Retorna página atual do browser"""
        return self.page
    
    async def navigate(self, url: str) -> bool:
        """Navega para uma URL"""
        if not self.page:
            return False
        
        try:
            await self.page.goto(url, timeout=60000)
            await self.page.wait_for_load_state("domcontentloaded")
            return True
        except Exception as e:
            print(f"Erro ao navegar: {e}")
            return False
    
    async def get_html(self) -> str:
        """Retorna HTML da página atual"""
        if self.page:
            return await self.page.content()
        return ""
    
    async def close(self):
        """Fecha browser e limpa recursos"""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
    
    async def __aenter__(self):
        await self.start()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()



if __name__ == "__main__":
    # Teste básico
    with AuthManager() as auth:
        print("Browser iniciado")
        print(f"Cookies existentes: {auth.cookies_path.exists()}")
