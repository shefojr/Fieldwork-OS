
from urllib.parse import urlsplit, urlunsplit

from pydantic import ValidationError

from app.schemas.research import Source, ResearchResult


class SourceProcessor:

    @staticmethod
    def normalize_url(url: str) -> str:

        parsed = urlsplit(url)

        return urlunsplit((
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path or "/",
            parsed.query,
            ""
        ))

    def process(
        self,
        batches: list[tuple[int, list[dict]]]
    ) -> ResearchResult:

        sources = []
        seen_urls = {}
        warnings = []

        for task_number, results in batches:

            for raw in results:

                if not isinstance(raw, dict):
                    warnings.append("Invalid search result.")
                    continue

                title = raw.get("title")
                url = raw.get("url")
                content = raw.get("content")

                if not all(
                    isinstance(value, str) and value.strip()
                    for value in (title, url, content)
                ):
                    warnings.append("Incomplete source skipped.")
                    continue

                try:

                    source = Source(
                        source_id=f"S{len(sources) + 1}",
                        title=title.strip(),
                        url=url.strip(),
                        content=" ".join(content.split())[:1200],
                        published_date=raw.get("published_date"),
                        relevance_score=raw.get("score"),
                        task_numbers=[task_number]
                    )

                    normalized_url = self.normalize_url(
                        str(source.url)
                    )

                    if normalized_url in seen_urls:

                        existing_source = seen_urls[normalized_url]

                        if task_number not in existing_source.task_numbers:
                            existing_source.task_numbers.append(task_number)

                        continue

                    seen_urls[normalized_url] = source

                    sources.append(source)

                except (ValidationError, ValueError):

                    warnings.append(
                        "A source failed validation and was skipped."
                    )

        return ResearchResult(
            sources=sources,
            warnings=warnings
        )
