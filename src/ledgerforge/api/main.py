from fastapi import FastAPI

from ledgerforge.api.routes import journal_entries, reports

app = FastAPI(title="LedgerForge")


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(journal_entries.router)
app.include_router(reports.router)
