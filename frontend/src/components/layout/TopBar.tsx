import { useState } from 'react';
import { Box, Badge, InputBase, Typography } from '@mui/material';
import SearchIcon from '@mui/icons-material/Search';
import NotificationsNoneOutlinedIcon from '@mui/icons-material/NotificationsNoneOutlined';
import HelpOutlineOutlinedIcon from '@mui/icons-material/HelpOutlineOutlined';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { api } from '../../api/client';
import { useAuth } from '../../auth/AuthContext';
import { COLORS, formatRoleLabel, getUserInitials } from '../../constants/branding';

export default function TopBar() {
  const navigate = useNavigate();
  const [search, setSearch] = useState('');
  const { user } = useAuth();

  const { data: notifData } = useQuery({
    queryKey: ['notifications-count'],
    queryFn: async () => (await api.get('/notifications', { params: { page_size: 1 } })).data,
    refetchInterval: 30000,
  });

  const unread = notifData?.unread_count ?? 0;

  return (
    <Box
      sx={{
        height: 72,
        px: 3,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        bgcolor: '#fff',
        borderBottom: `1px solid ${COLORS.border}`,
      }}
    >
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          gap: 1.5,
          bgcolor: COLORS.background,
          border: `1px solid ${COLORS.border}`,
          borderRadius: 2.5,
          px: 2,
          py: 1,
          width: { xs: '100%', md: 420 },
        }}
      >
        <SearchIcon sx={{ color: COLORS.textSecondary, fontSize: 20 }} />
        <InputBase
          placeholder="Search documents, folders, tags..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          sx={{ flex: 1, fontSize: '0.875rem' }}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && search.trim()) {
              navigate(`/search?q=${encodeURIComponent(search.trim())}`);
            }
          }}
        />
        <Typography
          sx={{
            fontSize: '0.7rem',
            color: COLORS.textSecondary,
            bgcolor: '#fff',
            border: `1px solid ${COLORS.border}`,
            borderRadius: 1,
            px: 0.75,
            py: 0.25,
          }}
        >
          ⌘ K
        </Typography>
      </Box>

      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
        <Badge
          badgeContent={unread}
          color="error"
          sx={{ cursor: 'pointer' }}
          onClick={() => navigate('/notifications')}
        >
          <NotificationsNoneOutlinedIcon sx={{ color: COLORS.textSecondary }} />
        </Badge>
        <HelpOutlineOutlinedIcon sx={{ color: COLORS.textSecondary, cursor: 'pointer' }} />

        <Box
          sx={{ display: 'flex', alignItems: 'center', gap: 1.5, ml: 1, cursor: 'pointer' }}
          onClick={() => navigate('/settings')}
        >
          <Box
            sx={{
              width: 40,
              height: 40,
              borderRadius: '50%',
              bgcolor: COLORS.primary,
              color: '#fff',
              display: 'grid',
              placeItems: 'center',
              fontWeight: 700,
              fontSize: '0.85rem',
            }}
          >
            {getUserInitials(user?.full_name)}
          </Box>
          <Box sx={{ display: { xs: 'none', sm: 'block' } }}>
            <Typography sx={{ fontWeight: 600, fontSize: '0.875rem', lineHeight: 1.2 }}>
              {user?.full_name || 'User'}
            </Typography>
            <Typography sx={{ fontSize: '0.75rem', color: COLORS.textSecondary, textTransform: 'capitalize' }}>
              {formatRoleLabel(user?.role.name)}
            </Typography>
          </Box>
        </Box>
      </Box>
    </Box>
  );
}
