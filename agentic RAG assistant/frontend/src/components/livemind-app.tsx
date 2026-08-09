"use client";

import Link from "next/link";
import {
  ArrowUpRight,
  BarChart3,
  Binary,
  BookOpen,
  Boxes,
  BrainCircuit,
  Check,
  ChevronRight,
  CircleDot,
  Database,
  FileSearch,
  FileStack,
  FileText,
  FlaskConical,
  Menu,
  Network,
  Search,
  Send,
  ShieldCheck,
  Sparkles,
  Target,
  UploadCloud,
  Waypoints,
  X,
} from "lucide-react";
import { FormEvent, useEffect, useRef, useState } from "react";
import { askTEIR, getAnalytics, getDocuments, uploadDocument } from "@/lib/api";
import type { ChatResponse, CorpusAnalytics, Document, Evidence } from "@/lib/types";

type View = "research" | "library" | "evaluations";
type Message = { id: string; role: "user" | "assistant"; content: string; response?: ChatResponse };

const sampleDocuments: Document[] = [
  { id: "demo-1", title: "Transformer Models — Survey.pdf", source_type: "PDF", chunk_count: 28, uploaded_at: "Demo corpus", status: "ready", size_label: "1.8 MB", category: "Artificial Intelligence", classification_confidence: 0.94, language: "English", keywords: ["transformer models", "attention", "neural networks"] },
  { id: "demo-2", title: "Database Transaction Notes.md", source_type: "MD", chunk_count: 12, uploaded_at: "Demo corpus", status: "ready", size_label: "86 KB", category: "Databases", classification_confidence: 0.91, language: "English", keywords: ["transactions", "isolation levels", "sql"] },
  { id: "demo-3", title: "Threat Detection Report.pdf", source_type: "PDF", chunk_count: 19, uploaded_at: "Demo corpus", status: "ready", size_label: "924 KB", category: "Cybersecurity", classification_confidence: 0.89, language: "English", keywords: ["intrusion detection", "malware", "network traffic"] },
];

const sampleEvidence: Evidence[] = [
  { id: "e1", title: "Transformer Models — Survey.pdf", source_type: "document", excerpt: "Regularization methods reduce overfitting by constraining the learned representation. Common approaches include dropout, weight decay, early stopping, and data augmentation.", page_number: 14, section: "Regularization", category: "Artificial Intelligence", relevance: 0.93, dense_score: 0.84, sparse_score: 0.71, reranker_score: 0.93, retrieved_at: new Date().toISOString() },
  { id: "e2", title: "Transformer Models — Survey.pdf", source_type: "document", excerpt: "Validation loss can be monitored during training, stopping optimization once generalization performance begins to degrade.", page_number: 15, section: "Early stopping", category: "Artificial Intelligence", relevance: 0.87, dense_score: 0.78, sparse_score: 0.64, reranker_score: 0.87, retrieved_at: new Date().toISOString() },
];

const sampleResponse: ChatResponse = {
  answer: "The indexed survey identifies **dropout, weight decay, early stopping, and data augmentation** as techniques for reducing overfitting [1]. It also recommends monitoring validation loss and stopping training when generalization begins to degrade [2].\n\nThis answer is limited to the indexed evidence above.",
  citations: sampleEvidence,
  trace: [
    { id: "t1", label: "Classified and routed the query", detail: "Artificial Intelligence · 91% confidence · category-filtered", status: "complete", duration_ms: 8 },
    { id: "t2", label: "Ran dense + BM25 retrieval", detail: "30 dense · 30 sparse candidates", status: "complete", duration_ms: 41 },
    { id: "t3", label: "Fused and reranked evidence", detail: "RRF fused 25; selected 6 diverse passages", status: "complete", duration_ms: 23 },
    { id: "t4", label: "Verified citations", detail: "All answer claims are grounded", status: "complete", duration_ms: 6 },
  ],
  verification: { supported: true, citation_coverage: 1, freshness_verified: true, missing_evidence: [], retry_required: false },
  retrieved_at: new Date().toISOString(),
  model: "Grounded local synthesis",
  route: { category: "Artificial Intelligence", confidence: 0.91, filter_applied: true, strategy: "category-filtered" },
  retrieval: { dense_candidates: 30, sparse_candidates: 30, fused_candidates: 25, reranked_candidates: 20, latency_ms: 72 },
};

