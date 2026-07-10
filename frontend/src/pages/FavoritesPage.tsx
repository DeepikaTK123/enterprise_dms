import { Box, Chip, List, ListItemButton, ListItemText, Paper } from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { api, type Favorite } from '../api/client';
import PageHeader from '../components/PageHeader';

export default function FavoritesPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ['favorites'],
    queryFn: async () => (await api.get<{ items: Favorite[] }>('/favorites')).data,
  });

  const unfavorite = useMutation({
    mutationFn: (docId: string) => api.delete(`/documents/${docId}/favorite`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['favorites'] }),
  });

  return (
    <Box sx={{ p: 3 }}>
      <PageHeader title="Favorites" subtitle="Your starred documents." />
      <Paper sx={{ borderRadius: 3 }}>
        <List>
          {isLoading && <ListItemText sx={{ p: 2 }} primary="Loading..." />}
          {(data?.items || []).map((fav) => fav.document && (
            <ListItemButton key={fav.id} onClick={() => navigate(`/documents/${fav.document!.id}`)}>
              <ListItemText primary={fav.document.title} secondary={fav.document.current_version?.mime_type} />
              <Chip
                label="Remove"
                size="small"
                onClick={(e) => { e.stopPropagation(); unfavorite.mutate(fav.document_id); }}
              />
            </ListItemButton>
          ))}
          {!isLoading && !data?.items?.length && (
            <ListItemText sx={{ p: 2 }} primary="No favorites yet." />
          )}
        </List>
      </Paper>
    </Box>
  );
}
