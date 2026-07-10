import { useState } from 'react';
import { Box, IconButton, InputBase, Paper, Typography } from '@mui/material';
import AutoAwesomeIcon from '@mui/icons-material/AutoAwesome';
import SendIcon from '@mui/icons-material/Send';
import { useNavigate } from 'react-router-dom';
import { COLORS } from '../../constants/branding';

const quickActions = [
  { label: 'Summarize a document', path: '/ai/summary' },
  { label: 'Search documents', path: '/search' },
  { label: 'Show unclassified documents', path: '/ai/classification' },
  { label: 'Detect duplicate files', path: '/ai/duplicates' },
];

type Props = { userName: string };

export default function AIAssistantPanel({ userName }: Props) {
  const [message, setMessage] = useState('');
  const navigate = useNavigate();

  return (
    <Paper sx={{ p: 2.5, borderRadius: 3, mb: 2 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
        <AutoAwesomeIcon sx={{ color: COLORS.purple, fontSize: 20 }} />
        <Typography sx={{ fontWeight: 700, fontSize: '1rem' }}>AI Assistant</Typography>
      </Box>

      <Box
        sx={{
          bgcolor: '#F8FAFC',
          borderRadius: 2,
          p: 2,
          mb: 2,
          border: `1px solid ${COLORS.border}`,
        }}
      >
        <Typography sx={{ fontSize: '0.875rem', lineHeight: 1.6 }}>
          Hi {userName}! 👋 How can I help you today?
        </Typography>
      </Box>

      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1, mb: 2 }}>
        {quickActions.map((action) => (
          <Box
            key={action.label}
            onClick={() => navigate(action.path)}
            sx={{
              px: 1.5,
              py: 1,
              borderRadius: 2,
              border: `1px solid ${COLORS.border}`,
              fontSize: '0.8rem',
              color: COLORS.textSecondary,
              cursor: 'pointer',
              '&:hover': { borderColor: COLORS.primary, color: COLORS.primary, bgcolor: '#F0F7FF' },
            }}
          >
            {action.label}
          </Box>
        ))}
      </Box>

      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          gap: 1,
          border: `1px solid ${COLORS.border}`,
          borderRadius: 2.5,
          px: 1.5,
          py: 0.5,
        }}
      >
        <InputBase
          placeholder="Ask me anything about your documents..."
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && message.trim()) navigate('/ai/chat');
          }}
          sx={{ flex: 1, fontSize: '0.8rem' }}
        />
        <IconButton
          size="small"
          sx={{ bgcolor: COLORS.primary, color: '#fff', '&:hover': { bgcolor: COLORS.primaryDark } }}
          onClick={() => message.trim() && navigate('/ai/chat')}
        >
          <SendIcon fontSize="small" />
        </IconButton>
      </Box>
    </Paper>
  );
}
