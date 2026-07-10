import { useState } from 'react';
import {
  IconButton, Paper, Table, TableBody, TableCell, TableHead, TableRow, Typography,
} from '@mui/material';
import VisibilityIcon from '@mui/icons-material/Visibility';
import DeleteOutlineOutlinedIcon from '@mui/icons-material/DeleteOutlineOutlined';
import RestoreFromTrashIcon from '@mui/icons-material/RestoreFromTrash';
import StarIcon from '@mui/icons-material/Star';
import StarBorderIcon from '@mui/icons-material/StarBorder';
import { useNavigate } from 'react-router-dom';
import type { Document } from '../api/client';
import { formatFileSize } from '../api/client';
import DocumentPreviewDialog from './DocumentPreviewDialog';

type Props = {
  documents: Document[];
  loading?: boolean;
  onDelete?: (id: string) => void;
  onRestore?: (id: string) => void;
  onFavorite?: (id: string) => void;
  onUnfavorite?: (id: string) => void;
  showDelete?: boolean;
  showRestore?: boolean;
  showFavorite?: boolean;
  enablePreview?: boolean;
  emptyMessage?: string;
};

export default function DocumentTable({
  documents,
  loading,
  onDelete,
  onRestore,
  onFavorite,
  onUnfavorite,
  showDelete,
  showRestore,
  showFavorite,
  enablePreview = true,
  emptyMessage = 'No documents found.',
}: Props) {
  const navigate = useNavigate();
  const [previewDocument, setPreviewDocument] = useState<Document | null>(null);

  const handleView = (doc: Document) => {
    if (enablePreview) {
      setPreviewDocument(doc);
      return;
    }
    navigate(`/documents/${doc.id}`);
  };

  return (
    <>
      <Paper sx={{ borderRadius: 3, overflow: 'hidden' }}>
      <Table>
        <TableHead>
          <TableRow>
            <TableCell>Title</TableCell>
            <TableCell>Type</TableCell>
            <TableCell>Size</TableCell>
            <TableCell>Updated</TableCell>
            <TableCell align="right">Actions</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {loading && (
            <TableRow><TableCell colSpan={5}>Loading...</TableCell></TableRow>
          )}
          {!loading && !documents.length && (
            <TableRow><TableCell colSpan={5}><Typography color="text.secondary">{emptyMessage}</Typography></TableCell></TableRow>
          )}
          {documents.map((doc) => (
            <TableRow key={doc.id} hover sx={{ cursor: 'pointer' }} onClick={() => navigate(`/documents/${doc.id}`)}>
              <TableCell sx={{ fontWeight: 500 }}>{doc.title}</TableCell>
              <TableCell>{doc.current_version?.mime_type || '—'}</TableCell>
              <TableCell>{formatFileSize(doc.current_version?.file_size_bytes)}</TableCell>
              <TableCell>{new Date(doc.updated_at).toLocaleDateString()}</TableCell>
              <TableCell align="right" onClick={(e) => e.stopPropagation()}>
                <IconButton size="small" onClick={() => handleView(doc)} title="Preview">
                  <VisibilityIcon fontSize="small" />
                </IconButton>
                {showFavorite && onFavorite && (
                  <IconButton size="small" onClick={() => onFavorite(doc.id)} title="Favorite">
                    <StarBorderIcon fontSize="small" />
                  </IconButton>
                )}
                {showFavorite && onUnfavorite && (
                  <IconButton size="small" onClick={() => onUnfavorite(doc.id)} title="Remove favorite">
                    <StarIcon fontSize="small" color="warning" />
                  </IconButton>
                )}
                {showDelete && onDelete && (
                  <IconButton size="small" onClick={() => onDelete(doc.id)} title="Delete">
                    <DeleteOutlineOutlinedIcon fontSize="small" />
                  </IconButton>
                )}
                {showRestore && onRestore && (
                  <IconButton size="small" onClick={() => onRestore(doc.id)} title="Restore">
                    <RestoreFromTrashIcon fontSize="small" />
                  </IconButton>
                )}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </Paper>
      <DocumentPreviewDialog
        document={previewDocument}
        open={!!previewDocument}
        onClose={() => setPreviewDocument(null)}
      />
    </>
  );
}