const emptyResponse: ChatResponse = {
  answer: "",
  citations: [],
  trace: [],
  verification: { supported: false, citation_coverage: 0, freshness_verified: false, missing_evidence: [], retry_required: false },
  retrieved_at: "",
  model: "",
  retrieval: { dense_candidates: 0, sparse_candidates: 0, fused_candidates: 0, reranked_candidates: 0, latency_ms: 0 },
};

const sampleAnalytics: CorpusAnalytics = {
  document_count: 3,
  chunk_count: 59,
  category_distribution: { "Artificial Intelligence": 1, Databases: 1, Cybersecurity: 1 },
  average_chunks_per_document: 19.7,
  indexed_languages: { English: 3 },
  retrieval_mode: "Dense + BM25 + RRF + reranking",
  embedding_model: "Local hashing baseline (384d)",
  reranker_model: "Qwen/Qwen3-Reranker-0.6B",
};

const starterPrompts = [
  "What techniques reduce overfitting?",
  "Explain database isolation levels",
  "How is malicious network activity detected?",
];

function cx(...values: Array<string | false | null | undefined>) {
  return values.filter(Boolean).join(" ");
}

function BrandMark() {
  return <span className="brand-mark" aria-hidden="true"><FileStack size={19} /><i /><i /></span>;
}

function Sidebar({ view, open, close }: { view: View; open: boolean; close: () => void }) {
  const links = [
    { id: "research" as const, href: "/", label: "Ask", icon: FileSearch },
    { id: "library" as const, href: "/library", label: "Library", icon: BookOpen },
    { id: "evaluations" as const, href: "/evaluations", label: "Analytics", icon: BarChart3 },
  ];
  return <>
    <button className={cx("scrim", open && "visible")} onClick={close} aria-label="Close navigation" />
    <aside className={cx("sidebar", open && "open")}>
      <div className="brand"><BrandMark /><div><strong>TEIR Lab</strong><span>Document intelligence research</span></div><button className="icon-button close-nav" onClick={close} aria-label="Close navigation"><X size={18} /></button></div>
      <div className="workspace-label">Text mining · semantic retrieval</div>
      <nav>{links.map(({ id, href, label, icon: Icon }) => <Link className={cx("nav-link", view === id && "active")} href={href} key={id} onClick={close}><Icon size={18} /><span>{label}</span>{view === id && <ChevronRight size={15} />}</Link>)}</nav>
      <div className="pipeline-mini">
        <span>Retrieval pipeline</span>
        {["Query classification", "Dense + BM25", "RRF fusion", "Evidence reranking"].map((item, index) => <div key={item}><b>{index + 1}</b>{item}</div>)}
      </div>
      <div className="privacy"><ShieldCheck size={17} /><div><strong>Evidence first</strong><span>Answers refuse weak context</span></div></div>
    </aside>
  </>;
}

function Header({ title, description, openMenu }: { title: string; description: string; openMenu: () => void }) {
  return <header className="topbar"><button className="icon-button menu" onClick={openMenu} aria-label="Open navigation"><Menu size={20} /></button><div><h1>{title}</h1><p>{description}</p></div><span className="system-pill"><i />Pipeline ready</span></header>;
}

