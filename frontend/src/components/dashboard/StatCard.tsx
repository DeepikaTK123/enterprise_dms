import type { ReactNode } from 'react';
import { Box, Paper, Typography } from '@mui/material';
import TrendingUpIcon from '@mui/icons-material/TrendingUp';
import { COLORS } from '../../constants/branding';

type StatCardProps = {
  title: string;
  value: string;
  change?: string;
  icon: ReactNode;
  iconBg: string;
};

export default function StatCard({ title, value, change, icon, iconBg }: StatCardProps) {
  return (
    <Paper sx={{ p: 2.5, borderRadius: 3 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <Box
          sx={{
            width: 44,
            height: 44,
            borderRadius: 2,
            bgcolor: iconBg,
            display: 'grid',
            placeItems: 'center',
          }}
        >
          {icon}
        </Box>
        {change && (
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, color: COLORS.success }}>
            <TrendingUpIcon sx={{ fontSize: 16 }} />
            <Typography sx={{ fontSize: '0.8rem', fontWeight: 600 }}>{change}</Typography>
          </Box>
        )}
      </Box>
      <Typography sx={{ mt: 2, fontSize: '0.8rem', color: COLORS.textSecondary }}>{title}</Typography>
      <Typography sx={{ fontSize: '1.75rem', fontWeight: 700, mt: 0.5 }}>{value}</Typography>
    </Paper>
  );
}
