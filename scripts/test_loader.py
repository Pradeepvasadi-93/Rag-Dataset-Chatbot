from app.ingestion.loaders.json import parse_json
from app.ingestion.processor import normalize_faq_json

data = parse_json("data/raw/mvgr_faq.json")

faqs = normalize_faq_json(data)

print("Unique FAQs:", len(faqs))

for faq in faqs[:3]:
    print(faq["metadata"]["faq_id"])
    print(faq["question"])