
import requests
import logfire

from bs4 import BeautifulSoup


def load_url(url: str) -> str:

    with logfire.span("Loading webpage", url=url):

        try:
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                ),
                "Accept": (
                    "text/html,application/xhtml+xml,"
                    "application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8"
                ),
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip, deflate",
                "Connection": "keep-alive",
            }

            # 1. Fetch webpage
            with logfire.span("Fetching webpage"):
                response = requests.get(
                    url,
                    headers=headers,
                    timeout=20
                )

                response.raise_for_status()

                logfire.info(
                    "Webpage fetched successfully",
                    status_code=response.status_code,
                    content_length=len(response.text)
                )

            # 2. Parse HTML
            with logfire.span("Parsing HTML"):
                soup = BeautifulSoup(
                    response.text,
                    "lxml"
                )

            # 3. Extract page title
            title = (
                soup.title.get_text(strip=True)
                if soup.title
                else url
            )

            # 4. Remove unnecessary HTML elements
            with logfire.span("Cleaning HTML"):
                for tag in soup([
                    "script",
                    "style",
                    "nav",
                    "footer",
                    "header",
                    "noscript"
                ]):
                    tag.decompose()

            # 5. Extract main content
            with logfire.span("Extracting webpage content"):
                main_content = (
                    soup.find("main")
                    or soup.body
                    or soup
                )

                text = main_content.get_text(
                    separator="\n",
                    strip=True
                )

            if not text.strip():
                logfire.warning(
                    "No text extracted from webpage",
                    url=url,
                    title=title
                )
                return ""

            logfire.info(
                "Webpage content extracted",
                url=url,
                title=title,
                character_count=len(text)
            )

            return text

        except requests.exceptions.Timeout:
            logfire.error("Webpage request timed out", url=url)
            raise

        except requests.exceptions.HTTPError as e:
            logfire.error(
                "HTTP error while fetching webpage",
                url=url,
                error=str(e)
            )
            raise

        except requests.exceptions.RequestException as e:
            logfire.error(
                "Failed to fetch webpage",
                url=url,
                error=str(e)
            )
            raise

        except Exception as e:
            logfire.exception(
                "Unexpected error while processing webpage",
                url=url
            )
            raise
