import logging
import os
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from backend.models.schemas import Citation

logger = logging.getLogger(__name__)

CHROMA_DIR = os.getenv("CHROMA_DIR", "./chroma_store")
PDF_DIR = os.getenv("PDF_DIR", "./pdfs")

_vectorstore: Chroma | None = None


def reset_vectorstore() -> None:
    global _vectorstore
    _vectorstore = None
    logger.info("Vectorstore reset — will re-index on next query")


def list_documents() -> list[dict]:
    pdf_path = Path(PDF_DIR)
    if not pdf_path.exists():
        return []
    return [
        {"name": f.name, "size_kb": round(f.stat().st_size / 1024, 1)}
        for f in sorted(pdf_path.glob("*.pdf"), key=lambda f: f.stat().st_mtime, reverse=True)
    ]


def _get_embeddings():
    return OpenAIEmbeddings(model="text-embedding-3-small")


def load_vectorstore() -> Chroma:
    global _vectorstore
    if _vectorstore is not None:
        return _vectorstore

    embeddings = _get_embeddings()
    pdf_path = Path(PDF_DIR)

    if not pdf_path.exists() or not list(pdf_path.glob("*.pdf")):
        logger.warning("No PDFs found in %s — loading empty vectorstore", PDF_DIR)
        _vectorstore = Chroma(persist_directory=CHROMA_DIR, embedding_function=embeddings)
        return _vectorstore

    docs = []
    for pdf_file in pdf_path.glob("*.pdf"):
        logger.info("Loading PDF: %s", pdf_file.name)
        loader = PyPDFLoader(str(pdf_file))
        pages = loader.load()
        for page in pages:
            page.metadata["source"] = pdf_file.name
        docs.extend(pages)

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
    chunks = splitter.split_documents(docs)
    logger.info("Indexed %d chunks from %d PDF pages", len(chunks), len(docs))

    _vectorstore = Chroma.from_documents(
        chunks, embeddings, persist_directory=CHROMA_DIR
    )
    return _vectorstore


SYSTEM_PROMPT = """You are a helpful support assistant. Answer the user's question using ONLY the context below.

Rules:
- If you can answer confidently from context, set needs_escalation to false.
- If the question cannot be answered from context, or the user explicitly asks for human help, set needs_escalation to true.
- Always include citations listing the source filename and page number for each supporting chunk.
- Respond with valid JSON only — no markdown fences, no extra text.

Context:
{context}

Required JSON format:
{{
  "answer": "<your answer here>",
  "needs_escalation": <true|false>,
  "citations": [
    {{"source": "<filename>", "page": <page_number>}}
  ]
}}"""


def query_rag(query: str) -> dict:
    vs = load_vectorstore()
    retriever = vs.as_retriever(search_kwargs={"k": 5})
    relevant_docs = retriever.invoke(query)

    context = "\n\n".join(
        f"[{doc.metadata.get('source', 'unknown')}, Page {doc.metadata.get('page', 0) + 1}]\n{doc.page_content}"
        for doc in relevant_docs
    )

    llm = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=0,
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human", "{query}"),
    ])

    parser = JsonOutputParser()
    chain = prompt | llm | parser

    logger.info("Running RAG chain for query: %s", query[:80])
    result = chain.invoke({"context": context, "query": query})

    citations = [
        Citation(source=c["source"], page=c["page"])
        for c in result.get("citations", [])
    ]

    return {
        "answer": result.get("answer", ""),
        "needs_escalation": result.get("needs_escalation", False),
        "citations": citations,
    }
