import { Box, Chip, List, ListItemButton, ListItemText, Paper } from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { api, type Share } from '../api/client';
import PageHeader from '../components/PageHeader';

export default function SharedPage() {
  const navigate = useNavigate();
  const { data, isLoading } = useQuery({
    queryKey: ['shared'],
    queryFn: async () => (await api.get<Share[]>('/shared-with-me')).data,
  });

  return (
    <Box sx={{ p: 3 }}>
      <PageHeader title="Shared With Me" subtitle="Documents others have shared with you." />
      <Paper sx={{ borderRadius: 3 }}>
        <List>
          {isLoading && <ListItemText sx={{ p: 2 }} primary="Loading..." />}
          {(data || []).map((share) => (
            <ListItemButton key={share.id} onClick={() => navigate(`/documents/${share.document_id}`)}>
              <ListItemText
                primary={share.document?.title || `Document ${share.document_id.slice(0, 8)}...`}
                secondary={`Permission: ${share.permission} · Shared ${new Date(share.created_at).toLocaleDateString()}`}
              />
              <Chip label={share.permission} size="small" />
            </ListItemButton>
          ))}
          {!isLoading && !data?.length && (
            <ListItemText sx={{ p: 2 }} primary="No shared documents." />
          )}
        </List>
      </Paper>
    </Box>
  );
}
