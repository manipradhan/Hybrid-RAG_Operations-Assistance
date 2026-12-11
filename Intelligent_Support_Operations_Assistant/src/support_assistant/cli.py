import argparse
import json
import atexit
from pathlib import Path
from .service import ingest_file, ingest_folder, write_jsonl
from .normalization.canonical_document import to_canonical_document
from .indexing.vector_indexer import VectorIndexer


def main():
    from .observability.telemetry import setup_observability, flush_telemetry
    setup_observability()
    atexit.register(flush_telemetry)
    parser = argparse.ArgumentParser(description="Banking intelligent support assistant")
    sub = parser.add_subparsers(dest="command", required=True)
    p_ingest = sub.add_parser("ingest"); p_ingest.add_argument("path"); p_ingest.add_argument("--output", default="data/processed/chunks.jsonl"); p_ingest.add_argument("--index", action="store_true")
    p_list_docs = sub.add_parser("list-docs", aliases=["documents"], help="List distinct documents currently indexed in ChromaDB")
    p_list_docs.add_argument("--json", action="store_true", dest="as_json", help="Print machine-readable JSON")
    p_delete = sub.add_parser("delete-doc", help="Delete all indexed chunks for a document" )
    p_delete.add_argument("document_id", help="Document ID, e.g. ACH_OPERATIONS_MANUAL")
    p_delete.add_argument( "--confirm",  action="store_true",help="Confirm permanent deletion from ChromaDB")
    p_parse = sub.add_parser("parse"); p_parse.add_argument("path")
    p_query = sub.add_parser("query"); p_query.add_argument("question"); p_query.add_argument("--retrieve-only", action="store_true")
    p_triage = sub.add_parser("triage"); p_triage.add_argument("question"); p_triage.add_argument("--retrieve-only", action="store_true")
    p_eval = sub.add_parser("evaluate"); p_eval.add_argument("--dataset", default="tests/evaluation/test_cases.jsonl"); p_eval.add_argument("--output", default="data/processed/evaluation_results.json")
    args = parser.parse_args()

    if args.command in ("query", "triage"):
        from .workflow.engine import SupportWorkflow
        result = SupportWorkflow().run(args.question, generate_answer=not args.retrieve_only)
        if args.command == "query":
            # Backward-compatible query output now includes triage and workflow metadata.
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    if args.command == "evaluate":
        from .evaluation.case_study_evaluator import evaluate_dataset
        report = evaluate_dataset(args.dataset)
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2)); return
    if args.command == "parse":
        doc = to_canonical_document(args.path)
        print(json.dumps({"document_id": doc.document_id, "document_name": doc.document_name, "document_type": doc.metadata,
            "blocks": [{"type": b.block_type, "section": b.section, "page": b.page_number, "sheet": b.sheet_name, "row": b.row_number, "text": b.text} for b in doc.blocks]}, indent=2, ensure_ascii=False)); return
    if args.command in ("list-docs", "documents"):
        documents = VectorIndexer().list_documents()
        if args.as_json:
            print(json.dumps({"total_documents": len(documents), "documents": documents}, indent=2, ensure_ascii=False))
        elif not documents:
            print("No indexed documents found in the configured ChromaDB collection.")
        else:
            print(f"Indexed documents: {len(documents)}\n")
            headers = ("DOCUMENT ID", "DOCUMENT NAME", "TYPE", "CATEGORY", "CHUNKS")
            rows = [
                (d["document_id"], d["document_name"], d["document_type"], d["category"], str(d["chunk_count"]))
                for d in documents
            ]
            widths = [max(len(headers[i]), *(len(row[i]) for row in rows)) for i in range(len(headers))]
            print(" | ".join(headers[i].ljust(widths[i]) for i in range(len(headers))))
            print("-+-".join("-" * width for width in widths))
            for row in rows:
                print(" | ".join(row[i].ljust(widths[i]) for i in range(len(headers))))
        return
    if args.command == "delete-doc":
        result = VectorIndexer().delete_document(
        document_id=args.document_id,
        confirm=args.confirm
        )
        print(json.dumps(result, indent=2))
        return
    path = Path(args.path)
    if path.is_dir():
        results = ingest_folder(path, index=args.index); all_chunks=[]; summaries=[]
        for result in results:
            all_chunks.extend(result.pop("chunks", [])); summaries.append(result)
        if all_chunks: write_jsonl(all_chunks, args.output)
        print(json.dumps({"results": summaries, "total_chunks": len(all_chunks), "output": args.output if all_chunks else None}, indent=2))
    else:
        result = ingest_file(path, index=args.index); chunks = result.pop("chunks", [])
        if chunks: write_jsonl(chunks, args.output); result["output"] = args.output
        print(json.dumps(result, indent=2))
if __name__ == "__main__": main()
