import { Box } from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, type Document } from '../api/client';
import PageHeader from '../components/PageHeader';
import DocumentTable from '../components/DocumentTable';

export default function TrashPage() {
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ['trash'],
    queryFn: async () => (await api.get<{ items: Document[] }>('/documents/trash')).data,
  });

  const restoreMutation = useMutation({
    mutationFn: (id: string) => api.post(`/documents/${id}/restore`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['trash'] });
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });

  return (
    <Box sx={{ p: 3 }}>
      <PageHeader title="Trash" subtitle="Deleted documents can be restored from here." />
      <DocumentTable
        documents={data?.items || []}
        loading={isLoading}
        showRestore
        onRestore={(id) => restoreMutation.mutate(id)}
        emptyMessage="Trash is empty."
      />
    </Box>
  );
}
