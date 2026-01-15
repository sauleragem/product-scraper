# Implementation Plan - Multi-Site Support

The goal is to extend the Product Scraper to support **Angel Piercings** and **Infinity Piercing**, in addition to the existing **My Piercing**. We will also move credentials to the backend to simplify the user experience.

## User Review Required

> [!IMPORTANT]
> **Credentials**: We will store credentials in a new file `credentials.py` (or directly in config) to avoid requiring them in the frontend. Confirmed by user request.
> **Site Selection**: A dropdown will be added to the UI.

## Proposed Changes

### Configuration & Credentials

#### [MODIFY] [config.py](file:///Users/saulokellys/Desktop/Python/product-scraper/config.py)
- Refactor `MYPIERCING_CONFIG` into a `SITES_CONFIG` dictionary keyed by site ID (e.g., `mypiercing`, `angel`, `infinity`).
- Each config entry will contain specific selectors for that site.

#### [NEW] [credentials.py](file:///Users/saulokellys/Desktop/Python/product-scraper/credentials.py)
- Store username/password for each site.
- `server.py` will import this to populate auth details if not provided by the user.

### Backend Refactoring

#### [MODIFY] [server.py](file:///Users/saulokellys/Desktop/Python/product-scraper/server.py)
- Update `/api/scrape` endpoint to accept `site_id`.
- Logic to pick the correct config and credentials based on `site_id`.

#### [MODIFY] [scraper.py](file:///Users/saulokellys/Desktop/Python/product-scraper/scraper.py)
- Ensure `ProductScraper` initialization respects the passed config object (already supported, just need to ensure correct passing).
- If sites have vastly different HTML structures, we might need specific scraper subclasses or strategy pattern. *Investigation needed.*

#### [MODIFY] [storage.py](file:///Users/saulokellys/Desktop/Python/product-scraper/storage.py)
- Update `ProductStorage` to save files in subdirectories based on the site ID:
    - `output/mypiercing/`
    - `output/angel/`
    - `output/infinity/`
- Ensure ZIP generation respects this structure or zips the specific site folder.

### Frontend Updates

#### [MODIFY] [templates/index.html](file:///Users/saulokellys/Desktop/Python/product-scraper/templates/index.html)
- Add `<select>` for Site.
- Remove `<input>` for Username/Password (or make them visible only if "Custom Login" is checked, but user asked to remove/save them).

### Site-Specific Implementation

#### Angel Piercings investigation
- **Base URL**: `https://www.angelpiercings.com.br`
- **Login**: Check URL and form selectors.
- **Search**: Check if search param is standard (`?s=`).
- **Product Page**: Identify standard WooCommerce selectors or custom ones.

#### Infinity Piercing investigation
- **Base URL**: `https://www.infinitypiercing.com.br`
- **Login**: Check URL and form selectors.
- **Search**: Check query format.
- **Product Page**: Inspect DOM for details.

## Verification Plan

### Manual Verification
1.  **Angel Piercings**:
    - Select "Angel Piercings" in UI.
    - Input list of SKUs.
    - Verify successful login and data extraction.
2.  **Infinity Piercing**:
    - Select "Infinity Piercing" in UI.
    - Verify extraction.
3.  **My Piercing**:
    - Regression test: Ensure original site still works with new architecture.
