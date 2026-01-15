# Product Scraper Web App - Walkthrough

The CLI tool has been successfully migrated to a modern Web Application.

## Accessing the App

1.  The server is running locally.
28.  Open your browser and navigate to: **[http://localhost:8080](http://localhost:8080)**

## Step-by-Step Guide

1.  **Select Site**: Choose the target website from the dropdown menu (Angel, Infinity, or My Piercing).
2.  **Credentials**: 
    *   If you configured `credentials.py`, these fields will auto-fill.
    *   Otherwise, enter your login details manually.
3.  **Product List**: Paste your product data into the large text area.
    *   **Formats accepted**: Tables from PDF/Excel, Lists of SKUs, or direct URLs.
    *   *Example*:
        ```text
        CX13
        ACX9/15/16/25
        ```
4.  **Start Extraction**: Click the **"Iniciar Extração"** button.
5.  **Monitor Progress**:
    *   The interface will switch to a progress view.
    *   Watch the status bar fill up as products are processed.
    *   Live logs will appear showing exactly what is happening (Login, Scraping Product X, Saving Images).
6.  **Download Results**:
    *   When finished, a **"⬇ Baixar Arquivos (ZIP)"** button will appear.
    *   Click to download a `.zip` file containing all organized folders, images, and the CSV/JSON summaries.

## Technical Details

- **Backend**: Python / FastAPI (Multi-Site Architecture)
- **Frontend**: HTML5 / CSS3 (Dark Theme + Glassmorphism)
- **Engine**: Playwright (Headless Chrome)
- **Configuration**: JSON-based selectors in `config.py`

## Verification Proof

We ran an automated Browser Test to ensure the complete flow works as expected:
1.  **Input**: Pushed the "Start Extraction" button with sample data.
2.  **Process**: Validated that the UI switches to the progress view and logs are streamed.
3.  **Completion**: Confirmed the "Concluído com Sucesso" state and "Download ZIP" button availability.

![Extraction Success Screen](file:///Users/saulokellys/.gemini/antigravity/brain/fd48a1e2-a650-4991-8f54-a93b5c69fdaa/extraction_progress_screen_1768054921493.png)
