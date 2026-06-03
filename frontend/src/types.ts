export type Role = 'manager' | 'entry_clerk' | 'reviewer';

export interface User {
  account_id: string;
  username: string;
  display_name: string;
  role: Role;
  status: '启用' | '禁用';
}