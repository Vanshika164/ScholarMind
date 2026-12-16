export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface ResearchTask {
  id: string;
  title: string;
  description: string;
  search_query: string;
  target_source_types: string[];
  status: string;
  retry_count: number;
}

export interface CollectedSource {
  id: string;
  url: string;
  canonical_url: string;
  title: string;
  source_type: string;
  provider: string;
  published_date?: string | null;
  authors: string[];
  snippet: string;
  credibility_score: number;
  is_duplicate: boolean;
}

export interface ExtractedDocumentSummary {
  id: string;
  source_id: string;
  word_count: number;
  chunk_count: number;
  extraction_method: string;
}

export interface ResearchFinding {
  id: string;
  category: string;
  claim: string;
  summary: string;
  verification_status: "verified" | "conflicting" | "unsupported" | string;
  confidence_score: number;
  conflict_notes?: string | null;
  citation_source_ids: string[];
  evidence_excerpts: string[];
}

export interface AgentExecutionLog {
  id: string;
  agent_name: string;
  stage: string;
  status: string;
  message: string;
  duration_ms?: number | null;
  metadata_json: Record<string, unknown>;
  created_at: string;
}

export interface ResearchQuerySummary {
  id: string;
  project_id: string;
  query_text: string;
  depth: "quick" | "standard" | "deep" | string;
  max_sources: number;
  status: string;
  current_stage: string;
  progress_percent: number;
  approval_status: string;
  created_at: string;
  updated_at: string;
  completed_at?: string | null;
}

export interface ResearchQueryDetail extends ResearchQuerySummary {
  plan_json?: {
    refined_topic?: string;
    research_objectives?: string[];
    information_needed?: string[];
    methodology_outline?: string;
  } | null;
  analysis_json?: {
    executive_summary?: string;
    patterns_and_themes?: string[];
    comparative_insights?: string;
    advantages?: string[];
    limitations?: string[];
    research_gaps?: string[];
  } | null;
  human_feedback?: string | null;
  error_message?: string | null;
  tasks: ResearchTask[];
  sources: CollectedSource[];
  documents: ExtractedDocumentSummary[];
  findings: ResearchFinding[];
  execution_logs: AgentExecutionLog[];
  has_report: boolean;
}

export interface ResearchProject {
  id: string;
  title: string;
  description: string;
  status: string;
  created_at: string;
  updated_at: string;
  queries: ResearchQuerySummary[];
}

export interface ReportReference {
  number: number;
  id: string;
  title: string;
  url: string;
  provider: string;
  source_type: string;
  published_date?: string | null;
  authors: string[];
  credibility_score: number;
}

export interface GeneratedReport {
  id: string;
  query_id: string;
  title: string;
  sections_json: Record<string, string>;
  markdown_content: string;
  citation_count: number;
  created_at: string;
  references: ReportReference[];
}

export interface ChatCitation {
  number: number;
  source_id: string;
  title: string;
  url: string;
  score: number;
  excerpt: string;
}

export interface ChatMessage {
  id: string;
  query_id: string;
  role: "user" | "assistant";
  content: string;
  citations_json: ChatCitation[];
  created_at: string;
}
