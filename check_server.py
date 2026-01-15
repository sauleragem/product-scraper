import sys
import traceback
import os

try:
    print("Importing server...")
    import server
    print("Imported server.")
    with open("server_check_result.txt", "w") as f:
        f.write("Import OK\n")
        f.write(f"SITES_CONFIG keys: {list(server.SITES_CONFIG.keys())}\n")
    print("File written.")
except Exception:
    print("Exception occurred")
    with open("server_check_result.txt", "w") as f:
        f.write("Import Failed\n")
        f.write(traceback.format_exc())
