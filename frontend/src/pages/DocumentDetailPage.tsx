import { useEffect, useRef, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  Box, Button, Chip, Dialog, DialogActions, DialogContent, DialogTitle,
  MenuItem, Paper, Tab, Tabs, TextField, Typography, List, ListItem, ListItemText,
} from '@mui/material';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api, type AIResult, type ChatMessage, type DocumentVersion, type Share, type User } from '../api/client';
import PageHeader from '../components/PageHeader';
import { formatFileSize } from '../api/client';

export default function DocumentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [tab, setTab] = useState(0);
  const [chatInput, setChatInput] = useState('');
  const [chatHistory, setChatHistory] = useState<ChatMessage[]>([]);
  const [editOpen, setEditOpen] = useState(false);
  const [shareOpen, setShareOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [shareUserId, setShareUserId] = useState('');
  const [sharePermission, setSharePermission] = useState('view');
  const versionRef = useRef<HTMLInputElement>(null);
  const queryClient = useQueryClient();

  const { data: doc } = useQuery({
    queryKey: ['document', id],
    queryFn: async () => (await api.get(`/documents/${id}`)).data,
    enabled: !!id,
  });

  const { data: versions } = useQuery({
    queryKey: ['versions', id],
    queryFn: async () => (await api.get<DocumentVersion[]>(`/documents/${id}/versions`)).data,
    enabled: !!id,
  });

  const { data: shares } = useQuery({
    queryKey: ['shares', id],
    queryFn: async () => (await api.get<Share[]>(`/documents/${id}/shares`)).data,
    enabled: !!id && tab === 3,
  });

  const { data: users } = useQuery({
    queryKey: ['users-list'],
    queryFn: async () => (await api.get<{ items: User[] }>('/users')).data,
    enabled: shareOpen,
    retry: false,
  });

  const { data: ai } = useQuery({
    queryKey: ['ai', id],
    queryFn: async () => (await api.get<AIResult>(`/documents/${id}/ai`)).data,
    enabled: !!id,
    refetchInterval: (q) => (q.state.data?.status === 'processing' ? 3000 : false),
  });

  const processAI = useMutation({
    mutationFn: () => api.post(`/documents/${id}/ai/process`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['ai', id] }),
  });

  const favorite = useMutation({ mutationFn: () => api.post(`/documents/${id}/favorite`) });
  const unfavorite = useMutation({ mutationFn: () => api.delete(`/documents/${id}/favorite`) });

  const updateDoc = useMutation({
    mutationFn: () => api.patch(`/documents/${id}`, { title, description }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['document', id] });
      setEditOpen(false);
    },
  });

  const deleteDoc = useMutation({
    mutationFn: () => api.delete(`/documents/${id}`),
    onSuccess: () => { window.location.href = '/documents'; },
  });

  const shareDoc = useMutation({
    mutationFn: () => api.post(`/documents/${id}/shares`, { user_id: shareUserId, permission: sharePermission }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['shares', id] });
      setShareOpen(false);
    },
  });

  const revokeShare = useMutation({
    mutationFn: (shareId: string) => api.delete(`/shares/${shareId}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['shares', id] }),
  });

  const uploadVersion = useMutation({
    mutationFn: async (file: File) => {
      const form = new FormData();
      form.append('file', file);
      return api.post(`/documents/${id}/versions`, form);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['document', id] });
      queryClient.invalidateQueries({ queryKey: ['versions', id] });
    },
  });

  const chat = useMutation({
    mutationFn: (message: string) => api.post(`/documents/${id}/chat`, { message }),
    onSuccess: (res) => setChatHistory(res.data.messages),
  });

  const recordRecent = useMutation({ mutationFn: () => api.post(`/documents/${id}/recent`) });

  useEffect(() => {
    if (id) recordRecent.mutate();
  }, [id]);

  useEffect(() => {
    if (doc) {
      setTitle(doc.title);
      setDescription(doc.description || '');
    }
  }, [doc]);

  return (
    <Box sx={{ p: 3 }}>
      <PageHeader
        title={doc?.title || 'Document'}
        subtitle={doc?.current_version?.mime_type}
        action={
          <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
            <Button variant="outlined" onClick={() => setEditOpen(true)}>Edit</Button>
            <Button variant="outlined" onClick={() => favorite.mutate()}>Favorite</Button>
            <Button variant="outlined" onClick={() => unfavorite.mutate()}>Unfavorite</Button>
            <Button variant="outlined" onClick={() => setShareOpen(true)}>Share</Button>
            <Button variant="outlined" color="error" onClick={() => deleteDoc.mutate()}>Delete</Button>
            <Button variant="contained" onClick={async () => {
              try {
                const { data } = await api.get(`/documents/${id}/download`);
                window.open(data.url, '_blank');
              } catch {
                window.open(`/api/v1/documents/${id}/content`, '_blank');
              }
            }}>Download</Button>
          </Box>
        }
      />

      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }}>
        <Tab label="Overview" />
        <Tab label="AI Analysis" />
        <Tab label="Chat" />
        <Tab label="Versions & Shares" />
      </Tabs>

      {tab === 0 && (
        <Paper sx={{ p: 3, borderRadius: 3 }}>
          <Typography><strong>Description:</strong> {doc?.description || 'N/A'}</Typography>
          <Typography sx={{ mt: 1 }}><strong>Status:</strong> {doc?.status}</Typography>
          <Typography sx={{ mt: 1 }}><strong>MIME:</strong> {doc?.current_version?.mime_type}</Typography>
          <Typography sx={{ mt: 1 }}><strong>Size:</strong> {formatFileSize(doc?.current_version?.file_size_bytes)}</Typography>
          <Typography sx={{ mt: 1 }}><strong>Version:</strong> {doc?.current_version?.version_number}</Typography>
        </Paper>
      )}

      {tab === 1 && (
        <Box sx={{ display: 'grid', gap: 2 }}>
          <Box>
            <Button variant="contained" onClick={() => processAI.mutate()} disabled={ai?.status === 'processing'}>
              {ai?.status === 'processing' ? 'Processing...' : 'Run AI Analysis'}
            </Button>
            <Chip label={ai?.status || 'pending'} sx={{ ml: 2 }} />
          </Box>
          <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' }, gap: 2 }}>
            <Paper sx={{ p: 2, borderRadius: 3 }}>
              <Typography variant="h6">Summary</Typography>
              <Typography sx={{ mt: 1 }}>{ai?.summary || 'Not available'}</Typography>
            </Paper>
            <Paper sx={{ p: 2, borderRadius: 3 }}>
              <Typography variant="h6">Classification</Typography>
              <Typography sx={{ mt: 1 }}>{ai?.classification || 'Not available'}</Typography>
              <Box sx={{ mt: 1 }}>
                {(ai?.tags || []).map((t) => <Chip key={t.id} label={t.name} size="small" sx={{ mr: 0.5, mb: 0.5 }} />)}
              </Box>
            </Paper>
            <Paper sx={{ p: 2, borderRadius: 3 }}>
              <Typography variant="h6">Entities</Typography>
              <Typography sx={{ mt: 1, whiteSpace: 'pre-wrap', fontSize: '0.85rem' }}>
                {ai?.entities ? JSON.stringify(ai.entities, null, 2) : 'Not available'}
              </Typography>
            </Paper>
            <Paper sx={{ p: 2, borderRadius: 3 }}>
              <Typography variant="h6">OCR Text</Typography>
              <Typography sx={{ mt: 1, whiteSpace: 'pre-wrap', fontSize: '0.85rem', maxHeight: 200, overflow: 'auto' }}>
                {ai?.ocr_text || 'Not available'}
              </Typography>
            </Paper>
          </Box>
        </Box>
      )}

      {tab === 2 && (
        <Paper sx={{ p: 2, borderRadius: 3 }}>
          <List>
            {chatHistory.map((m, i) => (
              <ListItem key={i} alignItems="flex-start">
                <ListItemText primary={m.role} secondary={m.content} />
              </ListItem>
            ))}
          </List>
          <Box sx={{ display: 'flex', gap: 1, mt: 2 }}>
            <TextField fullWidth value={chatInput} onChange={(e) => setChatInput(e.target.value)} placeholder="Ask about this document..." />
            <Button variant="contained" onClick={() => { chat.mutate(chatInput); setChatInput(''); }}>Send</Button>
          </Box>
        </Paper>
      )}

      {tab === 3 && (
        <Box sx={{ display: 'grid', gap: 2 }}>
          <Paper sx={{ p: 2, borderRadius: 3 }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 2 }}>
              <Typography variant="h6">Versions</Typography>
              <Button size="small" onClick={() => versionRef.current?.click()}>Upload New Version</Button>
              <input ref={versionRef} type="file" hidden onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) uploadVersion.mutate(file);
              }} />
            </Box>
            <List>
              {(versions || []).map((v) => (
                <ListItem key={v.id}>
                  <ListItemText
                    primary={`v${v.version_number} — ${v.original_file_name}`}
                    secondary={`${formatFileSize(v.file_size_bytes)} · ${new Date(v.created_at).toLocaleString()}`}
                  />
                </ListItem>
              ))}
            </List>
          </Paper>
          <Paper sx={{ p: 2, borderRadius: 3 }}>
            <Typography variant="h6" gutterBottom>Shares</Typography>
            <List>
              {(shares || []).map((s) => (
                <ListItem key={s.id} secondaryAction={
                  <Button size="small" color="error" onClick={() => revokeShare.mutate(s.id)}>Revoke</Button>
                }>
                  <ListItemText primary={`User ${s.shared_with_user_id.slice(0, 8)}...`} secondary={s.permission} />
                </ListItem>
              ))}
              {!shares?.length && <Typography color="text.secondary">No shares yet.</Typography>}
            </List>
          </Paper>
        </Box>
      )}

      <Dialog open={editOpen} onClose={() => setEditOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Edit Document</DialogTitle>
        <DialogContent>
          <TextField fullWidth label="Title" value={title} onChange={(e) => setTitle(e.target.value)} sx={{ mt: 1, mb: 2 }} />
          <TextField fullWidth label="Description" value={description} onChange={(e) => setDescription(e.target.value)} multiline rows={3} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => updateDoc.mutate()}>Save</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={shareOpen} onClose={() => setShareOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Share Document</DialogTitle>
        <DialogContent>
          <TextField
            select fullWidth label="User" value={shareUserId}
            onChange={(e) => setShareUserId(e.target.value)} sx={{ mt: 1, mb: 2 }}
          >
            {(users?.items || []).map((u) => (
              <MenuItem key={u.id} value={u.id}>{u.full_name} ({u.email})</MenuItem>
            ))}
          </TextField>
          <TextField select fullWidth label="Permission" value={sharePermission} onChange={(e) => setSharePermission(e.target.value)}>
            <MenuItem value="view">View</MenuItem>
            <MenuItem value="download">Download</MenuItem>
            <MenuItem value="edit">Edit</MenuItem>
          </TextField>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setShareOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => shareDoc.mutate()} disabled={!shareUserId}>Share</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
