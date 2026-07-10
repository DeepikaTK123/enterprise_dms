import { Box } from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { api, type Document } from '../api/client';
import PageHeader from '../components/PageHeader';
import DocumentTable from '../components/DocumentTable';

export default function RecentPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['recent'],
    queryFn: async () => (await api.get<{ items: Document[] }>('/recent-documents')).data,
  });

  return (
    <Box sx={{ p: 3 }}>
      <PageHeader title="Recent" subtitle="Documents you've viewed recently." />
      <DocumentTable documents={data?.items || []} loading={isLoading} emptyMessage="No recent documents yet." />
    </Box>
  );
}
