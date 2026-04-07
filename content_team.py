from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.crew.runner import CrewRunner
from app.schemas.generation import GenerateArticleRequest


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an article from the local CrewAI pipeline.")
    parser.add_argument("--module", dest="topic_module", default="tech_news")
    parser.add_argument("--topic", dest="topic", default=None)
    parser.add_argument("--guidance", dest="guidance_prompt", default=None)
    args = parser.parse_args()

    runner = CrewRunner(get_settings())
    draft = runner.generate_article(
        GenerateArticleRequest(
            topic_module=args.topic_module,
            topic=args.topic,
            guidance_prompt=args.guidance_prompt,
        )
    )
    print(json.dumps(draft.model_dump(), indent=2))


if __name__ == "__main__":
    main()