function FormattedAnswer({ text }: { text: string }) {
  const blocks = text.split(/(\*\*.*?\*\*|\[\d+\])/g);
  return <>{blocks.map((block, index) => {
    if (block.startsWith("**")) return <strong key={index}>{block.slice(2, -2)}</strong>;
    if (/^\[\d+\]$/.test(block)) return <span className="citation" key={index}>{block.slice(1, -1)}</span>;
    return block.split("\n").map((line, lineIndex) => <span key={`${index}-${lineIndex}`}>{line}{lineIndex < block.split("\n").length - 1 && <br />}</span>);
  })}</>;
}

function SourceCard({ source, index }: { source: Evidence; index: number }) {
  return <article className="source-card">
    <div className="source-number">{index + 1}</div>
    <div className="source-main"><div className="source-title"><strong>{source.title}</strong><span>{Math.round(source.relevance * 100)}% match</span></div><p>{source.excerpt}</p><div className="source-meta"><span>{source.category}</span>{source.section && <span>{source.section}</span>}{source.page_number && <span>Page {source.page_number}</span>}</div></div>
    <div className="score-stack"><span>Dense <b>{Math.round((source.dense_score ?? 0) * 100)}</b></span><span>BM25 <b>{Math.round((source.sparse_score ?? 0) * 100)}</b></span><span>Rerank <b>{Math.round((source.reranker_score ?? source.relevance) * 100)}</b></span></div>
  </article>;
}

function Trace({ response }: { response: ChatResponse }) {
  if (!response.trace.length) return <aside className="trace-panel"><div className="panel-heading"><div><span>Retrieval trace</span><strong>Awaiting a research query</strong></div><Network size={20} /></div><div className="trace-empty"><Waypoints size={28} /><strong>The decision path will appear here.</strong><p>Classification confidence, candidate counts, RRF fusion, reranking, and evidence validation remain visible after each run.</p></div><div className="trace-preview">{["Classify query", "Route corpus", "Retrieve dense + sparse", "Fuse and rerank", "Verify evidence"].map((item, index) => <div key={item}><span>{String(index + 1).padStart(2, "0")}</span><p>{item}</p></div>)}</div></aside>;
  return <aside className="trace-panel"><div className="panel-heading"><div><span>Retrieval trace</span><strong>Why this answer?</strong></div><Network size={20} /></div>
    <div className="route-card"><span>Predicted category</span><strong>{response.route?.category ?? "Global search"}</strong><div><i style={{ width: `${(response.route?.confidence ?? 0) * 100}%` }} /></div><small>{Math.round((response.route?.confidence ?? 0) * 100)}% confidence · {response.route?.filter_applied ? "filter applied" : "global fallback"}</small></div>
    <div className="trace-list">{response.trace.map((item) => <div className="trace-item" key={item.id}><span><Check size={12} /></span><div><strong>{item.label}</strong><p>{item.detail}</p></div><small>{item.duration_ms}ms</small></div>)}</div>
    <div className="context-gate"><ShieldCheck size={17} /><div><strong>{response.verification.supported ? "Evidence gate passed" : "Evidence is incomplete"}</strong><span>{Math.round(response.verification.citation_coverage * 100)}% citation coverage</span></div></div>
  </aside>;
}

