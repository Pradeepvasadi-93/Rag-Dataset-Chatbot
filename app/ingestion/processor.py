import os
import sys
import json
import logfire

from pathlib import Path
from app.config import settings
from app.services.retrieval.embeddings import embed_texts
from app.services.retrieval.chroma import (
    reset_collection,
    get_collection_count,
    store_chunks
)
from app.services.retrieval.embedding_registry import (
    update_provider_status
)

from app.ingestion.loaders.pdf import parse_pdf
from app.ingestion.loaders.text import parse_text
from app.ingestion.loaders.json import parse_json
from app.ingestion.chunking.splitter import chunk_text


logfire.configure(service_name="rag-chatbot")

PROCESSED_DATA_DIR = "data/processed"

PROVIDERS = (
    "gemini",
    "sentence-transformers"
)


def save_processed_locally(
    data: dict,
    source_type: str,
    filename: str
) -> str:

    folder = os.path.join(
        PROCESSED_DATA_DIR,
        source_type
    )

    os.makedirs(folder, exist_ok=True)

    dest = os.path.join(
        folder,
        f"{Path(filename).stem}.json"
    )
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(
            data,
            f,
            ensure_ascii=False,
            indent=2
        )
    return dest

def process_file(
    file_path: str,
    filename: str,
    source_type: str
) -> dict:
    """
    Parse → chunk → save → embed → index
    into both provider-specific collections.

    Returns the success status for each provider.
    """
    results = {
        provider: False
        for provider in PROVIDERS
    }

    with logfire.span(
        "Processing File",
        file=filename,
        source=source_type
    ):

        try:

            # 1. Extract document content
            ext = filename.lower().rsplit(".", 1)[-1]
            if ext == "pdf":
                loaded_data = parse_pdf(file_path)

            elif ext == "txt":
                loaded_data = parse_text(file_path)

            elif ext == "json":
                loaded_data = parse_json(file_path)
            else:
                logfire.warning(
                    f"Skipping unsupported file: {filename}"
                )
                return results
            # 2. Normalize loader output

            if isinstance(loaded_data, str):

                documents = [{
                    "page_content": loaded_data,
                    "metadata": {}
                }]
            elif isinstance(loaded_data, list):

                documents = loaded_data
            else:

                raise ValueError(
                    f"Unexpected loader output: {filename}"
                )
            # 3. Chunk documents

            all_chunks = []
            all_metadata = []

            for document in documents:

                text = document.get("page_content", "")

                if not isinstance(text, str) or not text.strip():
                    continue

                metadata = document.get("metadata", {})

                chunks = chunk_text(text)

                for chunk in chunks:

                    if not chunk.strip():
                        continue

                    all_chunks.append(chunk)
                    all_metadata.append(metadata)

            if not all_chunks:

                logfire.warning(
                    f"No valid chunks extracted: {filename}"
                )

                return results

            logfire.info(
                f"Extracted {len(all_chunks)} chunks from {filename}"
            )

            # 4. Save processed data locally

            processed_data = {
                "filename": filename,
                "source_type": source_type,
                "chunks": [
                    {
                        "text": chunk,
                        "metadata": metadata
                    }
                    for chunk, metadata in zip(
                        all_chunks,
                        all_metadata
                    )
                ]
            }

            local_path = save_processed_locally(
                processed_data,
                source_type,
                filename
            )

            logfire.info(
                f"Saved processed data: {local_path}"
            )

        except Exception as e:

            logfire.error(
                f"Document processing failed for {filename}: {e}"
            )

            return results

        # 5. Generate embeddings and index separately

        for provider in PROVIDERS:

            try:

                with logfire.span(
                    "Embedding and Indexing",
                    provider=provider,
                    filename=filename
                ):

                    embeddings, actual_provider = embed_texts(
                        all_chunks,
                        provider=provider
                    )

                    # The embedding function can fall back
                    # from Gemini to Sentence Transformers.
                    # Never store vectors in the wrong collection.

                    if actual_provider != provider:

                        logfire.warning(
                            f"{provider} switched to "
                            f"{actual_provider}. "
                            f"Vectors will not be stored "
                            f"in the {provider} collection."
                        )

                        # Store only in the matching collection.
                        store_chunks(
                            chunks=all_chunks,
                            embeddings=embeddings,
                            filename=filename,
                            source_type=source_type,
                            chunk_metadatas=all_metadata,
                            provider=actual_provider
                        )

                        continue

                    stored_count = store_chunks(
                        chunks=all_chunks,
                        embeddings=embeddings,
                        filename=filename,
                        source_type=source_type,
                        chunk_metadatas=all_metadata,
                        provider=provider
                    )

                    results[provider] = stored_count > 0

                    logfire.info(
                        f"{provider}: indexed {stored_count} "
                        f"chunks from {filename}"
                    )

            except Exception as e:

                logfire.error(
                    f"{provider} indexing failed for "
                    f"{filename}: {e}"
                )

                results[provider] = False

    return results


