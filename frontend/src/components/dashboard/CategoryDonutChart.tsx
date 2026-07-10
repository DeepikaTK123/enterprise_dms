import { Box, Paper, Typography } from '@mui/material';
import { PieChart, Pie, Cell, ResponsiveContainer } from 'recharts';
import { COLORS } from '../../constants/branding';
import type { DashboardCategoryItem } from '../../api/client';

const palette = ['#F59E0B', '#8B5CF6', '#3B82F6', '#10B981', '#EF4444', '#94A3B8', '#EC4899', '#14B8A6'];

type Props = {
  categories: DashboardCategoryItem[];
  total: number;
};

export default function CategoryDonutChart({ categories, total }: Props) {
  const data = categories.map((item, index) => ({
    name: item.name,
    value: item.count,
    color: palette[index % palette.length],
  }));

  return (
    <Paper sx={{ p: 2.5, borderRadius: 3, height: '100%' }}>
      <Typography sx={{ fontWeight: 700, fontSize: '1rem', mb: 2 }}>Document Categories</Typography>
      {!data.length ? (
        <Typography color="text.secondary">No classified documents yet.</Typography>
      ) : (
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Box sx={{ width: 180, height: 180, position: 'relative' }}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data}
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={80}
                  paddingAngle={2}
                  dataKey="value"
                >
                  {data.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Pie>
              </PieChart>
            </ResponsiveContainer>
            <Box
              sx={{
                position: 'absolute',
                top: '50%',
                left: '50%',
                transform: 'translate(-50%, -50%)',
                textAlign: 'center',
              }}
            >
              <Typography sx={{ fontWeight: 700, fontSize: '1.1rem' }}>{total}</Typography>
              <Typography sx={{ fontSize: '0.7rem', color: COLORS.textSecondary }}>Documents</Typography>
            </Box>
          </Box>
          <Box sx={{ flex: 1 }}>
            {data.map((item) => {
              const percent = total ? Math.round((item.value / total) * 100) : 0;
              return (
                <Box key={item.name} sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                  <Box sx={{ width: 10, height: 10, borderRadius: '50%', bgcolor: item.color }} />
                  <Typography sx={{ flex: 1, fontSize: '0.8rem' }}>{item.name}</Typography>
                  <Typography sx={{ fontSize: '0.8rem', fontWeight: 600, color: COLORS.textSecondary }}>
                    {percent}%
                  </Typography>
                </Box>
              );
            })}
          </Box>
        </Box>
      )}
    </Paper>
  );
}
