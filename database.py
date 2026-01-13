import json
import os
from typing import List, Dict, Optional
from uuid import uuid4
from datetime import datetime, timedelta
import pandas as pd

DB_FILE = "db.json"

# Default categories with icons and colors
DEFAULT_CATEGORIES = [
    {"id": str(uuid4()), "name": "อาหาร", "icon": "🍔", "color": "#f59e0b", "type": "expense"},
    {"id": str(uuid4()), "name": "เดินทาง", "icon": "🚗", "color": "#3b82f6", "type": "expense"},
    {"id": str(uuid4()), "name": "ช้อปปิ้ง", "icon": "🛒", "color": "#ec4899", "type": "expense"},
    {"id": str(uuid4()), "name": "บันเทิง", "icon": "🎬", "color": "#8b5cf6", "type": "expense"},
    {"id": str(uuid4()), "name": "สุขภาพ", "icon": "💊", "color": "#10b981", "type": "expense"},
    {"id": str(uuid4()), "name": "ค่าบริการ", "icon": "📱", "color": "#6366f1", "type": "expense"},
    {"id": str(uuid4()), "name": "อื่นๆ", "icon": "📦", "color": "#64748b", "type": "expense"},
    {"id": str(uuid4()), "name": "เงินเดือน", "icon": "💼", "color": "#10b981", "type": "income"},
    {"id": str(uuid4()), "name": "รายได้เสริม", "icon": "💰", "color": "#22c55e", "type": "income"},
]

# Default accounts
DEFAULT_ACCOUNTS = [
    {"id": str(uuid4()), "name": "เงินสด", "type": "cash", "icon": "💵", "color": "#22c55e", "initialBalance": 0, "createdAt": datetime.now().strftime('%Y-%m-%d')},
]

def init_db():
    """Initialize database with default structure"""
    return {
        "accounts": DEFAULT_ACCOUNTS.copy(),
        "categories": DEFAULT_CATEGORIES.copy(),
        "transactions": [],
        "budgets": [],
        "projects": ["General"]  # Keep for backward compatibility
    }

def get_db():
    if not os.path.exists(DB_FILE):
        db = init_db()
        save_db(db)
        return db
    with open(DB_FILE, "r", encoding="utf-8") as f:
        try:
            db = json.load(f)
            # Migrate old database structure
            if "accounts" not in db:
                db["accounts"] = DEFAULT_ACCOUNTS.copy()
            if "categories" not in db:
                db["categories"] = DEFAULT_CATEGORIES.copy()
            if "budgets" not in db:
                db["budgets"] = []
            return db
        except json.JSONDecodeError:
            return init_db()

def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


# ==================== ACCOUNTS ====================

def get_accounts():
    db = get_db()
    accounts = db.get("accounts", [])
    # Calculate current balance for each account
    for account in accounts:
        balance = account.get("initialBalance", 0)
        for t in db["transactions"]:
            if t.get("accountId") == account["id"]:
                if t["type"] == "income":
                    balance += t["amount"]
                else:
                    balance -= t["amount"]
        account["currentBalance"] = balance
    return accounts

def add_account(name: str, account_type: str, icon: str, color: str, initial_balance: float = 0):
    db = get_db()
    account = {
        "id": str(uuid4()),
        "name": name,
        "type": account_type,
        "icon": icon,
        "color": color,
        "initialBalance": initial_balance,
        "createdAt": datetime.now().strftime('%Y-%m-%d')
    }
    db["accounts"].append(account)
    save_db(db)
    return account

def update_account(account_id: str, data: dict):
    db = get_db()
    for i, acc in enumerate(db["accounts"]):
        if acc["id"] == account_id:
            updated = {**acc, **data}
            updated["id"] = account_id
            db["accounts"][i] = updated
            save_db(db)
            return updated
    return None

def delete_account(account_id: str):
    db = get_db()
    db["accounts"] = [a for a in db["accounts"] if a["id"] != account_id]
    # Also delete transactions associated with this account
    db["transactions"] = [t for t in db["transactions"] if t.get("accountId") != account_id]
    save_db(db)
    return True


# ==================== CATEGORIES ====================

def get_categories(category_type: Optional[str] = None):
    db = get_db()
    categories = db.get("categories", [])
    if category_type:
        return [c for c in categories if c.get("type") == category_type]
    return categories

def add_category(name: str, icon: str, color: str, category_type: str = "expense"):
    db = get_db()
    category = {
        "id": str(uuid4()),
        "name": name,
        "icon": icon,
        "color": color,
        "type": category_type
    }
    db["categories"].append(category)
    save_db(db)
    return category

