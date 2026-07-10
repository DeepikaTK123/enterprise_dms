export const DISPLAY_USER = {
  name: 'Deepika TK',
  role: 'Admin',
  initials: 'DT',
};

export function getUserInitials(fullName?: string): string {
  if (!fullName?.trim()) return 'U';
  return fullName
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() || '')
    .join('');
}

export function formatRoleLabel(roleName?: string): string {
  if (!roleName) return 'User';
  if (roleName.length <= 4) return roleName.toUpperCase();
  return roleName.charAt(0).toUpperCase() + roleName.slice(1);
}

export const COLORS = {
  navy: '#0B1930',
  navyLight: '#132743',
  navyHover: '#1a3354',
  primary: '#3B82F6',
  primaryDark: '#2563EB',
  background: '#F4F7FB',
  border: '#E5EAF2',
  textPrimary: '#0F172A',
  textSecondary: '#64748B',
  success: '#10B981',
  danger: '#EF4444',
  warning: '#F59E0B',
  purple: '#8B5CF6',
};
