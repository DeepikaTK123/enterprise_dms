import { Box, Paper, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { api, type Role } from '../api/client';
import PageHeader from '../components/PageHeader';

export default function RolesPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['roles'],
    queryFn: async () => (await api.get<Role[]>('/roles')).data,
  });

  return (
    <Box sx={{ p: 3 }}>
      <PageHeader title="Roles & Permissions" subtitle="System roles and their access levels." />
      <Paper sx={{ borderRadius: 3, overflow: 'hidden' }}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Role</TableCell>
              <TableCell>Description</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {isLoading && <TableRow><TableCell colSpan={2}>Loading...</TableCell></TableRow>}
            {(data || []).map((role) => (
              <TableRow key={role.id}>
                <TableCell sx={{ fontWeight: 600, textTransform: 'capitalize' }}>{role.name}</TableCell>
                <TableCell>{role.description || '—'}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
        <Typography sx={{ p: 2, fontSize: '0.8rem', color: 'text.secondary' }}>
          Role assignment is managed via the Users page.
        </Typography>
      </Paper>
    </Box>
  );
}