def update_category(category_id: str, data: dict):
    db = get_db()
    for i, cat in enumerate(db["categories"]):
        if cat["id"] == category_id:
            updated = {**cat, **data}
            updated["id"] = category_id
            db["categories"][i] = updated
            save_db(db)
            return updated
    return None

def delete_category(category_id: str):
    db = get_db()
    db["categories"] = [c for c in db["categories"] if c["id"] != category_id]
    save_db(db)
    return True


# ==================== TRANSACTIONS ====================

def add_transaction(description: str, amount: float, trans_type: str, 
                   account_id: str = None, category_id: str = None,
                   project: str = "General", category: str = "Uncategorized", 
                   date: str = None):
    db = get_db()
    
    # Keep backward compatibility with project system
    if project not in db["projects"]:
        db["projects"].append(project)
    
    # If no account_id, use first account
    if not account_id and db["accounts"]:
        account_id = db["accounts"][0]["id"]
    
    transaction = {
        "id": str(uuid4()),
        "date": date or datetime.now().strftime('%Y-%m-%d'),
        "description": description,
        "amount": round(amount, 2),  # Ensure 2 decimal places for currency
        "type": trans_type,
        "accountId": account_id,
        "categoryId": category_id,
        "project": project,
        "category": category,
        "createdAt": datetime.now().isoformat()
    }
    db["transactions"].append(transaction)
    save_db(db)
    return transaction

def get_transactions(project: Optional[str] = None, account_id: Optional[str] = None, 
                    limit: Optional[int] = None):
    db = get_db()
    transactions = db["transactions"]
    
    # Sort by date desc
    transactions.sort(key=lambda x: x.get("date", ""), reverse=True)
    
    if project:
        transactions = [t for t in transactions if t.get("project") == project]
    
    if account_id:
        transactions = [t for t in transactions if t.get("accountId") == account_id]
    
    # Enrich with category info
    categories = {c["id"]: c for c in db.get("categories", [])}
    accounts = {a["id"]: a for a in db.get("accounts", [])}
    
    for t in transactions:
        cat = categories.get(t.get("categoryId"))
        if cat:
            t["categoryName"] = cat["name"]
            t["categoryIcon"] = cat["icon"]
            t["categoryColor"] = cat["color"]
        
        acc = accounts.get(t.get("accountId"))
        if acc:
            t["accountName"] = acc["name"]
            t["accountIcon"] = acc["icon"]
    
    if limit:
        transactions = transactions[:limit]
    
    return transactions

def update_transaction(transaction_id: str, data: dict):
    db = get_db()
    for i, t in enumerate(db["transactions"]):
        if t["id"] == transaction_id:
            updated_txn = {**t, **data}
            updated_txn["id"] = t["id"]
            
            if "project" in data and data["project"] not in db["projects"]:
                db["projects"].append(data["project"])
            
            db["transactions"][i] = updated_txn
            save_db(db)
            return updated_txn
    return None

def delete_transaction(transaction_id: str):
    db = get_db()
    db["transactions"] = [t for t in db["transactions"] if t["id"] != transaction_id]
    save_db(db)
    return True


# ==================== BUDGETS ====================

def get_budgets(month: Optional[str] = None):
    db = get_db()
    budgets = db.get("budgets", [])
    
    if month:
        budgets = [b for b in budgets if b.get("month") == month]
    
    # Calculate spent amount for each budget
    categories = {c["id"]: c for c in db.get("categories", [])}
    
    for budget in budgets:
        spent = 0
        for t in db["transactions"]:
            if (t.get("categoryId") == budget.get("categoryId") and 
                t.get("date", "").startswith(budget.get("month", "")) and
                t.get("type") == "expense"):
                spent += t["amount"]
        budget["spent"] = round(spent, 2)
        budget["remaining"] = round(budget["amount"] - spent, 2)
        budget["percentage"] = round((spent / budget["amount"]) * 100, 2) if budget["amount"] > 0 else 0
        
        # Add category info
        cat = categories.get(budget.get("categoryId"))
        if cat:
            budget["categoryName"] = cat["name"]
            budget["categoryIcon"] = cat["icon"]
            budget["categoryColor"] = cat["color"]
    
    return budgets

def add_budget(category_id: str, amount: float, month: str = None):
    db = get_db()
    
    if not month:
        month = datetime.now().strftime('%Y-%m')
    
    # Check if budget already exists for this category and month
    for budget in db.get("budgets", []):
        if budget["categoryId"] == category_id and budget["month"] == month:
            # Update existing budget
            budget["amount"] = round(amount, 2)
            save_db(db)
            return budget
    
    budget = {
        "id": str(uuid4()),
        "categoryId": category_id,
        "amount": round(amount, 2),
        "month": month,
        "createdAt": datetime.now().isoformat()
    }
    db["budgets"].append(budget)
    save_db(db)
    return budget

