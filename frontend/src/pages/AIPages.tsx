import type { ReactNode } from 'react';
import { Box, Chip, Paper, Table, TableBody, TableCell, TableHead, TableRow } from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { api, type AIResult, type Document } from '../api/client';
import PageHeader from '../components/PageHeader';

function useDocumentsWithAI() {
  const { data: docs, isLoading } = useQuery({
    queryKey: ['documents-ai'],
    queryFn: async () => (await api.get<{ items: Document[] }>('/documents', { params: { page_size: 100 } })).data,
  });

  return { docs: docs?.items || [], isLoading };
}

function AIDocRow({ doc, field }: { doc: Document; field: 'summary' | 'classification' | 'tags' | 'entities' }) {
  const navigate = useNavigate();
  const { data: ai } = useQuery({
    queryKey: ['ai', doc.id],
    queryFn: async () => (await api.get<AIResult>(`/documents/${doc.id}/ai`)).data,
  });

  let content: ReactNode = '—';
  if (field === 'summary') content = ai?.summary || 'Not processed';
  if (field === 'classification') content = ai?.classification ? <Chip label={ai.classification} size="small" /> : 'Not classified';
  if (field === 'tags') content = (ai?.tags || []).map((t) => <Chip key={t.id} label={t.name} size="small" sx={{ mr: 0.5 }} />) || '—';
  if (field === 'entities') content = ai?.entities ? JSON.stringify(ai.entities).slice(0, 80) + '...' : '—';

  return (
    <TableRow hover sx={{ cursor: 'pointer' }} onClick={() => navigate(`/documents/${doc.id}`)}>
      <TableCell>{doc.title}</TableCell>
      <TableCell><Chip label={ai?.status || 'pending'} size="small" /></TableCell>
      <TableCell>{content}</TableCell>
    </TableRow>
  );
}

export function AISummaryPage() {
  const { docs, isLoading } = useDocumentsWithAI();
  return (
    <Box sx={{ p: 3 }}>
      <PageHeader title="AI Summary" subtitle="View AI-generated summaries for your documents." />
      <Paper sx={{ borderRadius: 3, overflow: 'hidden' }}>
        <Table>
          <TableHead><TableRow><TableCell>Document</TableCell><TableCell>Status</TableCell><TableCell>Summary</TableCell></TableRow></TableHead>
          <TableBody>
            {isLoading && <TableRow><TableCell colSpan={3}>Loading...</TableCell></TableRow>}
            {docs.map((d) => <AIDocRow key={d.id} doc={d} field="summary" />)}
          </TableBody>
        </Table>
      </Paper>
    </Box>
  );
}

export function AITagsPage() {
  const { docs, isLoading } = useDocumentsWithAI();
  return (
    <Box sx={{ p: 3 }}>
      <PageHeader title="AI Tags" subtitle="Auto-generated tags for your documents." />
      <Paper sx={{ borderRadius: 3, overflow: 'hidden' }}>
        <Table>
          <TableHead><TableRow><TableCell>Document</TableCell><TableCell>Status</TableCell><TableCell>Tags</TableCell></TableRow></TableHead>
          <TableBody>
            {isLoading && <TableRow><TableCell colSpan={3}>Loading...</TableCell></TableRow>}
            {docs.map((d) => <AIDocRow key={d.id} doc={d} field="tags" />)}
          </TableBody>
        </Table>
      </Paper>
    </Box>
  );
}

export function AIClassificationPage() {
  const { docs, isLoading } = useDocumentsWithAI();
  return (
    <Box sx={{ p: 3 }}>
      <PageHeader title="AI Classification" subtitle="Document categories assigned by AI." />
      <Paper sx={{ borderRadius: 3, overflow: 'hidden' }}>
        <Table>
          <TableHead><TableRow><TableCell>Document</TableCell><TableCell>Status</TableCell><TableCell>Classification</TableCell></TableRow></TableHead>
          <TableBody>
            {isLoading && <TableRow><TableCell colSpan={3}>Loading...</TableCell></TableRow>}
            {docs.map((d) => <AIDocRow key={d.id} doc={d} field="classification" />)}
          </TableBody>
        </Table>
      </Paper>
    </Box>
  );
}

export function AIEntitiesPage() {
  const { docs, isLoading } = useDocumentsWithAI();
  return (
    <Box sx={{ p: 3 }}>
      <PageHeader title="Entity Extraction" subtitle="Entities extracted from document content." />
      <Paper sx={{ borderRadius: 3, overflow: 'hidden' }}>
        <Table>
          <TableHead><TableRow><TableCell>Document</TableCell><TableCell>Status</TableCell><TableCell>Entities</TableCell></TableRow></TableHead>
          <TableBody>
            {isLoading && <TableRow><TableCell colSpan={3}>Loading...</TableCell></TableRow>}
            {docs.map((d) => <AIDocRow key={d.id} doc={d} field="entities" />)}
          </TableBody>
        </Table>
      </Paper>
    </Box>
  );
}
