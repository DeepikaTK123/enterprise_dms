import { Box, Paper, Typography } from '@mui/material';
import { Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Line, ComposedChart } from 'recharts';
import { COLORS } from '../../constants/branding';
import { formatFileSize, type DashboardStorageMonth } from '../../api/client';

type Props = { data: DashboardStorageMonth[] };

export default function StorageChart({ data }: Props) {
  const chartData = data.map((item) => ({
    month: item.month,
    usage: Number((item.bytes / (1024 * 1024)).toFixed(2)),
    label: formatFileSize(item.bytes),
  }));

  return (
    <Paper sx={{ p: 2.5, borderRadius: 3, height: '100%' }}>
      <Typography sx={{ fontWeight: 700, fontSize: '1rem', mb: 2 }}>Storage Added by Month</Typography>
      {!chartData.some((item) => item.usage > 0) ? (
        <Typography color="text.secondary">No upload activity recorded yet.</Typography>
      ) : (
        <Box sx={{ height: 220 }}>
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={chartData} margin={{ top: 5, right: 5, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={COLORS.border} />
              <XAxis dataKey="month" tick={{ fontSize: 12, fill: COLORS.textSecondary }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 12, fill: COLORS.textSecondary }} axisLine={false} tickLine={false} />
              <Tooltip formatter={(_value, _name, item) => [item.payload.label, 'Storage added']} />
              <Bar dataKey="usage" fill={COLORS.primary} radius={[6, 6, 0, 0]} barSize={28} />
              <Line type="monotone" dataKey="usage" stroke="#93C5FD" strokeDasharray="4 4" dot={false} />
            </ComposedChart>
          </ResponsiveContainer>
        </Box>
      )}
    </Paper>
  );
}
