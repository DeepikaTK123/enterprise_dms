import { useState } from 'react';
import { Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, List, ListItemButton, ListItemIcon, ListItemText, Paper, TextField, Typography } from '@mui/material';
import FolderIcon from '@mui/icons-material/Folder';
import FolderOpenIcon from '@mui/icons-material/FolderOpen';
import AddIcon from '@mui/icons-material/Add';
import ArrowBackIcon from '@mui/icons-material/ArrowBack';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useSearchParams } from 'react-router-dom';
import { api, type Document, type Folder } from '../api/client';
import PageHeader from '../components/PageHeader';
import DocumentTable from '../components/DocumentTable';
import UploadDialog from '../components/UploadDialog';

export default function FoldersPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const folderId = searchParams.get('folder') || '';
  const [createOpen, setCreateOpen] = useState(false);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const queryClient = useQueryClient();

  const { data: folders } = useQuery({
    queryKey: ['folders', folderId],
    queryFn: async () => (await api.get<Folder[]>('/folders', { params: folderId ? { parent_id: folderId } : {} })).data,
  });

  const { data: folderContents } = useQuery({
    queryKey: ['folder-contents', folderId],
    queryFn: async () => (await api.get(`/folders/${folderId}/contents`)).data,
    enabled: !!folderId,
  });

  const { data: currentFolder } = useQuery({
    queryKey: ['folder', folderId],
    queryFn: async () => (await api.get<Folder>(`/folders/${folderId}`)).data,
    enabled: !!folderId,
  });

  const { data: documents } = useQuery({
    queryKey: ['documents', folderId],
    queryFn: async () => (await api.get<{ items: Document[] }>('/documents', {
      params: { folder_id: folderId, page_size: 100 },
    })).data,
    enabled: !!folderId,
  });

  const createFolder = useMutation({
    mutationFn: () => api.post('/folders', { name, description, parent_id: folderId || null }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['folders'] });
      setCreateOpen(false);
      setName('');
      setDescription('');
    },
  });

  const deleteFolder = useMutation({
    mutationFn: (id: string) => api.delete(`/folders/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['folders'] }),
  });

  const deleteDoc = useMutation({
    mutationFn: (id: string) => api.delete(`/documents/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['documents'] }),
  });

  return (
    <Box sx={{ p: 3 }}>
      <PageHeader
        title={folderContents?.folder?.name || 'Folders'}
        subtitle={folderId ? 'Browse folder contents' : 'Organize documents in folders'}
        action={
          <Box sx={{ display: 'flex', gap: 1 }}>
            {folderId && (
              <Button
                startIcon={<ArrowBackIcon />}
                onClick={() => {
                  if (currentFolder?.parent_id) {
                    setSearchParams({ folder: currentFolder.parent_id });
                  } else {
                    setSearchParams({});
                  }
                }}
              >
                Back
              </Button>
            )}
            <Button startIcon={<AddIcon />} variant="outlined" onClick={() => setCreateOpen(true)}>New Folder</Button>
            {folderId && (
              <Button variant="contained" onClick={() => setUploadOpen(true)}>Upload Here</Button>
            )}
          </Box>
        }
      />

      <Paper sx={{ mb: 3, borderRadius: 3 }}>
        <List>
          {(folders || []).map((folder) => (
            <ListItemButton key={folder.id} onClick={() => setSearchParams({ folder: folder.id })}>
              <ListItemIcon><FolderIcon color="primary" /></ListItemIcon>
              <ListItemText primary={folder.name} secondary={folder.description || 'Folder'} />
              <Button size="small" color="error" onClick={(e) => { e.stopPropagation(); deleteFolder.mutate(folder.id); }}>Delete</Button>
            </ListItemButton>
          ))}
          {!folders?.length && (
            <Typography sx={{ p: 2 }} color="text.secondary">No subfolders.</Typography>
          )}
        </List>
      </Paper>

      {folderId && (
        <>
          <Typography variant="h6" sx={{ mb: 1, display: 'flex', alignItems: 'center', gap: 1 }}>
            <FolderOpenIcon fontSize="small" /> Documents in this folder
          </Typography>
          <DocumentTable
            documents={documents?.items || []}
            showDelete
            onDelete={(id) => deleteDoc.mutate(id)}
            emptyMessage="No documents in this folder."
          />
        </>
      )}

      <Dialog open={createOpen} onClose={() => setCreateOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Create Folder</DialogTitle>
        <DialogContent>
          <TextField fullWidth label="Name" value={name} onChange={(e) => setName(e.target.value)} sx={{ mt: 1, mb: 2 }} />
          <TextField fullWidth label="Description" value={description} onChange={(e) => setDescription(e.target.value)} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCreateOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => createFolder.mutate()} disabled={!name}>Create</Button>
        </DialogActions>
      </Dialog>

      <UploadDialog open={uploadOpen} onClose={() => setUploadOpen(false)} folderId={folderId} />
    </Box>
  );
}
