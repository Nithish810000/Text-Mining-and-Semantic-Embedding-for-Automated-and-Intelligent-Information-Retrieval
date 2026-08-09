export type Evidence = {
  id: string;
  title: string;
  source_type: "document" | "system";
  source_url?: string;
  excerpt: string;
  page_number?: number;
  section?: string;
  category?: string;
  relevance: number;
  dense_score?: number;
  sparse_score?: number;
  reranker_score?: number;
  retrieved_at: string;
};

export type TraceStep = {
  id: string;
  label: string;
  detail: string;
  status: "complete" | "running" | "skipped";
  duration_ms?: number;
};

export type Verification = {
  supported: boolean;
  citation_coverage: number;
  freshness_verified: boolean;
  missing_evidence: string[];
  retry_required: boolean;
};

export type ChatResponse = {
  answer: string;
  citations: Evidence[];
  trace: TraceStep[];
  verification: Verification;
  retrieved_at: string;
  model: string;
  route?: {
    category: string;
    confidence: number;
    filter_applied: boolean;
    strategy: "category-filtered" | "global";
  };
  retrieval?: {
    dense_candidates: number;
    sparse_candidates: number;
    fused_candidates: number;
    reranked_candidates: number;
    latency_ms: number;
  };
};

export type Document = {
  id: string;
  title: string;
  source_type: string;
  chunk_count: number;
  uploaded_at: string;
  status: "ready" | "processing";
  size_label: string;
  category: string;
  classification_confidence: number;
  language: string;
  keywords: string[];
};

export type CorpusAnalytics = {
  document_count: number;
  chunk_count: number;
  category_distribution: Record<string, number>;
  average_chunks_per_document: number;
  indexed_languages: Record<string, number>;
  retrieval_mode: string;
  embedding_model: string;
  reranker_model: string;
};
