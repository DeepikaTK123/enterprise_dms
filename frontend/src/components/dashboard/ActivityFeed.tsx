import { Box, Paper, Typography } from '@mui/material';
import DescriptionOutlinedIcon from '@mui/icons-material/DescriptionOutlined';
import PersonOutlineOutlinedIcon from '@mui/icons-material/PersonOutlineOutlined';
import { useNavigate } from 'react-router-dom';
import { COLORS } from '../../constants/branding';
import type { DashboardActivityItem } from '../../api/client';

function formatRelativeTime(value: string) {
  const diffMs = Date.now() - new Date(value).getTime();
  const minutes = Math.floor(diffMs / 60000);
  if (minutes < 1) return 'Just now';
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours} hour${hours === 1 ? '' : 's'} ago`;
  const days = Math.floor(hours / 24);
  return `${days} day${days === 1 ? '' : 's'} ago`;
}

type Props = {
  activities: DashboardActivityItem[];
  loading?: boolean;
};

export default function ActivityFeed({ activities, loading }: Props) {
  const navigate = useNavigate();

  return (
    <Paper sx={{ p: 2.5, borderRadius: 3 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
        <Typography sx={{ fontWeight: 700, fontSize: '1rem' }}>Activity Feed</Typography>
        <Typography
          sx={{ fontSize: '0.8rem', color: COLORS.primary, cursor: 'pointer', fontWeight: 600 }}
          onClick={() => navigate('/audit-logs')}
        >
          View all
        </Typography>
      </Box>
      {loading && <Typography color="text.secondary">Loading activity...</Typography>}
      {!loading && !activities.length && (
        <Typography color="text.secondary">No recent activity yet.</Typography>
      )}
      {activities.map((item, i) => (
        <Box
          key={item.id}
          sx={{
            display: 'flex',
            gap: 1.5,
            py: 1.5,
            borderBottom: i < activities.length - 1 ? `1px solid ${COLORS.border}` : 'none',
          }}
        >
          <Box
            sx={{
              width: 32,
              height: 32,
              borderRadius: '50%',
              bgcolor: '#EFF6FF',
              display: 'grid',
              placeItems: 'center',
              flexShrink: 0,
            }}
          >
            {item.action.includes('document') ? (
              <DescriptionOutlinedIcon sx={{ fontSize: 16, color: COLORS.primary }} />
            ) : (
              <PersonOutlineOutlinedIcon sx={{ fontSize: 16, color: COLORS.primary }} />
            )}
          </Box>
          <Box>
            <Typography sx={{ fontSize: '0.8rem', lineHeight: 1.4 }}>{item.text}</Typography>
            <Typography sx={{ fontSize: '0.7rem', color: COLORS.textSecondary, mt: 0.25 }}>
              {formatRelativeTime(item.created_at)}
            </Typography>
          </Box>
        </Box>
      ))}
    </Paper>
  );
}
