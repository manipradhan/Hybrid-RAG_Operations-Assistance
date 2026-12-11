from .query_analyzer import analyze_query
from .query_rewriter import rewrite_query
from .retrieval_planner import plan_retrieval
from .hybrid_retriever import HybridRetriever
from .parent_retriever import expand_parent_context
from .context_builder import build_context
#added
from ..enrichment.authority_resolver import resolve_precedence  
import logging

logger = logging.getLogger(__name__)

class QueryService:
    def __init__(self, use_reranker=True):
        self.retriever = HybridRetriever()
        self.reranker = None
        if use_reranker:
            try:
                from .reranker import CrossEncoderReranker
                self.reranker = CrossEncoderReranker()
                logger.debug("#--->> Called CrossEncoderReranker--->>>")
            except Exception:
                self.reranker = None

    def retrieve(self, question):
        info = analyze_query(question)
        queries = rewrite_query(info)
        plan = plan_retrieval(info)
        hits = self.retriever.search(queries[0], plan["top_k_dense"], plan["top_k_sparse"],
                                    plan["top_k_fused"], plan["filters"])
        if self.reranker:
            hits = self.reranker.rerank(info["normalized_query"], hits, plan["top_k_reranked"])
            logger.debug("#--->> Done LLM based reranking")
        else:
            hits = hits[:plan["top_k_reranked"]]
            logger.debug("#--->> Done reranking without LLM")
        hits = expand_parent_context(hits)
        hits = resolve_precedence(hits)
        #added
        return {"question": question, "query_info": info, "retrieved_chunks": hits,
                "context": build_context(hits)}
