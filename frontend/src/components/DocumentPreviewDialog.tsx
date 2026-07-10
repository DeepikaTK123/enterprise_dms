import { useEffect, useState } from 'react';
import {
  Alert, Box, Button, CircularProgress, Dialog, DialogActions, DialogContent, DialogTitle, Typography,
} from '@mui/material';
import { api, type Document } from '../api/client';

type Props = {
  document: Document | null;
  open: boolean;
  onClose: () => void;
};

function canPreview(mime?: string) {
  if (!mime) return false;
  return (
    mime === 'application/pdf'
    || mime.startsWith('image/')
    || mime.startsWith('text/')
  );
}

export default function DocumentPreviewDialog({ document, open, onClose }: Props) {
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [textContent, setTextContent] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const mime = document?.current_version?.mime_type;
  const fileName = document?.current_version?.original_file_name || document?.title || 'document';

  useEffect(() => {
    if (!open || !document) {
      setPreviewUrl((prev) => {
        if (prev) URL.revokeObjectURL(prev);
        return null;
      });
      setTextContent(null);
      setError('');
      return undefined;
    }

    let cancelled = false;

    const loadPreview = async () => {
      setLoading(true);
      setError('');
      setPreviewUrl((prev) => {
        if (prev) URL.revokeObjectURL(prev);
        return null;
      });
      setTextContent(null);

      try {
        const { data } = await api.get<Blob>(`/documents/${document.id}/content`, {
          responseType: 'blob',
        });
        if (cancelled) return;

        const type = mime || data.type || 'application/octet-stream';

        if (type.startsWith('text/')) {
          setTextContent(await data.text());
          return;
        }

        if (canPreview(type)) {
          setPreviewUrl(URL.createObjectURL(new Blob([data], { type })));
          return;
        }

        setError('Preview is not available for this file type. Use Download to open the file.');
      } catch {
        if (!cancelled) setError('Unable to load document preview.');
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    loadPreview();

    return () => {
      cancelled = true;
    };
  }, [open, document, mime]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleDownload = async () => {
    if (!document) return;
    try {
      const { data } = await api.get<Blob>(`/documents/${document.id}/content`, {
        responseType: 'blob',
      });
      const url = URL.createObjectURL(data);
      const link = window.document.createElement('a');
      link.href = url;
      link.download = fileName;
      link.click();
      URL.revokeObjectURL(url);
    } catch {
      setError('Download failed.');
    }
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="lg" fullWidth>
      <DialogTitle>{document?.title || 'Document Preview'}</DialogTitle>
      <DialogContent dividers sx={{ minHeight: 420, p: 0, bgcolor: '#F8FAFC' }}>
        {loading && (
          <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: 420 }}>
            <CircularProgress />
          </Box>
        )}
        {!loading && error && (
          <Box sx={{ p: 3 }}>
            <Alert severity="warning">{error}</Alert>
          </Box>
        )}
        {!loading && previewUrl && mime === 'application/pdf' && (
          <iframe
            src={previewUrl}
            title={document?.title}
            style={{ width: '100%', height: '70vh', border: 'none', display: 'block' }}
          />
        )}
        {!loading && previewUrl && mime?.startsWith('image/') && (
          <Box sx={{ textAlign: 'center', p: 2 }}>
            <Box
              component="img"
              src={previewUrl}
              alt={document?.title}
              sx={{ maxWidth: '100%', maxHeight: '70vh', objectFit: 'contain' }}
            />
          </Box>
        )}
        {!loading && textContent !== null && (
          <Box
            component="pre"
            sx={{
              p: 2,
              m: 0,
              overflow: 'auto',
              maxHeight: '70vh',
              fontSize: '0.85rem',
              whiteSpace: 'pre-wrap',
              fontFamily: 'monospace',
            }}
          >
            {textContent}
          </Box>
        )}
        {!loading && !error && !previewUrl && textContent === null && document && !canPreview(mime) && (
          <Box sx={{ p: 4, textAlign: 'center' }}>
            <Typography color="text.secondary">
              Preview is not supported for {mime || 'this file type'}.
            </Typography>
          </Box>
        )}
      </DialogContent>
      <DialogActions sx={{ px: 3, py: 2 }}>
        <Button onClick={onClose}>Close</Button>
        <Button variant="contained" onClick={handleDownload} disabled={!document}>
          Download
        </Button>
      </DialogActions>
    </Dialog>
  );
}
