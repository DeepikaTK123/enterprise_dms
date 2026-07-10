import { useEffect, useRef, useState } from 'react';
import {
  Alert, Box, Button, Dialog, DialogActions, DialogContent, DialogTitle,
  MenuItem, TextField, Typography,
} from '@mui/material';
import CloudUploadIcon from '@mui/icons-material/CloudUpload';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, getApiErrorMessage, type Folder } from '../api/client';

type Props = {
  open: boolean;
  onClose: () => void;
  folderId?: string;
};

export default function UploadDialog({ open, onClose, folderId }: Props) {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [selectedFolder, setSelectedFolder] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [error, setError] = useState('');
  const fileRef = useRef<HTMLInputElement>(null);
  const queryClient = useQueryClient();
  const lockedFolderId = folderId || '';

  const { data: targetFolder } = useQuery({
    queryKey: ['folder', lockedFolderId],
    queryFn: async () => (await api.get<Folder>(`/folders/${lockedFolderId}`)).data,
    enabled: open && !!lockedFolderId,
  });

  const { data: folders } = useQuery({
    queryKey: ['folders'],
    queryFn: async () => (await api.get<Folder[]>('/folders')).data,
    enabled: open && !lockedFolderId,
  });

  useEffect(() => {
    if (open) {
      setSelectedFolder(lockedFolderId);
    }
  }, [open, lockedFolderId]);

  const resetForm = () => {
    setTitle('');
    setDescription('');
    setSelectedFile(null);
    setError('');
    setSelectedFolder(lockedFolderId);
    if (fileRef.current) fileRef.current.value = '';
  };

  const uploadMutation = useMutation({
    mutationFn: async (file: File) => {
      const targetFolderId = lockedFolderId || selectedFolder;
      const form = new FormData();
      form.append('file', file);
      form.append('title', title.trim() || file.name);
      if (description.trim()) form.append('description', description.trim());
      if (targetFolderId) form.append('folder_id', targetFolderId);
      return api.post('/documents/upload', form, { timeout: 120000 });
    },
    onSuccess: (_data, _file, _context) => {
      queryClient.invalidateQueries({ queryKey: ['documents'] });
      queryClient.invalidateQueries({ queryKey: ['folder-contents'] });
      queryClient.invalidateQueries({ queryKey: ['recent'] });
      queryClient.invalidateQueries({ queryKey: ['documents-for-ai'] });
      queryClient.invalidateQueries({ queryKey: ['documents-ai'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-stats'] });
      resetForm();
      onClose();
    },
    onError: (err: unknown) => {
      setError(getApiErrorMessage(err, 'Upload failed. Check file type and try again.'));
    },
  });

  const handleClose = () => {
    if (!uploadMutation.isPending) {
      resetForm();
      onClose();
    }
  };

  const handleUpload = () => {
    setError('');
    if (!selectedFile) {
      setError('Please choose a file first.');
      return;
    }
    uploadMutation.mutate(selectedFile);
  };

  return (
    <Dialog open={open} onClose={handleClose} maxWidth="sm" fullWidth>
      <DialogTitle>Upload Document</DialogTitle>
      <DialogContent>
        {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
        <TextField
          fullWidth
          label="Title"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Defaults to filename"
          sx={{ mt: 1, mb: 2 }}
        />
        <TextField
          fullWidth
          label="Description"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          sx={{ mb: 2 }}
          multiline
          rows={2}
        />
        {lockedFolderId ? (
          <TextField
            fullWidth
            label="Folder"
            value={targetFolder?.name || 'Current folder'}
            sx={{ mb: 2 }}
            disabled
            helperText="File will be saved in this folder"
          />
        ) : (
          <TextField
            select
            fullWidth
            label="Folder (optional)"
            value={selectedFolder}
            onChange={(e) => setSelectedFolder(e.target.value)}
            sx={{ mb: 2 }}
          >
            <MenuItem value="">No folder</MenuItem>
            {(folders || []).map((f) => (
              <MenuItem key={f.id} value={f.id}>{f.name}</MenuItem>
            ))}
          </TextField>
        )}

        <Box
          sx={{
            border: '2px dashed #CBD5E1',
            borderRadius: 2,
            p: 3,
            textAlign: 'center',
            bgcolor: '#F8FAFC',
          }}
        >
          <input
            ref={fileRef}
            type="file"
            hidden
            accept=".pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.csv,.jpg,.jpeg,.png,.gif,.webp,.tiff,.tif"
            onChange={(e) => {
              const file = e.target.files?.[0] || null;
              setSelectedFile(file);
              setError('');
              if (file && !title.trim()) setTitle(file.name);
            }}
          />
          <CloudUploadIcon sx={{ fontSize: 40, color: '#94A3B8', mb: 1 }} />
          <Typography sx={{ mb: 1, fontSize: '0.9rem' }}>
            {selectedFile ? selectedFile.name : 'PDF, Word, Excel, images, text files'}
          </Typography>
          <Button variant="outlined" onClick={() => fileRef.current?.click()} disabled={uploadMutation.isPending}>
            Choose File
          </Button>
        </Box>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={handleClose} disabled={uploadMutation.isPending}>Cancel</Button>
        <Button
          variant="contained"
          onClick={handleUpload}
          disabled={!selectedFile || uploadMutation.isPending}
        >
          {uploadMutation.isPending ? 'Uploading...' : 'Upload & Save'}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
