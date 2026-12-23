from pathlib import Path
from typing import Annotated

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

from app.core.config import get_settings
from app.rag.documents import Document, load_documents
from app.tools.knowledge import search_runbooks as search_runbooks_impl

mcp = MCPServer(
    name="opspilot-knowledge",
    instructions=(
        "ShopLite's operational knowledge: runbooks, policies and postmortems. "
        "Use search_runbooks with terms from the evidence, then read a full document with "
        "the kb://documents/{doc_id} resource. Deprecated documents are never returned by search."
    ),
)

READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=False)


def _documents() -> dict[str, Document]:
    return {
        doc.doc_id: doc for doc in load_documents(Path(get_settings().knowledge_path))
    }


@mcp.tool(annotations=READ_ONLY)
async def search_runbooks(
    query: Annotated[
        str,
        Field(
            description="Specific terms from the evidence: exception names, error messages, endpoints, commit SHAs."
        ),
    ],
) -> dict:
    """Search ShopLite's runbooks, policies and postmortems. Returns up to 3 relevant sections with
    their source, or no results when nothing relevant exists."""
    return await search_runbooks_impl(query)


@mcp.tool(annotations=READ_ONLY)
def list_documents(
    kind: Annotated[
        str | None,
        Field(description="Optional filter: runbook, policy, postmortem or handbook."),
    ] = None,
) -> dict:
    """List the knowledge base's documents with their id, kind, status and last review date."""
    documents = [
        {
            "doc_id": doc.doc_id,
            "title": doc.title,
            "kind": doc.kind,
            "status": doc.status,
            "last_reviewed": doc.last_reviewed,
            "uri": f"kb://documents/{doc.doc_id}",
        }
        for doc in _documents().values()
        if kind is None or doc.kind == kind
    ]
    return {"count": len(documents), "documents": documents}


@mcp.resource("kb://documents/{doc_id}", mime_type="text/markdown")
def read_document(doc_id: str) -> str:
    """The full text of one document. Deprecated documents carry a warning banner."""
    doc = _documents().get(doc_id)
    if doc is None:
        raise ValueError(
            f"Unknown document '{doc_id}'. Call list_documents to see valid ids."
        )
    header = f"# {doc.title}\n\nid: {doc.doc_id} | kind: {doc.kind} | status: {doc.status} | last reviewed: {doc.last_reviewed}\n\n"
    if doc.status == "deprecated":
        header = (
            "> WARNING: this document is DEPRECATED. Do not follow its instructions; "
            "it is kept only for history.\n\n" + header
        )
    return header + doc.body


@mcp.prompt()
def investigate_incident(symptom: str) -> str:
    """A starting prompt for investigating a ShopLite incident with this server's knowledge."""
    return (
        f"A ShopLite incident was reported: {symptom}\n\n"
        "1. Identify the exact error messages or metrics involved.\n"
        "2. Call search_runbooks with those exact terms, not the wording above.\n"
        "3. Read the most relevant document in full via its kb://documents/{doc_id} resource.\n"
        "4. Recommend next steps that cite the document, e.g. (RB-001 > Mitigation). "
        "If no document applies, say so instead of inventing a procedure."
    )


if __name__ == "__main__":
    mcp.run()
