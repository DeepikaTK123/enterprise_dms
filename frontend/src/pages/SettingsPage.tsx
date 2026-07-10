import { Box, Button, Paper, Typography } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';
import { formatRoleLabel } from '../constants/branding';
import PageHeader from '../components/PageHeader';

export default function SettingsPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <Box sx={{ p: 3 }}>
      <PageHeader title="Settings" subtitle="Your account and application preferences." />
      <Paper sx={{ p: 3, borderRadius: 3, mb: 2 }}>
        <Typography variant="h6" gutterBottom>Profile</Typography>
        <Typography><strong>Name:</strong> {user?.full_name || '—'}</Typography>
        <Typography sx={{ mt: 1 }}><strong>Email:</strong> {user?.email || '—'}</Typography>
        <Typography sx={{ mt: 1 }}><strong>Role:</strong> {formatRoleLabel(user?.role.name)}</Typography>
        <Typography sx={{ mt: 1 }}><strong>Status:</strong> {user?.is_active ? 'Active' : 'Inactive'}</Typography>
      </Paper>
      <Paper sx={{ p: 3, borderRadius: 3 }}>
        <Typography variant="h6" gutterBottom>Session</Typography>
        <Button variant="outlined" color="error" onClick={handleLogout}>Sign Out</Button>
      </Paper>
    </Box>
  );
}
