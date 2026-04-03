from fastapi import FastAPI, Request, Form, Depends, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
from database import get_db, init_db, Review

app = FastAPI(title="Hotel Reviews")
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.on_event("startup")
def startup():
    init_db()


@app.get("/", response_class=HTMLResponse)
def index(request: Request, db: Session = Depends(get_db)):
    reviews = db.query(Review).order_by(Review.created_at.desc()).all()
    avg_rating = db.query(func.avg(Review.rating)).scalar()
    avg_rating = round(avg_rating, 1) if avg_rating else None
    total = db.query(func.count(Review.id)).scalar()
    return templates.TemplateResponse("index.html", {
        "request": request,
        "reviews": reviews,
        "avg_rating": avg_rating,
        "total": total,
    })


@app.post("/reviews", response_class=HTMLResponse)
def submit_review(
    request: Request,
    guest_name: str = Form(...),
    room_number: str = Form(""),
    rating: int = Form(...),
    category: str = Form(...),
    comment: str = Form(...),
    db: Session = Depends(get_db),
):
    if not (1 <= rating <= 5):
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")

    review = Review(
        guest_name=guest_name.strip(),
        room_number=room_number.strip() or None,
        rating=rating,
        category=category,
        comment=comment.strip(),
    )
    db.add(review)
    db.commit()
    db.refresh(review)

    return templates.TemplateResponse("partials/review_card.html", {
        "request": request,
        "review": review,
        "new": True,
    })


@app.get("/reviews", response_class=HTMLResponse)
def get_reviews(
    request: Request,
    category: Optional[str] = None,
    rating: Optional[int] = None,
    db: Session = Depends(get_db),
):
    query = db.query(Review)
    if category and category != "all":
        query = query.filter(Review.category == category)
    if rating:
        query = query.filter(Review.rating == rating)
    reviews = query.order_by(Review.created_at.desc()).all()

    return templates.TemplateResponse("partials/reviews_list.html", {
        "request": request,
        "reviews": reviews,
    })


@app.delete("/reviews/{review_id}", response_class=HTMLResponse)
def delete_review(review_id: int, db: Session = Depends(get_db)):
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    db.delete(review)
    db.commit()
    return HTMLResponse("")