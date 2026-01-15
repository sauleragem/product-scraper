import uvicorn
import sys
import traceback
import os

LOG_FILE = "server_startup_log.txt"

def log(msg):
    with open(LOG_FILE, "a") as f:
        f.write(msg + "\n")

try:
    if os.path.exists(LOG_FILE):
        os.remove(LOG_FILE)
    
    log("Initializing custom server runner...")
    
    import server
    
    log(f"Server module imported successfully.")
    log(f"SITES_CONFIG keys: {list(server.SITES_CONFIG.keys())}")
    
    log("Starting Uvicorn on port 8000...")
    uvicorn.run(server.app, host="0.0.0.0", port=8000)

except Exception as e:
    log("CRASHED with exception:")
    log(traceback.format_exc())
