from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.crew.runner import CrewRunner
from app.db.session import get_db
from app.schemas.article import ArticleResponse, SaveArticleRequest
from app.schemas.generation import DraftResponse, GenerateArticleRequest, HealthResponse, RegenerateArticleRequest
from app.services.article_service import ArticleService


router = APIRouter(tags=["articles"])
runner = CrewRunner()


@router.get("/health", response_model=HealthResponse)
def healthcheck(db: Session = Depends(get_db)) -> HealthResponse:
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database health check failed: {exc}",
        ) from exc

    return runner.health()


@router.post("/generate", response_model=DraftResponse)
def generate_article(payload: GenerateArticleRequest) -> DraftResponse:
    try:
        return runner.generate_article(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.post("/regenerate", response_model=DraftResponse)
def regenerate_article(payload: RegenerateArticleRequest) -> DraftResponse:
    try:
        return runner.regenerate_article(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.post("/save", response_model=ArticleResponse, status_code=status.HTTP_201_CREATED)
def save_article(payload: SaveArticleRequest, db: Session = Depends(get_db)) -> ArticleResponse:
    article = ArticleService(db).save_article(payload)
    return ArticleResponse.model_validate(article)


@router.get("/articles", response_model=list[ArticleResponse])
def list_articles(db: Session = Depends(get_db)) -> list[ArticleResponse]:
    articles = ArticleService(db).list_articles()
    return [ArticleResponse.model_validate(article) for article in articles]
