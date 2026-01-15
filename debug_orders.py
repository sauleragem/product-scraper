"""
Debug script to capture order page HTML for selector analysis
"""
import asyncio
from auth import AuthManager
from config import SITES_CONFIG
from credentials import SITE_CREDENTIALS

async def debug_order_page():
    site = "angel"
    config = SITES_CONFIG[site]
    creds = SITE_CREDENTIALS[site]
    
    print(f"Connecting to {config['name']}...")
    
    async with AuthManager(config=config, site_key=site) as auth:
        await auth.start(headless=True)
        success = await auth.login(creds["username"], creds["password"])
        
        if not success:
            print("Login failed!")
            return
        
        print("Login successful!")
        
        # Navigate to orders page
        orders_url = config.get("orders_url", "")
        print(f"Navigating to: {orders_url}")
        
        if await auth.navigate(orders_url):
            html = await auth.get_html()
            
            # Save orders list HTML
            with open("debug_orders_list.html", "w") as f:
                f.write(html)
            print("Saved debug_orders_list.html")
            
            # Try to find first order link
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "html.parser")
            
            # Look for order links
            order_links = soup.select("a[href*='pedido'], a[href*='/conta/']")
            print(f"Found {len(order_links)} potential order links")
            
            for link in order_links[:3]:
                print(f"  - {link.get('href')}: {link.get_text(strip=True)[:50]}")
            
            # Navigate to first order if found
            if order_links:
                first_order = order_links[0].get('href')
                if not first_order.startswith('http'):
                    first_order = config['base_url'] + first_order
                
                print(f"\nNavigating to first order: {first_order}")
                if await auth.navigate(first_order):
                    order_html = await auth.get_html()
                    with open("debug_order_detail.html", "w") as f:
                        f.write(order_html)
                    print("Saved debug_order_detail.html")

if __name__ == "__main__":
    asyncio.run(debug_order_page())
