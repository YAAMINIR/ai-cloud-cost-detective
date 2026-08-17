export interface ResourceGroup {
  name: string;
  location: string;
  id: string;
  tags: Record<string, string>;
}

export type Severity = "high" | "medium" | "low";

export interface Issue {
  resource_name: string;
  resource_type: string;
  issue_type: string;
  severity: Severity;
  explanation: string;
  fix_command: string;
}

export interface AnalysisResult {
  summary: string;
  issues: Issue[];
  estimated_savings: string;
}

export interface HistoryItem {
  id: string;
  resource_group: string;
  resources_scanned: number;
  issues_found: number;
  estimated_savings: string;
  status: string;
  created_at: string;
}

export interface AnalysisDetail extends HistoryItem {
  analysis_result: AnalysisResult;
}

export interface ProgressMessage {
  stage: string;
  message: string;
  result?: AnalysisResult;
  resources_scanned?: number;
  issues_found?: number;
}
