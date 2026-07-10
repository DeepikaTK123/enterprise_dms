import { Box, Paper, Typography } from '@mui/material';
import ContentCopyIcon from '@mui/icons-material/ContentCopy';
import CategoryIcon from '@mui/icons-material/Category';
import InsertDriveFileIcon from '@mui/icons-material/InsertDriveFile';
import AutoAwesomeIcon from '@mui/icons-material/AutoAwesome';
import { useNavigate } from 'react-router-dom';
import { COLORS } from '../../constants/branding';
import type { DashboardAIInsights } from '../../api/client';

type Props = { insights: DashboardAIInsights };

export default function AIInsightCards({ insights }: Props) {
  const navigate = useNavigate();

  const cards = [
    {
      title: 'Duplicates Found',
      count: insights.duplicates,
      link: 'Review Duplicates',
      path: '/ai/duplicates',
      icon: <ContentCopyIcon />,
      color: COLORS.danger,
      bg: '#FEE2E2',
    },
    {
      title: 'Unclassified Documents',
      count: insights.unclassified,
      link: 'Classify Now',
      path: '/ai/classification',
      icon: <CategoryIcon />,
      color: COLORS.warning,
      bg: '#FEF3C7',
    },
    {
      title: 'Large Documents',
      count: insights.large_documents,
      link: 'View Documents',
      path: '/documents',
      icon: <InsertDriveFileIcon />,
      color: COLORS.primary,
      bg: '#DBEAFE',
    },
    {
      title: 'Pending AI Processing',
      count: insights.pending_ai,
      link: 'View AI Status',
      path: '/ai/summary',
      icon: <AutoAwesomeIcon />,
      color: '#EAB308',
      bg: '#FEF9C3',
    },
  ];

  return (
    <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr', lg: 'repeat(4, 1fr)' }, gap: 2 }}>
      {cards.map((item) => (
        <Paper key={item.title} sx={{ p: 2, borderRadius: 3 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <Box>
              <Typography sx={{ fontSize: '0.8rem', color: COLORS.textSecondary }}>{item.title}</Typography>
              <Typography sx={{ fontSize: '1.5rem', fontWeight: 700, mt: 0.5 }}>{item.count}</Typography>
            </Box>
            <Box
              sx={{
                width: 40,
                height: 40,
                borderRadius: 2,
                bgcolor: item.bg,
                color: item.color,
                display: 'grid',
                placeItems: 'center',
              }}
            >
              {item.icon}
            </Box>
          </Box>
          <Typography
            sx={{ mt: 2, fontSize: '0.8rem', color: COLORS.primary, fontWeight: 600, cursor: 'pointer' }}
            onClick={() => navigate(item.path)}
          >
            {item.link}
          </Typography>
        </Paper>
      ))}
    </Box>
  );
}