def process_directory(
    dir_path: str,
    source_type: str,
    provider_failures: dict
):

    """Process all files in a directory."""

    with logfire.span(
        "Scanning Directory",
        path=dir_path,
        source=source_type
    ):

        files = [
            f for f in os.listdir(dir_path)
            if os.path.isfile(
                os.path.join(dir_path, f)
            )
        ]

        logfire.info(
            f"Found {len(files)} files in {dir_path}"
        )

        for filename in files:

            results = process_file(
                os.path.join(dir_path, filename),
                filename,
                source_type
            )

            for provider, success in results.items():

                if not success:
                    provider_failures[provider] = True


def run_universal_ingestion(
    base_dir: str,
    explicit_source_type: str = None,
    wipe: bool = False
):

    """
    Ingest documents into both embedding collections.

    --wipe resets both provider collections.
    """

    with logfire.span(
        "Universal Ingestion Started",
        base_directory=base_dir
    ):

        # 1. Initialize provider states

        provider_failures = {
            provider: False
            for provider in PROVIDERS
        }

        for provider in PROVIDERS:

            update_provider_status(
                provider,
                "indexing"
            )

        # 2. Reset collections if requested

        if wipe:

            for provider in PROVIDERS:

                reset_collection(provider)

                logfire.info(
                    f"Reset collection for {provider}"
                )

        # 3. Discover directories

        subdirs = [
            d for d in os.listdir(base_dir)
            if os.path.isdir(
                os.path.join(base_dir, d)
            )
        ]

        # 4. Process base directory or subdirectories

        if not subdirs:

            if explicit_source_type:

                source_type = explicit_source_type

            else:

                base_name = os.path.basename(
                    os.path.normpath(base_dir)
                ).lower()

                source_type = (
                    "true" if "true" in base_name
                    else "noisy" if "noisy" in base_name
                    else "general"
                )

            process_directory(
                base_dir,
                source_type,
                provider_failures
            )

        else:

            for subdir in subdirs:

                source_type = (
                    "true" if "true" in subdir.lower()
                    else "noisy" if "noisy" in subdir.lower()
                    else subdir
                )

                folder_path = os.path.join(
                    base_dir,
                    subdir
                )

                process_directory(
                    folder_path,
                    source_type,
                    provider_failures
                )

        # 5. Update registry with final status

        print("\nINGESTION SUMMARY")
        print("=" * 55)

        for provider in PROVIDERS:

            count = get_collection_count(provider)

            status = (
                "failed"
                if provider_failures[provider] or count == 0
                else "ready"
            )

            update_provider_status(
                provider,
                status,
                document_count=count
            )

            print(f"\nProvider: {provider}")
            print(f"Collection documents: {count}")
            print(f"Status: {status}")

        logfire.info(
            "Universal ingestion completed."
        )


if __name__ == "__main__":

    import argparse

    parser = argparse.ArgumentParser(
        description="Universal document ingestion pipeline"
    )

    parser.add_argument(
        "directory",
        nargs="?",
        default="data/raw"
    )

    parser.add_argument(
        "source_type",
        nargs="?",
        default=None
    )

    parser.add_argument(
        "--wipe",
        action="store_true",
        help="Reset both embedding collections"
    )

    args = parser.parse_args()

    if not os.path.isdir(args.directory):

        print(
            f"Error: directory '{args.directory}' does not exist."
        )

        sys.exit(1)

    run_universal_ingestion(
        base_dir=args.directory,
        explicit_source_type=args.source_type,
        wipe=args.wipe
    )

    logfire.info("Ingestion job completed.")
