from fastapi import FastAPI, HTTPException, Body, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import database

app = FastAPI(
    title="Personal Finance Manager API",
    description="API สำหรับจัดการการเงินส่วนบุคคล - รายรับ/รายจ่าย, งบประมาณ, หลายบัญชี",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== MODELS ====================

class Account(BaseModel):
    name: str
    type: str = "cash"  # cash, bank, credit
    icon: str = "💵"
    color: str = "#22c55e"
    initialBalance: float = 0

class Category(BaseModel):
    name: str
    icon: str
    color: str
    type: str = "expense"  # expense, income

class Transaction(BaseModel):
    description: str
    amount: float
    type: str  # income / expense
    accountId: Optional[str] = None
    categoryId: Optional[str] = None
    project: str = "General"
    category: str = "Uncategorized"
    date: Optional[str] = None

class Budget(BaseModel):
    categoryId: str
    amount: float
    month: Optional[str] = None


# ==================== ROOT ====================

@app.get("/")
def read_root():
    return {
        "message": "Personal Finance Manager API",
        "version": "2.0.0",
        "features": ["Multi-Wallet", "Budgeting", "Analytics", "Categories"]
    }


# ==================== ACCOUNTS ====================

@app.get("/accounts")
def get_accounts():
    """ดึงข้อมูลบัญชี/กระเป๋าเงินทั้งหมดพร้อมยอดคงเหลือ"""
    return database.get_accounts()

@app.post("/accounts")
def create_account(account: Account):
    """สร้างบัญชี/กระเป๋าเงินใหม่"""
    return database.add_account(
        account.name,
        account.type,
        account.icon,
        account.color,
        account.initialBalance
    )

@app.put("/accounts/{id}")
def update_account(id: str, account: Account):
    """แก้ไขข้อมูลบัญชี"""
    updated = database.update_account(id, account.dict(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Account not found")
    return updated

@app.delete("/accounts/{id}")
def delete_account(id: str):
    """ลบบัญชี (รวมถึงธุรกรรมที่เกี่ยวข้อง)"""
    database.delete_account(id)
    return {"status": "success"}


# ==================== CATEGORIES ====================

@app.get("/categories")
def get_categories(type: Optional[str] = None):
    """ดึงหมวดหมู่ทั้งหมด หรือกรองตาม type (expense/income)"""
    return database.get_categories(type)

@app.post("/categories")
def create_category(category: Category):
    """สร้างหมวดหมู่ใหม่"""
    return database.add_category(
        category.name,
        category.icon,
        category.color,
        category.type
    )

@app.put("/categories/{id}")
def update_category(id: str, category: Category):
    """แก้ไขหมวดหมู่"""
    updated = database.update_category(id, category.dict(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Category not found")
    return updated

@app.delete("/categories/{id}")
def delete_category(id: str):
    """ลบหมวดหมู่"""
    database.delete_category(id)
    return {"status": "success"}


# ==================== TRANSACTIONS ====================

@app.get("/transactions")
def get_transactions(
    project: Optional[str] = None,
    accountId: Optional[str] = Query(None),
    limit: Optional[int] = Query(None, description="Limit number of transactions")
):
    """ดึงธุรกรรมทั้งหมดหรือกรองตาม project/account"""
    return database.get_transactions(project, accountId, limit)

@app.post("/transactions")
def create_transaction(transaction: Transaction):
    """สร้างธุรกรรมใหม่ (รายรับ/รายจ่าย)"""
    return database.add_transaction(
        transaction.description,
        transaction.amount,
        transaction.type,
        transaction.accountId,
        transaction.categoryId,
        transaction.project,
        transaction.category,
        transaction.date
    )

@app.put("/transactions/{id}")
def update_transaction(id: str, transaction: Transaction):
    """แก้ไขธุรกรรม"""
    updated = database.update_transaction(id, transaction.dict(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return updated

@app.delete("/transactions/{id}")
def delete_transaction(id: str):
    """ลบธุรกรรม"""
    database.delete_transaction(id)
    return {"status": "success"}


# ==================== BUDGETS ====================

@app.get("/budgets")
def get_budgets(month: Optional[str] = Query(None, description="Filter by month (YYYY-MM)")):
    """ดึงงบประมาณทั้งหมดหรือกรองตามเดือน พร้อมยอดใช้จ่ายจริง"""
    return database.get_budgets(month)

@app.post("/budgets")
def create_budget(budget: Budget):
    """สร้างหรืออัพเดทงบประมาณสำหรับหมวดหมู่"""
    return database.add_budget(
        budget.categoryId,
        budget.amount,
        budget.month
    )

@app.put("/budgets/{id}")
def update_budget(id: str, budget: Budget):
    """แก้ไขงบประมาณ"""
    updated = database.update_budget(id, budget.dict(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Budget not found")
    return updated

@app.delete("/budgets/{id}")
def delete_budget(id: str):
    """ลบงบประมาณ"""
    database.delete_budget(id)
    return {"status": "success"}


# ==================== ANALYTICS ====================

@app.get("/summary")
def get_summary(accountId: Optional[str] = Query(None)):
    """ดึงข้อมูลสรุปภาพรวมการเงิน"""
    return database.get_summary(accountId)

@app.get("/analytics/monthly")
def get_monthly_analytics(months: int = Query(6, description="Number of months to analyze")):
    """ดึงข้อมูลสรุปรายเดือน สำหรับทำกราฟ"""
    return database.get_monthly_summary(months)

@app.get("/analytics/trends")
def get_trends():
    """ดึงข้อมูลแนวโน้มการใช้จ่าย"""
    return database.get_trends()


# ==================== BACKWARD COMPATIBILITY ====================

@app.get("/projects")
def get_projects():
    """ดึงรายชื่อ projects (backward compatibility)"""
    return database.get_projects()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
