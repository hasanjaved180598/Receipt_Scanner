import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel

from src.ocr_processor import extract_text
from src.extractor import ReceiptExtractor
from src.categorizer import ExpenseCategorizer
from src import database as db

app = FastAPI(title="Receipt Scanner API", version="1.0.0")

extractor = None
categorizer = None


class ExpenseConfirm(BaseModel):
    vendor: str
    amount: float
    date: str
    category: str
    raw_text: str = ""


class ExpenseUpdate(BaseModel):
    vendor: str
    amount: float
    date: str
    category: str


@app.on_event("startup")
def load_models():
    global extractor, categorizer
    extractor = ReceiptExtractor()
    categorizer = ExpenseCategorizer()
    db.init_db()


@app.get("/")
def root():
    return {"status": "ok", "message": "Receipt Scanner API is running"}


@app.get("/health")
def health():
    return {"status": "healthy", "models_loaded": extractor is not None}


@app.post("/scan")
async def scan_receipt(file: UploadFile = File(...)):

    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    try:
        image_bytes = await file.read()
        raw_text = extract_text(image_bytes)

        if not raw_text.strip():
            raise HTTPException(status_code=422, detail="Could not read any text from this image. Try a clearer photo.")

        extracted = extractor.extract(raw_text)
        category = categorizer.categorize(extracted["vendor"], raw_text)

        return {
            "vendor": extracted["vendor"],
            "amount": extracted["amount"],
            "date": extracted["date"],
            "category": category,
            "raw_text": raw_text,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/expenses")
def confirm_expense(expense: ExpenseConfirm):
    expense_id = db.create_expense(
        vendor=expense.vendor,
        amount=expense.amount,
        date=expense.date,
        category=expense.category,
        raw_text=expense.raw_text,
    )
    return {"id": expense_id, **expense.dict()}


@app.get("/expenses")
def get_expenses(category: str = None):
    return db.list_expenses(category=category)


@app.put("/expenses/{expense_id}")
def edit_expense(expense_id: int, expense: ExpenseUpdate):
    db.update_expense(expense_id, expense.vendor, expense.amount, expense.date, expense.category)
    return {"id": expense_id, **expense.dict()}


@app.delete("/expenses/{expense_id}")
def remove_expense(expense_id: int):
    db.delete_expense(expense_id)
    return {"status": "deleted", "id": expense_id}


@app.get("/analytics/by-category")
def analytics_by_category():
    return db.get_category_summary()


@app.get("/analytics/by-month")
def analytics_by_month():
    return db.get_monthly_summary()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
