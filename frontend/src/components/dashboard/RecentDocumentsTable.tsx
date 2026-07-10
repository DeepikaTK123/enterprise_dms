import {
  Box, IconButton, Paper, Table, TableBody, TableCell, TableHead, TableRow, Typography,
} from '@mui/material';
import MoreVertIcon from '@mui/icons-material/MoreVert';
import PictureAsPdfIcon from '@mui/icons-material/PictureAsPdf';
import DescriptionIcon from '@mui/icons-material/Description';
import TableChartIcon from '@mui/icons-material/TableChart';
import { useNavigate } from 'react-router-dom';
import { COLORS } from '../../constants/branding';
import { formatFileSize, type DashboardRecentDocument } from '../../api/client';

const categoryColors: Record<string, { bg: string; color: string }> = {
  Finance: { bg: '#FEF3C7', color: '#D97706' },
  Hr: { bg: '#EDE9FE', color: '#7C3AED' },
  HR: { bg: '#EDE9FE', color: '#7C3AED' },
  Legal: { bg: '#DBEAFE', color: '#2563EB' },
  Engineering: { bg: '#D1FAE5', color: '#059669' },
  Operations: { bg: '#FFE4E6', color: '#E11D48' },
  General: { bg: '#E2E8F0', color: '#475569' },
  Unclassified: { bg: '#F1F5F9', color: '#64748B' },
};

function FileIcon({ mimeType }: { mimeType?: string }) {
  if (mimeType?.includes('pdf')) return <PictureAsPdfIcon sx={{ color: '#EF4444', fontSize: 20 }} />;
  if (mimeType?.includes('sheet') || mimeType?.includes('excel')) {
    return <TableChartIcon sx={{ color: '#10B981', fontSize: 20 }} />;
  }
  return <DescriptionIcon sx={{ color: '#3B82F6', fontSize: 20 }} />;
}

type Props = { documents?: DashboardRecentDocument[] };

export default function RecentDocumentsTable({ documents = [] }: Props) {
  const navigate = useNavigate();

  return (
    <Paper sx={{ p: 2.5, borderRadius: 3 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
        <Typography sx={{ fontWeight: 700, fontSize: '1rem' }}>Recent Documents</Typography>
        <Typography
          sx={{ fontSize: '0.8rem', color: COLORS.primary, cursor: 'pointer', fontWeight: 600 }}
          onClick={() => navigate('/documents')}
        >
          View all
        </Typography>
      </Box>
      {!documents.length ? (
        <Typography color="text.secondary" sx={{ py: 2 }}>No documents yet. Upload your first document to get started.</Typography>
      ) : (
        <Table size="small">
          <TableHead>
            <TableRow>
              {['Name', 'Category', 'Uploaded by', 'Uploaded on', 'Size', ''].map((h) => (
                <TableCell key={h} sx={{ color: COLORS.textSecondary, fontWeight: 600, fontSize: '0.75rem', border: 0 }}>
                  {h}
                </TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {documents.map(({ document: doc, owner_name, classification }) => {
              const category = classification
                ? classification.charAt(0).toUpperCase() + classification.slice(1)
                : 'Unclassified';
              const cat = categoryColors[category] || categoryColors.Unclassified;
              return (
                <TableRow
                  key={doc.id}
                  hover
                  sx={{ cursor: 'pointer', '& td': { borderColor: COLORS.border } }}
                  onClick={() => navigate(`/documents/${doc.id}`)}
                >
                  <TableCell>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <FileIcon mimeType={doc.current_version?.mime_type} />
                      <Typography sx={{ fontSize: '0.85rem', fontWeight: 500 }}>{doc.title}</Typography>
                    </Box>
                  </TableCell>
                  <TableCell>
                    <Box
                      sx={{
                        display: 'inline-block',
                        px: 1.5,
                        py: 0.5,
                        borderRadius: 999,
                        bgcolor: cat.bg,
                        color: cat.color,
                        fontSize: '0.75rem',
                        fontWeight: 600,
                      }}
                    >
                      {category}
                    </Box>
                  </TableCell>
                  <TableCell sx={{ fontSize: '0.85rem' }}>{owner_name}</TableCell>
                  <TableCell sx={{ fontSize: '0.85rem', color: COLORS.textSecondary }}>
                    {new Date(doc.created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}
                  </TableCell>
                  <TableCell sx={{ fontSize: '0.85rem', color: COLORS.textSecondary }}>
                    {formatFileSize(doc.current_version?.file_size_bytes)}
                  </TableCell>
                  <TableCell>
                    <IconButton size="small" onClick={(e) => e.stopPropagation()}>
                      <MoreVertIcon fontSize="small" />
                    </IconButton>
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      )}
    </Paper>
  );
}
