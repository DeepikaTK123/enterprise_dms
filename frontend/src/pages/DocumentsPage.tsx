import { useState } from 'react';
import { Box, Button } from '@mui/material';
import UploadIcon from '@mui/icons-material/Upload';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, type Document } from '../api/client';
import PageHeader from '../components/PageHeader';
import DocumentTable from '../components/DocumentTable';
import UploadDialog from '../components/UploadDialog';

export default function DocumentsPage() {
  const [uploadOpen, setUploadOpen] = useState(false);
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ['documents'],
    queryFn: async () => (await api.get<{ items: Document[] }>('/documents', { params: { page_size: 100 } })).data,
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/documents/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['documents'] }),
  });

  const favoriteMutation = useMutation({
    mutationFn: (id: string) => api.post(`/documents/${id}/favorite`),
  });

  return (
    <Box sx={{ p: 3 }}>
      <PageHeader
        title="Documents"
        subtitle="Upload, manage, and organize your documents."
        action={
          <Button variant="contained" startIcon={<UploadIcon />} onClick={() => setUploadOpen(true)}>
            Upload Document
          </Button>
        }
      />
      <DocumentTable
        documents={data?.items || []}
        loading={isLoading}
        showDelete
        showFavorite
        onDelete={(id) => deleteMutation.mutate(id)}
        onFavorite={(id) => favoriteMutation.mutate(id)}
      />
      <UploadDialog open={uploadOpen} onClose={() => setUploadOpen(false)} />
    </Box>
  );
}
