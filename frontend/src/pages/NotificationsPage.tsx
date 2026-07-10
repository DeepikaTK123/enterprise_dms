import { Box, Button, List, ListItemButton, ListItemText, Paper } from '@mui/material';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api, type Notification } from '../api/client';
import PageHeader from '../components/PageHeader';

export default function NotificationsPage() {
  const queryClient = useQueryClient();
  const { data } = useQuery({
    queryKey: ['notifications'],
    queryFn: async () => (await api.get('/notifications')).data,
  });

  const markAll = useMutation({
    mutationFn: () => api.post('/notifications/read-all'),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  });

  const markRead = useMutation({
    mutationFn: (id: string) => api.patch(`/notifications/${id}/read`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  });

  return (
    <Box sx={{ p: 3 }}>
      <PageHeader
        title="Notifications"
        subtitle="Stay updated on document activity."
        action={<Button onClick={() => markAll.mutate()}>Mark all read</Button>}
      />
      <Paper sx={{ borderRadius: 3 }}>
        <List>
        {(data?.items || []).map((n: Notification) => (
          <ListItemButton key={n.id} onClick={() => !n.is_read && markRead.mutate(n.id)}
            sx={{ bgcolor: n.is_read ? 'transparent' : 'action.hover', mb: 1, borderRadius: 1 }}>
            <ListItemText primary={n.title} secondary={`${n.message} · ${new Date(n.created_at).toLocaleString()}`} />
          </ListItemButton>
        ))}
        </List>
      </Paper>
    </Box>
  );
}
