import type { WorkItem } from '../types';

export interface WorkItemGroup {
  parents: WorkItem[];
  children: Map<string, WorkItem[]>;
  ungrouped: WorkItem[];
}

export function groupWorkItems(items: WorkItem[], taskType: string): WorkItemGroup {
  const parents = items.filter(item => item.type.toLocaleLowerCase('pt-BR') !== taskType);
  const parentIds = new Set(parents.map(item => String(item.id)));
  const children = new Map<string, WorkItem[]>();
  const ungrouped: WorkItem[] = [];

  for (const item of items) {
    if (item.type.toLocaleLowerCase('pt-BR') !== taskType) continue;
    const parentId = String(item.parent ?? '');
    if (!parentIds.has(parentId)) {
      ungrouped.push(item);
      continue;
    }
    children.set(parentId, [...(children.get(parentId) ?? []), item]);
  }
  return { parents, children, ungrouped };
}

export function getDisplayedWorkItems(items: WorkItem[], assignedOnly: boolean, taskType: string) {
  const byId = new Map(items.map(item => [String(item.id), item]));
  const visible = assignedOnly ? items.filter(item => item.assigned_to_me) : items;
  const displayed = new Map(visible.map(item => [String(item.id), item]));
  const contextParentIds = new Set<string>();

  for (const task of visible) {
    if (task.type.toLocaleLowerCase('pt-BR') !== taskType) continue;
    const parent = byId.get(String(task.parent ?? ''));
    if (!parent) continue;
    displayed.set(String(parent.id), parent);
    if (assignedOnly && parent.type.toLocaleLowerCase('pt-BR') !== taskType && !parent.assigned_to_me) {
      contextParentIds.add(String(parent.id));
    }
  }
  return { items: [...displayed.values()], contextParentIds };
}
