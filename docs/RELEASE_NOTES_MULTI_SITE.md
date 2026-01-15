# Multi-Site Support Update (v2.0)

This update introduces support for scraping multiple websites using a unified interface and backend architecture.

## 1. Key Features
- **Multi-Site Support**: Now supports `Angel Piercings`, `Infinity Piercing`, and `My Piercing`.
- **Site Selector**: Frontend dropdown to switch between target websites.
- **Credential Storage**: Securely stored in `credentials.py` (not hardcoded).
- **Auto-Fill**: UI automatically fills username/password based on the selected site.

## 2. Technical Implementation

### Backend Refactoring
- **`config.py`**: Transformed from single-site constants to a dictionary-based `SITES_CONFIG`.
    - Each site has independent `base_url`, `selectors`, `search_url_template`, and `delays`.
- **`credentials.py`**: Created a separate file for sensitive data.
    - Dictionary structure matches the keys in `SITES_CONFIG`.
- **`server.py`**:
    - Updated `/api/scrape` endpoint to accept `site` parameter.
    - Dynamic loading of `AuthManager` and `ProductScraper` based on the selected site.
    - Server port changed to **8080** to ensure clean startup.
- **`auth.py` & `scraper.py`**: Adjusted to accept configuration dictionaries instead of importing global constants.

### Frontend Updates (`index.html`)
- **Site Dropdown**: Added `<select id="site">` populated dynamically from backend config.
- **Dynamic Title**: Removed hardcoded "MyPiercing" subtitle.
- **JS Logic**: Added `fillCredentials()` to listen for dropdown changes and populate inputs from `site_credentials` (passed securely via server template).

## 3. Configuration

### Adding a New Site
To add a new site, update `config.py`:
```python
SITES_CONFIG["new_site"] = {
    "name": "New Site Name",
    "base_url": "...",
    "selectors": { ... }
}
```
And add credentials in `credentials.py`.

## 4. Troubleshooting
- **Port 8000 Issues**: The server was moved to port 8080 because port 8000 had a zombie process.
- **Favicon 404**: Resolved by serving `favicon.png` explicitly at `/favicon.ico`.
