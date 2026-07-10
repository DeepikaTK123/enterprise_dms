import { Box, LinearProgress, Paper, Typography } from '@mui/material';
import { COLORS } from '../../constants/branding';
import { formatFileSize, type DashboardContributor } from '../../api/client';

type Props = { contributors: DashboardContributor[] };

export default function TopContributors({ contributors }: Props) {
  const maxBytes = contributors[0]?.bytes || 1;

  return (
    <Paper sx={{ p: 2.5, borderRadius: 3, height: '100%' }}>
      <Typography sx={{ fontWeight: 700, fontSize: '1rem', mb: 2 }}>Top Contributors</Typography>
      {!contributors.length ? (
        <Typography color="text.secondary">No upload activity yet.</Typography>
      ) : (
        contributors.map((c) => (
          <Box key={c.name} sx={{ mb: 2 }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
              <Typography sx={{ fontSize: '0.85rem', fontWeight: 500 }}>{c.name}</Typography>
              <Typography sx={{ fontSize: '0.8rem', color: COLORS.textSecondary }}>{formatFileSize(c.bytes)}</Typography>
            </Box>
            <LinearProgress
              variant="determinate"
              value={Math.round((c.bytes / maxBytes) * 100)}
              sx={{
                height: 6,
                borderRadius: 999,
                bgcolor: '#E2E8F0',
                '& .MuiLinearProgress-bar': { bgcolor: COLORS.primary, borderRadius: 999 },
              }}
            />
          </Box>
        ))
      )}
    </Paper>
  );
}