function ResearchView({ openMenu }: { openMenu: () => void }) {
  const [messages, setMessages] = useState<Message[]>([{ id: "welcome", role: "assistant", content: "Ask a question about your indexed documents. I’ll classify the intent, search semantic and keyword indexes, rerank the evidence, and cite the exact source." }]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [response, setResponse] = useState(emptyResponse);
  const [demoNotice, setDemoNotice] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, loading]);

  async function submit(event?: FormEvent) {
    event?.preventDefault();
    const query = input.trim();
    if (!query || loading) return;
    setInput(""); setLoading(true); setDemoNotice(false);
    setMessages((items) => [...items, { id: crypto.randomUUID(), role: "user", content: query }]);
    try {
      const result = await askTEIR(query);
      setResponse(result);
      setMessages((items) => [...items, { id: crypto.randomUUID(), role: "assistant", content: result.answer, response: result }]);
    } catch {
      setDemoNotice(true);
      setResponse(sampleResponse);
      setMessages((items) => [...items, { id: crypto.randomUUID(), role: "assistant", content: sampleResponse.answer, response: sampleResponse }]);
    } finally { setLoading(false); }
  }

  return <div className="view"><Header title="Research console" description="Classifier-aware hybrid retrieval with grounded citations" openMenu={openMenu} /><div className="research-grid">
    <main className="chat" id="main-content"><div className="chat-scroll">
      <section className="hero"><div className="hero-copy"><span className="kicker"><FlaskConical size={14} />Academic document intelligence system</span><p className="project-title">Text Mining and Semantic Embedding for Automated Document Classification and Intelligent Information Retrieval</p><h2>Mine meaning. <span className="headline-visual" aria-hidden="true"><Binary size={24} /><i /><Waypoints size={24} /></span><br />Retrieve <em>evidence.</em></h2><p>Incoming documents are cleaned, classified, and indexed as structure-aware passages. Questions are routed through dense and sparse retrieval before reranking and grounded answer generation.</p></div><div className="hero-model" aria-label="Classifier-aware retrieval architecture"><div className="model-head"><span>System architecture</span><b>V1</b></div><div className="model-flow"><div><span>01</span><p><strong>Text mine</strong><small>structure + metadata</small></p></div><i /><div><span>02</span><p><strong>Classify</strong><small>category + confidence</small></p></div><i /><div><span>03</span><p><strong>Retrieve</strong><small>dense + BM25 + RRF</small></p></div><i /><div><span>04</span><p><strong>Ground</strong><small>rerank + cite</small></p></div></div></div></section>
      {demoNotice && <div className="demo-notice">Backend unavailable — showing a clearly marked sample retrieval so the interface remains explorable.</div>}
      <div className="messages">{messages.map((message) => <div className={cx("message", message.role)} key={message.id}><div className="message-label">{message.role === "user" ? "Researcher" : "TEIR system"}</div><div className="message-bubble"><FormattedAnswer text={message.content} /></div>{message.response && <div className="answer-proof"><ShieldCheck size={14} />Grounded in {message.response.citations.length} passages · {message.response.retrieval?.latency_ms ?? 0}ms retrieval</div>}{message.response && <div className="sources"><div className="sources-heading"><strong>Supporting evidence</strong><span>Dense, lexical, and reranker scores</span></div>{message.response.citations.map((source, index) => <SourceCard key={source.id} source={source} index={index} />)}</div>}</div>)}
      {loading && <div className="retrieval-skeleton" role="status" aria-label="Classifying and searching the corpus"><span /><span /><span /><p>Classifying query and retrieving evidence…</p></div>}<div ref={endRef} /></div>
    </div><div className="composer-area"><div className="suggestions">{starterPrompts.map((prompt) => <button key={prompt} onClick={() => setInput(prompt)}>{prompt}</button>)}</div><form className="composer" onSubmit={submit}><label className="sr-only" htmlFor="research-query">Research question</label><textarea id="research-query" rows={1} value={input} onChange={(event) => setInput(event.target.value)} onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); submit(); } }} placeholder="Ask a question grounded in your documents…" /><button disabled={!input.trim() || loading} aria-label="Send question"><Send size={18} /></button></form><p>Answers use retrieved evidence only. Insufficient context produces a refusal.</p></div></main>
    <Trace response={response} />
  </div></div>;
}

function ConfidenceRing({ value }: { value: number }) {
  return <span className="confidence-ring" style={{ "--confidence": `${value * 360}deg` } as React.CSSProperties}><b>{Math.round(value * 100)}</b></span>;
}

