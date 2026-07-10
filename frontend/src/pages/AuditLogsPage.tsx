import { Box, Chip, Paper, Table, TableBody, TableCell, TableHead, TableRow } from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { api, type AuditLog } from '../api/client';
import PageHeader from '../components/PageHeader';

export default function AuditLogsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['audit-logs'],
    queryFn: async () => (await api.get<{ items: AuditLog[] }>('/audit-logs')).data,
  });

  return (
    <Box sx={{ p: 3 }}>
      <PageHeader title="Audit Logs" subtitle="System activity and security audit trail." />
      <Paper sx={{ borderRadius: 3, overflow: 'hidden' }}>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Time</TableCell>
              <TableCell>Action</TableCell>
              <TableCell>Resource</TableCell>
              <TableCell>User</TableCell>
              <TableCell>IP</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {isLoading && <TableRow><TableCell colSpan={5}>Loading...</TableCell></TableRow>}
            {(data?.items || []).map((log) => (
              <TableRow key={log.id}>
                <TableCell>{new Date(log.created_at).toLocaleString()}</TableCell>
                <TableCell><Chip label={log.action} size="small" /></TableCell>
                <TableCell>{log.resource_type}{log.resource_id ? ` · ${log.resource_id.slice(0, 8)}` : ''}</TableCell>
                <TableCell>{log.user_id ? log.user_id.slice(0, 8) + '...' : '—'}</TableCell>
                <TableCell>{log.ip_address || '—'}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Paper>
    </Box>
  );
}
