from app.infrastructure.clients.pageindex_client import PageIndexClient


async def get_document_from_pageindex(document_id: str):
    client = PageIndexClient()
    tree = await client.poll_document_tree(doc_id=document_id)
    return {"document_id": document_id, "tree": tree}