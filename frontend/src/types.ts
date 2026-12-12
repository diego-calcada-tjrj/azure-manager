export interface AppConfig {
  organization: string;
  project: string;
  team: string;
  area: string;
  pbi_type: string;
  task_type: string;
}

export const defaultConfig: AppConfig = {
  organization: '',
  project: '',
  team: '',
  area: 'eproc\\eproc\\DIDEP',
  pbi_type: 'Product Backlog Item',
  task_type: 'Task',
};

export interface Sprint {
  id: string;
  name: string;
  path: string;
  start: string;
  finish: string | null;
  position?: 'past' | 'current' | 'future' | '';
}

export interface SprintWindow {
  sprints: Sprint[];
  total: number;
  has_older: boolean;
  has_newer: boolean;
}

export interface SprintCapacity {
  total_capacity_per_day: number;
  total_individual_days_off: number;
  members_with_capacity: number;
  team_days_off: Array<{ start: string; end: string }>;
}

export interface WorkItem {
  id: string | number;
  title: string;
  type: string;
  parent: string | number | null;
  state: string;
  assigned_to: string;
  assigned_identity: string;
  assigned_to_me: boolean;
  description: string;
  tags: string;
  area: string;
}

export interface CommandEntry {
  id: number;
  timestamp: string;
  command: string;
  status: 'running' | 'success' | 'error';
  duration_ms: number | null;
  result: string;
  has_response: boolean;
  response?: string;
}

export type ConnectionState =
  | 'connected'
  | 'checking'
  | 'auth_pending'
  | 'configure'
  | 'cli_missing'
  | 'login_required'
  | 'login_blocked'
  | 'permission_denied'
  | 'auth_failed'
  | 'error';

export interface ConnectionStatus {
  state: ConnectionState;
  detail: string;
  user_name?: string;
}

export interface AuthState {
  running: boolean;
  output: string;
  success: boolean | null;
}
