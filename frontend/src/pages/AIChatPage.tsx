import { useState } from 'react';
import { Box, Button, List, ListItem, ListItemText, MenuItem, Paper, TextField, Typography } from '@mui/material';
import { useMutation, useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { api, type ChatMessage, type Document } from '../api/client';
import PageHeader from '../components/PageHeader';

export default function AIChatPage() {
  const [docId, setDocId] = useState('');
  const [message, setMessage] = useState('');
  const [history, setHistory] = useState<ChatMessage[]>([]);
  const navigate = useNavigate();

  const { data: docs } = useQuery({
    queryKey: ['documents-for-ai'],
    queryFn: async () => (await api.get<{ items: Document[] }>('/documents', { params: { page_size: 100 } })).data,
  });

  const chat = useMutation({
    mutationFn: () => api.post(`/documents/${docId}/chat`, { message }),
    onSuccess: (res) => setHistory(res.data.messages),
  });

  return (
    <Box sx={{ p: 3 }}>
      <PageHeader title="AI Chat (RAG)" subtitle="Chat with your documents using AI." />
      <Paper sx={{ p: 2, mb: 2, borderRadius: 3 }}>
        <TextField
          select fullWidth label="Select document" value={docId}
          onChange={(e) => setDocId(e.target.value)} sx={{ mb: 2 }}
        >
          {(docs?.items || []).map((d) => (
            <MenuItem key={d.id} value={d.id}>{d.title}</MenuItem>
          ))}
        </TextField>
        {docId && (
          <Button size="small" onClick={() => navigate(`/documents/${docId}`)}>Open document</Button>
        )}
      </Paper>
      <Paper sx={{ p: 2, borderRadius: 3, minHeight: 300 }}>
        <List>
          {history.map((m, i) => (
            <ListItem key={i} alignItems="flex-start">
              <ListItemText primary={m.role} secondary={m.content} />
            </ListItem>
          ))}
        </List>
        {!history.length && <Typography color="text.secondary">Select a document and start chatting.</Typography>}
        <Box sx={{ display: 'flex', gap: 1, mt: 2 }}>
          <TextField fullWidth value={message} onChange={(e) => setMessage(e.target.value)} placeholder="Ask anything about the document..." disabled={!docId} />
          <Button variant="contained" disabled={!docId || !message} onClick={() => { chat.mutate(); setMessage(''); }}>Send</Button>
        </Box>
      </Paper>
    </Box>
  );
}