function LibraryView({ openMenu }: { openMenu: () => void }) {
  const [documents, setDocuments] = useState(sampleDocuments);
  const [query, setQuery] = useState("");
  const [uploading, setUploading] = useState(false);
  const [notice, setNotice] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  useEffect(() => { getDocuments().then((result) => { if (result.length) setDocuments(result); }).catch(() => undefined); }, []);
  const filtered = documents.filter((document) => `${document.title} ${document.category} ${document.keywords.join(" ")}`.toLowerCase().includes(query.toLowerCase()));

  async function upload(files?: FileList | null) {
    if (!files?.length) return;
    const selected = Array.from(files);
    setUploading(true); setNotice("");
    try { const created = await Promise.all(selected.map(uploadDocument)); setDocuments((items) => [...created, ...items]); setNotice(`${created.length} document${created.length === 1 ? " was" : "s were"} mined, classified, chunked, and indexed.`); }
    catch { setNotice("The backend is offline, so the documents were not persisted. Start FastAPI and try again."); }
    finally { setUploading(false); }
  }

  return <div className="view"><Header title="Document corpus" description={`${documents.length} classified sources · ${documents.reduce((sum, item) => sum + item.chunk_count, 0)} structure-aware chunks`} openMenu={openMenu} /><main className="page" id="main-content">
    <section className="page-hero"><div><span className="kicker"><Boxes size={14} />Text mining & automated classification</span><p className="section-index">MODULES 01—05</p><h2>Build the corpus.<br /><em>Preserve its structure.</em></h2><p>PDF, DOCX, PPTX, text, Markdown, and HTML enter one research pipeline for cleaning, keyphrase extraction, classification, contextual chunking, and dual indexing.</p></div><button className="primary" onClick={() => inputRef.current?.click()} disabled={uploading}><UploadCloud size={17} />{uploading ? "Processing documents…" : "Upload documents"}</button><input ref={inputRef} hidden multiple type="file" accept=".pdf,.docx,.pptx,.txt,.md,.html" onChange={(event) => upload(event.target.files)} /></section>
    {notice && <div className="notice"><CircleDot size={16} />{notice}</div>}
    <section className="ingestion-strip">{[{ icon: FileText, title: "Parse", text: "Layout + pages" }, { icon: Sparkles, title: "Mine", text: "Clean + keywords" }, { icon: Target, title: "Classify", text: "Category + confidence" }, { icon: Database, title: "Index", text: "Dense + BM25" }].map(({ icon: Icon, title, text }, index) => <div key={title}><span><Icon size={17} /></span><p><strong>{title}</strong><small>{text}</small></p>{index < 3 && <ChevronRight size={15} />}</div>)}</section>
    <section className="library-toolbar"><div><strong>Indexed documents</strong><span>Search by title, category, or extracted keyphrase</span></div><label><Search size={16} /><span className="sr-only">Filter the document corpus</span><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Filter the corpus" /></label></section>
    <section className="document-list">{filtered.map((document, index) => <article className="document-row" style={{ "--row-index": index } as React.CSSProperties} key={document.id}><div className="file-glyph"><FileText size={21} /><span>{document.source_type}</span></div><div className="document-info"><div><span className="category-tag">{document.category}</span><span>{document.language}</span></div><h3>{document.title}</h3><p>{document.keywords.length ? document.keywords.join(" · ") : "Keywords will appear after text mining"}</p></div><div className="document-stats"><span><b>{document.chunk_count}</b> chunks</span><span><b>{document.size_label}</b> size</span></div><div className="classification"><ConfidenceRing value={document.classification_confidence} /><p><strong>Classification confidence</strong><span>{document.classification_confidence >= .75 ? "Category filter eligible" : "Global-search fallback"}</span></p></div></article>)}{!filtered.length && <div className="empty-state"><FileSearch size={28} /><strong>No document matches this filter.</strong><p>Search by filename, predicted category, or extracted keyphrase.</p></div>}</section>
  </main></div>;
}

