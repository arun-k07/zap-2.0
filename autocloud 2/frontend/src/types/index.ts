// ── Auth ─────────────────────────────────────────────────────────────────────
export interface LoginRequest {
  email: string;
  password: string;
  mfa_code?: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  mfa_required: boolean;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  status: string;
  mfa_enabled: boolean;
  last_login_at: string | null;
  created_at: string;
}

// ── IPAM ──────────────────────────────────────────────────────────────────────
export interface IPAMBlock {
  id: string;
  cidr: string;
  name: string;
  description?: string;
  provider: 'aws' | 'azure' | 'gcp';
  region: string;
  environment: string;
  status: string;
  utilization_pct?: number;
  tags: Record<string, string>;
}

export interface IPAMSubnet {
  id: string;
  block_id: string;
  cidr: string;
  name: string;
  subnet_type: 'public' | 'private' | 'transit';
  availability_zone?: string;
  status: string;
  cloud_resource_id?: string;
  tags: Record<string, string>;
}

export interface CIDRConflictResponse {
  cidr: string;
  has_conflict: boolean;
  conflicts: string[];
}

export interface UtilizationResponse {
  tenant_id: string;
  total_ips: number;
  used_ips: number;
  free_ips: number;
  utilization_pct: number;
  blocks: BlockSummary[];
}

export interface BlockSummary {
  block_id: string;
  cidr: string;
  name: string;
  provider: string;
  environment: string;
  total_ips: number;
  used_ips: number;
  utilization_pct: number;
  subnet_count: number;
}

// ── Provisioning ───────────────────────────────────────────────────────────────
export interface FormField {
  name: string;
  label: string;
  type: 'text' | 'select' | 'number' | 'checkbox' | 'textarea';
  required: boolean;
  placeholder?: string;
  default?: string | number | boolean;
  options?: string[];
  min?: number;
  max?: number;
  validation?: string;
  help_text: string;
  enterprise_guidance: string;
  compliance_hint: string;
}

export interface ResourceTypeSchema {
  resource_type: string;
  display_name: string;
  description: string;
  provider: string;
  fields: FormField[];
  compliance_hints: string[];
}

export interface ProvisioningRequest {
  id: string;
  resource_type: string;
  resource_name: string;
  environment: string;
  provider: string;
  status: string;
  requires_approval: boolean;
  terraform_code?: string;
  opa_result?: Record<string, unknown>;
  created_at: string;
}

export interface TerraformPreview {
  resource_type: string;
  terraform_code: string;
  compliance_notes: string[];
}

// ── Compliance ────────────────────────────────────────────────────────────────
export interface ComplianceFinding {
  id: string;
  finding_id: string;
  title: string;
  severity: 'critical' | 'high' | 'medium' | 'low' | 'informational';
  status: string;
  framework?: string;
  control_id?: string;
  remediation_guidance?: string;
  detected_by?: string;
  first_detected_at: string;
  last_detected_at: string;
}

// ── LandingZone ───────────────────────────────────────────────────────────────
export interface LandingZone {
  id: string;
  name: string;
  environment: string;
  status: string;
  region: string;
  compliance_score?: number;
  drift_detected: boolean;
  created_at: string;
}

// ── Pipeline ──────────────────────────────────────────────────────────────────
export interface Pipeline {
  id: string;
  pipeline_number: number;
  name: string;
  status: string;
  trigger_type: string;
  started_at?: string;
  completed_at?: string;
  duration_seconds?: number;
  approval_required: boolean;
  created_at: string;
}

// ── Pagination ────────────────────────────────────────────────────────────────
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface ApiError {
  error: string;
  message: string;
  request_id?: string;
}
