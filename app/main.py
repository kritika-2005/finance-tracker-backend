from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from . import crud, models, schemas, auth
from .database import SessionLocal, engine
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
from starlette.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware

app = FastAPI()
models.Base.metadata.create_all(bind=engine)

app.add_middleware(SessionMiddleware, secret_key="your-secret-key")
templates = Jinja2Templates(directory="templates")

@app.get("/")
async def root():
    return RedirectResponse(url="/admin/login")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/token", response_model=schemas.Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = auth.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/users/", response_model=schemas.User)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.check_role("admin"))):
    db_user = crud.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    return crud.create_user(db, user)

@app.get("/users/me/", response_model=schemas.User)
async def read_users_me(current_user: models.User = Depends(auth.get_current_active_user)):
    return current_user

@app.post("/transactions/", response_model=schemas.Transaction)
def create_transaction(transaction: schemas.TransactionCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_active_user)):
    return crud.create_transaction(db, transaction, current_user.id)

@app.get("/transactions/", response_model=list[schemas.Transaction])
def read_transactions(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_active_user)):
    transactions = crud.get_transactions(db, current_user.id, skip=skip, limit=limit)
    return transactions

@app.get("/transactions/{transaction_id}", response_model=schemas.Transaction)
def read_transaction(transaction_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.check_role("analyst"))):
    transaction = crud.get_transaction(db, transaction_id)
    if transaction is None or transaction.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return transaction

@app.put("/transactions/{transaction_id}", response_model=schemas.Transaction)
def update_transaction(transaction_id: int, transaction: schemas.TransactionCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.check_role("admin"))):
    db_transaction = crud.get_transaction(db, transaction_id)
    if db_transaction is None or db_transaction.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return crud.update_transaction(db, transaction_id, transaction)

@app.delete("/transactions/{transaction_id}")
def delete_transaction(transaction_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.check_role("admin"))):
    db_transaction = crud.get_transaction(db, transaction_id)
    if db_transaction is None or db_transaction.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Transaction not found")
    crud.delete_transaction(db, transaction_id)
    return {"detail": "Transaction deleted"}

@app.get("/summary/")
def get_summary(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_active_user)):
    return crud.get_summary(db, current_user.id)

@app.get("/transactions/filter/")
def filter_transactions(type: str = None, category: str = None, start_date: str = None, end_date: str = None, db: Session = Depends(get_db), current_user: models.User = Depends(auth.check_role("analyst"))):
    from datetime import datetime
    start = datetime.fromisoformat(start_date) if start_date else None
    end = datetime.fromisoformat(end_date) if end_date else None
    transactions = crud.get_transactions_by_filters(db, current_user.id, type=type, category=category, start_date=start, end_date=end)
    return transactions

# Admin UI routes
@app.get("/admin/login")
async def admin_login(request: Request):
    return templates.TemplateResponse(request, "admin_login.html", {"request": request})

@app.post("/admin/login")
async def admin_login_post(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    username = form.get("username")
    password = form.get("password")
    user = auth.authenticate_user(db, username, password)
    if user and user.role.value == "admin":
        request.session["user_id"] = user.id
        return RedirectResponse("/admin/dashboard", status_code=303)
    return templates.TemplateResponse(request, "admin_login.html", {"request": request, "error": "Invalid credentials or not admin"})

@app.get("/admin/dashboard")
async def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse("/admin/login")
    user = crud.get_user(db, user_id)
    if not user or user.role.value != "admin":
        return RedirectResponse("/admin/login")
    users = crud.get_all_users(db)
    transactions = crud.get_all_transactions(db)
    return templates.TemplateResponse(request, "admin_dashboard.html", {"request": request, "users": users, "transactions": transactions})

@app.post("/admin/users/create")
async def admin_create_user(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse("/admin/login")
    admin = crud.get_user(db, user_id)
    if not admin or admin.role.value != "admin":
        return RedirectResponse("/admin/login")

    form = await request.form()
    username = form.get("username")
    email = form.get("email")
    password = form.get("password")
    role = form.get("role")
    if crud.get_user_by_username(db, username=username):
        users = crud.get_all_users(db)
        transactions = crud.get_all_transactions(db)
        return templates.TemplateResponse(request, "admin_dashboard.html", {
            "request": request,
            "users": users,
            "transactions": transactions,
            "error": "Username already registered"
        })

    new_user = schemas.UserCreate(username=username, email=email, password=password, role=role)
    crud.create_user(db, new_user)
    users = crud.get_all_users(db)
    transactions = crud.get_all_transactions(db)
    return templates.TemplateResponse(request, "admin_dashboard.html", {
        "request": request,
        "users": users,
        "transactions": transactions,
        "message": "User created successfully"
    })

@app.post("/admin/transactions/create")
async def admin_create_transaction(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse("/admin/login")
    admin = crud.get_user(db, user_id)
    if not admin or admin.role.value != "admin":
        return RedirectResponse("/admin/login")

    form = await request.form()
    user_id = int(form.get("user_id"))
    amount = float(form.get("amount"))
    type = form.get("type")
    category = form.get("category")
    date = form.get("date")
    notes = form.get("notes")
    transaction = schemas.TransactionCreate(amount=amount, type=type, category=category, date=date, notes=notes)
    crud.create_transaction(db, transaction, user_id)

    users = crud.get_all_users(db)
    transactions = crud.get_all_transactions(db)
    return templates.TemplateResponse(request, "admin_dashboard.html", {
        "request": request,
        "users": users,
        "transactions": transactions,
        "message": "Transaction created successfully"
    })

@app.post("/admin/transactions/delete")
async def admin_delete_transaction(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse("/admin/login")
    admin = crud.get_user(db, user_id)
    if not admin or admin.role.value != "admin":
        return RedirectResponse("/admin/login")

    form = await request.form()
    transaction_id = int(form.get("transaction_id"))
    crud.delete_transaction(db, transaction_id)
    users = crud.get_all_users(db)
    transactions = crud.get_all_transactions(db)
    return templates.TemplateResponse(request, "admin_dashboard.html", {
        "request": request,
        "users": users,
        "transactions": transactions,
        "message": "Transaction deleted"
    })

@app.get("/admin/logout")
async def admin_logout(request: Request):
    request.session.clear()
    return RedirectResponse("/admin/login")