function AnalyticsView({ openMenu }: { openMenu: () => void }) {
  const [analytics, setAnalytics] = useState(sampleAnalytics);
  const [sample, setSample] = useState(true);
  useEffect(() => { getAnalytics().then((result) => { setAnalytics(result); setSample(false); }).catch(() => undefined); }, []);
  const categories = Object.entries(analytics.category_distribution);
  const maxCategory = Math.max(1, ...categories.map(([, value]) => value));
  return <div className="view"><Header title="Evaluation laboratory" description="Classification, retrieval, generation, and system metrics" openMenu={openMenu} /><main className="page" id="main-content">
    <section className="page-hero analytics-hero"><div><span className="kicker"><BarChart3 size={14} />Retrieval evaluation & ablation</span><p className="section-index">MODULE 09</p><h2>Measure the retrieval.<br /><em>Defend the result.</em></h2><p>The study compares keyword, dense, hybrid, reranked, and classifier-aware configurations. Corpus statistics are live; quality metrics remain unscored until a labeled query set is supplied.</p></div><span className={cx("data-state", sample && "sample")}><i />{sample ? "Sample corpus preview" : "Live index data"}</span></section>
    <section className="metric-grid"><article><span>Documents</span><strong>{analytics.document_count}</strong><p>classified sources</p></article><article><span>Chunks</span><strong>{analytics.chunk_count}</strong><p>searchable passages</p></article><article><span>Avg. chunks</span><strong>{analytics.average_chunks_per_document}</strong><p>per document</p></article><article><span>Retrieval</span><strong>4-stage</strong><p>dense → sparse → RRF → rerank</p></article></section>
    <section className="analytics-grid"><article className="analytics-card"><div className="card-title"><div><strong>Category distribution</strong><span>Automatic document classifications</span></div><Target size={19} /></div><div className="category-chart">{categories.map(([name, value]) => <div key={name}><span>{name}</span><div><i style={{ width: `${(value / maxCategory) * 100}%` }} /></div><b>{value}</b></div>)}</div></article>
      <article className="analytics-card stack-card"><div className="card-title"><div><strong>Active stack</strong><span>Runtime configuration</span></div><BrainCircuit size={19} /></div><dl><div><dt>Embedding</dt><dd>{analytics.embedding_model}</dd></div><div><dt>Retrieval</dt><dd>{analytics.retrieval_mode}</dd></div><div><dt>Reranker target</dt><dd>{analytics.reranker_model}</dd></div><div><dt>Languages</dt><dd>{Object.entries(analytics.indexed_languages).map(([language, count]) => `${language} (${count})`).join(", ") || "None indexed"}</dd></div></dl></article>
    </section>
    <section className="evaluation-matrix"><div className="matrix-heading"><div><strong>Research evaluation matrix</strong><span>Run these against a manually verified query set</span></div><span>Awaiting labels</span></div>{["BM25 only", "Dense baseline", "Dense + BM25 + RRF", "Hybrid + reranking", "Classifier-aware hybrid + reranking"].map((name, index) => <div className="matrix-row" key={name}><span>{String(index + 1).padStart(2, "0")}</span><strong>{name}</strong><div>{["Recall@5", "MRR", "nDCG@10", "Faithfulness"].map((metric) => <i key={metric}>{metric}<b>—</b></i>)}</div><button title="Add labeled evaluation data first">Not measured <ArrowUpRight size={13} /></button></div>)}</section>
  </main></div>;
}

export function TEIRApp({ initialView = "research" }: { initialView?: View }) {
  const [open, setOpen] = useState(false);
  return <div className="app"><a href="#main-content" className="skip-link">Skip to content</a><Sidebar view={initialView} open={open} close={() => setOpen(false)} />{initialView === "research" ? <ResearchView openMenu={() => setOpen(true)} /> : initialView === "library" ? <LibraryView openMenu={() => setOpen(true)} /> : <AnalyticsView openMenu={() => setOpen(true)} />}</div>;
}
