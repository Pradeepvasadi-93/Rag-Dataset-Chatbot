import logfire
from app.ingestion.loaders.pdf import parse_pdf
from app.ingestion.loaders.web_scraper import load_url

logfire.configure(
    service_name="rag-chatbot",
    send_to_logfire=False
)

def test_pdf():

    documents = parse_pdf(
        "data/raw/fees_structure_2026_admission_ug_pg.pdf"
    )

    print("\nPDF DOCUMENTS")

    print(documents)



def test_url():

    documents = load_url(
        "https://www.collegeforme.in/colleges/indian-institute-of-technology-madras"
    )

    print("\nWEB DOCUMENTS")

    print(documents)


if __name__ == "__main__":

    test_pdf()
    test_url()