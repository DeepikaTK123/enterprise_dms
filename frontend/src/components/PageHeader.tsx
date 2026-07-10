import { Box, Typography } from '@mui/material';
import type { ReactNode } from 'react';
import { COLORS } from '../constants/branding';

type Props = {
  title: string;
  subtitle?: string;
  action?: ReactNode;
};

export default function PageHeader({ title, subtitle, action }: Props) {
  return (
    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 3 }}>
      <Box>
        <Typography variant="h4" sx={{ fontWeight: 700 }}>{title}</Typography>
        {subtitle && (
          <Typography sx={{ color: COLORS.textSecondary, mt: 0.5, fontSize: '0.9rem' }}>{subtitle}</Typography>
        )}
      </Box>
      {action}
    </Box>
  );
}
