
from tavily import TavilyClient

from app.config import get_settings


class SearchClient:

    def __init__(self):

        settings = get_settings()

        self.client = TavilyClient(
            api_key=settings.tavily_api_key.get_secret_value()
        )

    def search(
        self,
        query: str,
        max_results: int = 3
    ) -> list[dict]:

        query = query.strip()

        if not query:
            raise ValueError(
                "Search query cannot be empty."
            )

        if not 1 <= max_results <= 5:
            raise ValueError(
                "Maximum results must be between 1 and 5."
            )

        try:

            response = self.client.search(
                query=query,
                search_depth="basic",
                max_results=max_results,
                include_answer=False,
                include_raw_content=False,
                timeout=30
            )

        except Exception as error:

            raise RuntimeError(
                f"Web search failed: {type(error).__name__}"
            ) from error

        results = response.get("results")

        if not isinstance(results, list):
            raise RuntimeError(
                "Invalid search response."
            )

        return results[:max_results]
