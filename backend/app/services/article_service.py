from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.models import Article
from app.schemas.article import SaveArticleRequest
from app.services.draft_service import coerce_markdown


class ArticleService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def save_article(self, payload: SaveArticleRequest) -> Article:
        article = Article(
            title=payload.title,
            topic_module=payload.topic_module,
            topic=payload.topic,
            guidance_prompt=payload.guidance_prompt,
            content_markdown=coerce_markdown(payload.content_markdown, payload.content_html),
            content_html=payload.content_html,
            sources=[source.model_dump() for source in payload.sources],
        )
        self.db.add(article)
        self.db.commit()
        self.db.refresh(article)
        return article

    def list_articles(self) -> list[Article]:
        return (
            self.db.query(Article)
            .order_by(Article.created_at.desc(), Article.id.desc())
            .all()
        )
