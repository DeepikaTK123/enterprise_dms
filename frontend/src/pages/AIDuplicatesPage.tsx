import { useState } from 'react';
import { Box, Button, Chip, Paper, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { api, type Document, type DuplicateDoc } from '../api/client';
import PageHeader from '../components/PageHeader';

function DuplicateRow({ doc }: { doc: Document }) {
  const navigate = useNavigate();
  const [checked, setChecked] = useState(false);
  const { data: duplicates, isFetching } = useQuery({
    queryKey: ['duplicates', doc.id],
    queryFn: async () => (await api.get<DuplicateDoc[]>(`/documents/${doc.id}/duplicates`)).data,
    enabled: checked,
  });

  return (
    <>
      <TableRow>
        <TableCell>{doc.title}</TableCell>
        <TableCell>
          <Button size="small" onClick={() => setChecked(true)} disabled={isFetching}>
            {isFetching ? 'Checking...' : 'Find Duplicates'}
          </Button>
        </TableCell>
        <TableCell>
          {checked && (
            <Typography variant="body2">
              {duplicates?.length ? `${duplicates.length} potential duplicate(s)` : 'No duplicates found'}
            </Typography>
          )}
        </TableCell>
      </TableRow>
      {duplicates?.map((d) => (
        <TableRow key={d.id} hover sx={{ cursor: 'pointer' }} onClick={() => navigate(`/documents/${d.id}`)}>
          <TableCell sx={{ pl: 4 }}>↳ {d.title}</TableCell>
          <TableCell colSpan={2}><Chip label="duplicate" size="small" color="warning" /></TableCell>
        </TableRow>
      ))}
    </>
  );
}

export default function AIDuplicatesPage() {
  const { data: docs, isLoading } = useQuery({
    queryKey: ['documents-dup'],
    queryFn: async () => (await api.get<{ items: Document[] }>('/documents', { params: { page_size: 100 } })).data,
  });

  return (
    <Box sx={{ p: 3 }}>
      <PageHeader title="Duplicate Detection" subtitle="Find semantically similar documents." />
      <Paper sx={{ borderRadius: 3, overflow: 'hidden' }}>
        <Table>
          <TableHead>
            <TableRow><TableCell>Document</TableCell><TableCell>Action</TableCell><TableCell>Results</TableCell></TableRow>
          </TableHead>
          <TableBody>
            {isLoading && <TableRow><TableCell colSpan={3}>Loading...</TableCell></TableRow>}
            {(docs?.items || []).map((d) => <DuplicateRow key={d.id} doc={d} />)}
          </TableBody>
        </Table>
      </Paper>
    </Box>
  );
}
