import { useEffect, useState } from 'react';
import {
  Alert, Box, Button, Dialog, DialogActions, DialogContent, DialogTitle,
  MenuItem, Paper, Table, TableBody, TableCell, TableHead, TableRow, TextField,
} from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, getApiErrorMessage, type Role, type User } from '../api/client';
import PageHeader from '../components/PageHeader';

export default function UsersPage() {
  const [open, setOpen] = useState(false);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [roleId, setRoleId] = useState('');
  const [error, setError] = useState('');
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ['users'],
    queryFn: async () => (await api.get<{ items: User[] }>('/users')).data,
  });

  const { data: roles, isLoading: rolesLoading, isError: rolesError } = useQuery({
    queryKey: ['roles'],
    queryFn: async () => (await api.get<Role[]>('/roles')).data,
  });

  useEffect(() => {
    if (open) {
      setError('');
      setFullName('');
      setEmail('');
      setPassword('');
      const defaultRole = roles?.find((r) => r.name === 'employee') ?? roles?.[0];
      setRoleId(defaultRole?.id || '');
    }
  }, [open, roles]);

  const createUser = useMutation({
    mutationFn: () => api.post('/users', { full_name: fullName, email, password, role_id: roleId }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      setOpen(false);
    },
    onError: (err: unknown) => {
      setError(getApiErrorMessage(err, 'Failed to create user.'));
    },
  });

  const toggleActive = useMutation({
    mutationFn: ({ id, is_active }: { id: string; is_active: boolean }) =>
      api.patch(`/users/${id}`, { is_active }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['users'] }),
  });

  const deleteUser = useMutation({
    mutationFn: (id: string) => api.delete(`/users/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['users'] }),
  });

  const canCreate = fullName.trim() && email.trim() && password.length >= 8 && roleId;

  return (
    <Box sx={{ p: 3 }}>
      <PageHeader
        title="User Management"
        subtitle="Create and manage system users."
        action={<Button variant="contained" onClick={() => setOpen(true)}>Add User</Button>}
      />
      <Paper sx={{ borderRadius: 3, overflow: 'hidden' }}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Name</TableCell>
              <TableCell>Email</TableCell>
              <TableCell>Role</TableCell>
              <TableCell>Status</TableCell>
              <TableCell align="right">Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {isLoading && (
              <TableRow><TableCell colSpan={5}>Loading users...</TableCell></TableRow>
            )}
            {!isLoading && !(data?.items || []).length && (
              <TableRow><TableCell colSpan={5}>No users found.</TableCell></TableRow>
            )}
            {(data?.items || []).map((user) => (
              <TableRow key={user.id}>
                <TableCell>{user.full_name}</TableCell>
                <TableCell>{user.email}</TableCell>
                <TableCell sx={{ textTransform: 'capitalize' }}>{user.role.name}</TableCell>
                <TableCell>{user.is_active ? 'Active' : 'Inactive'}</TableCell>
                <TableCell align="right">
                  <Button size="small" onClick={() => toggleActive.mutate({ id: user.id, is_active: !user.is_active })}>
                    {user.is_active ? 'Deactivate' : 'Activate'}
                  </Button>
                  <Button size="small" color="error" onClick={() => deleteUser.mutate(user.id)}>Delete</Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Paper>

      <Dialog open={open} onClose={() => !createUser.isPending && setOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Create User</DialogTitle>
        <DialogContent>
          {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
          {rolesError && (
            <Alert severity="warning" sx={{ mb: 2 }}>
              Could not load roles. Refresh the page and try again.
            </Alert>
          )}
          <TextField
            fullWidth
            label="Full Name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            sx={{ mt: 1, mb: 2 }}
          />
          <TextField
            fullWidth
            label="Email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            sx={{ mb: 2 }}
          />
          <TextField
            fullWidth
            label="Password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            helperText="Minimum 8 characters"
            sx={{ mb: 2 }}
          />
          <TextField
            select
            fullWidth
            label="Role"
            value={roleId}
            onChange={(e) => setRoleId(e.target.value)}
            disabled={rolesLoading || !roles?.length}
            helperText={rolesLoading ? 'Loading roles...' : !roles?.length ? 'No roles available' : 'Select a role for this user'}
          >
            <MenuItem value="" disabled>Select a role</MenuItem>
            {(roles || []).map((r) => (
              <MenuItem key={r.id} value={r.id}>{r.name}</MenuItem>
            ))}
          </TextField>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)} disabled={createUser.isPending}>Cancel</Button>
          <Button
            variant="contained"
            onClick={() => createUser.mutate()}
            disabled={!canCreate || createUser.isPending || rolesLoading || !roles?.length}
          >
            {createUser.isPending ? 'Creating...' : 'Create'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
