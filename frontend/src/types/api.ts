export type JobStatus =
  | "pending"
  | "running"
  | "completed"
  | "failed";

export interface User {
  id: string;
  email: string;
  created_at: string;
}

export interface ResearchJob {
  id: string;
  question: string;
  status: JobStatus;
  created_at: string;
  updated_at: string;
}

export interface ResearchReport {
  job_id: string;
  report: string;
}

export interface JobCreate {
  question: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface ApiErrorResponse {
  detail: unknown;
}