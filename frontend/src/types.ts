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
