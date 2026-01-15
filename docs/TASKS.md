# Task List: Web Interface Migration

- [x] Design and Plan Architecture <!-- id: 0 -->
- [x] Create Implementation Plan <!-- id: 1 -->
- [x] Backend: Setup FastAPI Project Structure <!-- id: 2 -->
    - [x] Install dependencies (`fastapi`, `uvicorn`, `python-multipart`, `aiofiles`)
    - [x] Create `server.py`
- [x] Backend: Refactor Scraping Logic for Web <!-- id: 3 -->
    - [x] Update `ProductScraper` to support progress callbacks
    - [x] Create background task manager for scraping jobs
- [x] Frontend: Create Modern Web Interface <!-- id: 4 -->
    - [x] Create `templates/index.html` (HTML structure)
    - [x] Create `static/style.css` (Modern, premium design)
    - [x] Implement client-side logic (JS) for form submission and real-time progress (SSE/WebSockets)
- [x] Backend: Implement Routes <!-- id: 5 -->
    - [x] `GET /` (Render UI)
    - [x] `POST /scrape` (Start job)
    - [x] `GET /progress/{job_id}` (Stream updates)
    - [x] `GET /download/{job_id}` (Download ZIP)
- [x] Verification and Polishing <!-- id: 6 -->
    - [x] Test with sample data
    - [x] Ensure "Stop/Cancel" functionality (optional but good)
    - [x] Verify image downloads and zip creation

# Task List: Multi-Site Expansion

- [ ] Planning and Investigation <!-- id: 7 -->
    - [ ] Inspect `angelpiercings.com.br` (Login, Search, Product Page)
    - [ ] Inspect `infinitypiercing.com.br` (Login, Search, Product Page)
    - [ ] Design configuration structure for multiple sites
- [ ] Backend: Refactor for Multi-Site Support <!-- id: 8 -->
    - [ ] Update `config.py` to hold dictionary of site configs
    - [ ] Create `secrets.py` (or similar) for credential storage
    - [ ] Update `ProductScraper` and `AuthManager` to accept `site_key`
    - [ ] Update `server.py` scraping endpoint to accept `site` parameter
- [ ] Frontend: Add Site Selection <!-- id: 9 -->
    - [ ] Add Dropdown in `index.html`
    - [ ] Remove/Hide Username/Password fields (use backend defaults)
- [ ] Implementation: Angel Piercings <!-- id: 10 -->
    - [ ] Implement specific selectors and logic
    - [ ] Verify execution
- [ ] Implementation: Infinity Piercing <!-- id: 11 -->
    - [ ] Implement specific selectors and logic
    - [ ] Verify execution
- [ ] Final Verification <!-- id: 12 -->
    - [ ] Test full flow on all supported sites