def update_budget(budget_id: str, data: dict):
    db = get_db()
    for i, b in enumerate(db["budgets"]):
        if b["id"] == budget_id:
            updated = {**b, **data}
            updated["id"] = budget_id
            db["budgets"][i] = updated
            save_db(db)
            return updated
    return None

def delete_budget(budget_id: str):
    db = get_db()
    db["budgets"] = [b for b in db["budgets"] if b["id"] != budget_id]
    save_db(db)
    return True


# ==================== ANALYTICS ====================

def get_summary(account_id: Optional[str] = None):
    db = get_db()
    transactions = db["transactions"]
    
    if account_id:
        transactions = [t for t in transactions if t.get("accountId") == account_id]
    
    total_income = sum(t["amount"] for t in transactions if t["type"] == "income")
    total_expense = sum(t["amount"] for t in transactions if t["type"] == "expense")
    
    # Calculate category breakdown
    categories_map = {c["id"]: c for c in db.get("categories", [])}
    categories = {}
    category_details = []
    
    for t in transactions:
        if t["type"] == "expense":
            cat_id = t.get("categoryId")
            cat_name = t.get("category", "Other")
            cat_info = categories_map.get(cat_id, {})
            
            if cat_id and cat_info:
                cat_name = cat_info.get("name", cat_name)
            
            categories[cat_name] = categories.get(cat_name, 0) + t["amount"]
    
    # Build category details with icons
    for cat_name, amount in categories.items():
        cat_info = next((c for c in db.get("categories", []) if c["name"] == cat_name), {})
        category_details.append({
            "name": cat_name,
            "amount": round(amount, 2),
            "icon": cat_info.get("icon", "📦"),
            "color": cat_info.get("color", "#64748b")
        })
    
    # Calculate total balance across all accounts
    total_balance = 0
    for acc in db.get("accounts", []):
        balance = acc.get("initialBalance", 0)
        for t in db["transactions"]:
            if t.get("accountId") == acc["id"]:
                if t["type"] == "income":
                    balance += t["amount"]
                else:
                    balance -= t["amount"]
        total_balance += balance
    
    return {
        "income": round(total_income, 2),
        "expense": round(total_expense, 2),
        "balance": round(total_income - total_expense, 2),
        "totalBalance": round(total_balance, 2),
        "categories": categories,
        "categoryDetails": category_details
    }

def get_monthly_summary(months: int = 6):
    """Get monthly summary using Pandas for better analytics"""
    db = get_db()
    
    if not db["transactions"]:
        return []
    
    # Convert to DataFrame
    df = pd.DataFrame(db["transactions"])
    
    if df.empty:
        return []
    
    # Parse dates
    df['date'] = pd.to_datetime(df['date'])
    df['month'] = df['date'].dt.to_period('M')
    
    # Group by month and type
    monthly = df.groupby(['month', 'type'])['amount'].sum().unstack(fill_value=0)
    
    # Ensure both columns exist
    if 'income' not in monthly.columns:
        monthly['income'] = 0
    if 'expense' not in monthly.columns:
        monthly['expense'] = 0
    
    # Calculate balance
    monthly['balance'] = monthly['income'] - monthly['expense']
    
    # Get last N months
    monthly = monthly.tail(months)
    
    result = []
    cumulative_balance = 0
    
    for period in monthly.index:
        income = float(monthly.loc[period, 'income'])
        expense = float(monthly.loc[period, 'expense'])
        balance = income - expense
        cumulative_balance += balance
        
        result.append({
            "month": str(period),
            "monthLabel": period.strftime('%b %Y'),
            "income": round(income, 2),
            "expense": round(expense, 2),
            "balance": round(balance, 2),
            "cumulativeBalance": round(cumulative_balance, 2)
        })
    
    return result

def get_trends():
    """Get spending trends for visualization"""
    db = get_db()
    
    if not db["transactions"]:
        return {"daily": [], "weekly": [], "monthly": []}
    
    df = pd.DataFrame(db["transactions"])
    df['date'] = pd.to_datetime(df['date'])
    
    # Filter expenses only
    expenses = df[df['type'] == 'expense'].copy()
    
    if expenses.empty:
        return {"daily": [], "weekly": [], "monthly": []}
    
    # Daily trend (last 30 days)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    daily = expenses[expenses['date'] >= start_date].groupby(
        expenses['date'].dt.date
    )['amount'].sum()
    
    daily_trend = [{"date": str(d), "amount": round(float(a), 2)} for d, a in daily.items()]
    
    return {
        "daily": daily_trend,
        "monthly": get_monthly_summary(6)
    }


# ==================== BACKWARD COMPATIBILITY ====================

def get_projects():
    db = get_db()
    return db.get("projects", [])
