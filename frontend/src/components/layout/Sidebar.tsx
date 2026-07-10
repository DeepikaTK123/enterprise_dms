import type { ReactNode } from 'react';
import { Box, LinearProgress, Typography } from '@mui/material';
import { useNavigate, useLocation } from 'react-router-dom';
import SearchOutlinedIcon from '@mui/icons-material/SearchOutlined';
import NotificationsNoneOutlinedIcon from '@mui/icons-material/NotificationsNoneOutlined';
import DashboardOutlinedIcon from '@mui/icons-material/DashboardOutlined';
import DescriptionOutlinedIcon from '@mui/icons-material/DescriptionOutlined';
import FolderOutlinedIcon from '@mui/icons-material/FolderOutlined';
import ShareOutlinedIcon from '@mui/icons-material/ShareOutlined';
import HistoryOutlinedIcon from '@mui/icons-material/HistoryOutlined';
import StarBorderOutlinedIcon from '@mui/icons-material/StarBorderOutlined';
import DeleteOutlineOutlinedIcon from '@mui/icons-material/DeleteOutlineOutlined';
import SmartToyOutlinedIcon from '@mui/icons-material/SmartToyOutlined';
import SummarizeOutlinedIcon from '@mui/icons-material/SummarizeOutlined';
import LocalOfferOutlinedIcon from '@mui/icons-material/LocalOfferOutlined';
import CategoryOutlinedIcon from '@mui/icons-material/CategoryOutlined';
import ContentCopyOutlinedIcon from '@mui/icons-material/ContentCopyOutlined';
import AccountTreeOutlinedIcon from '@mui/icons-material/AccountTreeOutlined';
import PeopleOutlineOutlinedIcon from '@mui/icons-material/PeopleOutlineOutlined';
import AdminPanelSettingsOutlinedIcon from '@mui/icons-material/AdminPanelSettingsOutlined';
import HistoryEduOutlinedIcon from '@mui/icons-material/HistoryEduOutlined';
import SettingsOutlinedIcon from '@mui/icons-material/SettingsOutlined';
import { COLORS, formatRoleLabel, getUserInitials } from '../../constants/branding';
import { useAuth } from '../../auth/AuthContext';

const SIDEBAR_WIDTH = 260;

function isActivePath(pathname: string, path: string) {
  if (path === '/') return pathname === '/';
  return pathname === path || pathname.startsWith(`${path}/`);
}

type NavItem = { label: string; path: string; icon: ReactNode };

const mainNav: NavItem[] = [
  { label: 'Dashboard', path: '/', icon: <DashboardOutlinedIcon fontSize="small" /> },
];

const docNav: NavItem[] = [
  { label: 'Documents', path: '/documents', icon: <DescriptionOutlinedIcon fontSize="small" /> },
  { label: 'Folders', path: '/folders', icon: <FolderOutlinedIcon fontSize="small" /> },
  { label: 'Shared with me', path: '/shared', icon: <ShareOutlinedIcon fontSize="small" /> },
  { label: 'Recent', path: '/recent', icon: <HistoryOutlinedIcon fontSize="small" /> },
  { label: 'Favorites', path: '/favorites', icon: <StarBorderOutlinedIcon fontSize="small" /> },
  { label: 'Trash', path: '/trash', icon: <DeleteOutlineOutlinedIcon fontSize="small" /> },
  { label: 'Search', path: '/search', icon: <SearchOutlinedIcon fontSize="small" /> },
];

const aiNav: NavItem[] = [
  { label: 'AI Chat (RAG)', path: '/ai/chat', icon: <SmartToyOutlinedIcon fontSize="small" /> },
  { label: 'AI Summary', path: '/ai/summary', icon: <SummarizeOutlinedIcon fontSize="small" /> },
  { label: 'AI Tags', path: '/ai/tags', icon: <LocalOfferOutlinedIcon fontSize="small" /> },
  { label: 'AI Classification', path: '/ai/classification', icon: <CategoryOutlinedIcon fontSize="small" /> },
  { label: 'Duplicate Detection', path: '/ai/duplicates', icon: <ContentCopyOutlinedIcon fontSize="small" /> },
  { label: 'Entity Extraction', path: '/ai/entities', icon: <AccountTreeOutlinedIcon fontSize="small" /> },
];

const adminNav: NavItem[] = [
  { label: 'Users', path: '/users', icon: <PeopleOutlineOutlinedIcon fontSize="small" /> },
  { label: 'Roles & Permissions', path: '/roles', icon: <AdminPanelSettingsOutlinedIcon fontSize="small" /> },
  { label: 'Audit Logs', path: '/audit-logs', icon: <HistoryEduOutlinedIcon fontSize="small" /> },
];

const settingsNav: NavItem[] = [
  { label: 'Settings', path: '/settings', icon: <SettingsOutlinedIcon fontSize="small" /> },
  { label: 'Notifications', path: '/notifications', icon: <NotificationsNoneOutlinedIcon fontSize="small" /> },
];

function NavGroup({ title, items }: { title?: string; items: NavItem[] }) {
  const navigate = useNavigate();
  const location = useLocation();

  return (
    <Box sx={{ mb: 1.5 }}>
      {title && (
        <Typography
          sx={{
            px: 2.5,
            py: 1,
            fontSize: '0.65rem',
            fontWeight: 700,
            letterSpacing: '0.08em',
            color: 'rgba(255,255,255,0.45)',
          }}
        >
          {title}
        </Typography>
      )}
      {items.map((item) => {
        const active = isActivePath(location.pathname, item.path);
        return (
          <Box
            key={item.path}
            onClick={() => navigate(item.path)}
            sx={{
              display: 'flex',
              alignItems: 'center',
              gap: 1.5,
              mx: 1.5,
              mb: 0.5,
              px: 1.5,
              py: 1,
              borderRadius: 2,
              cursor: 'pointer',
              color: active ? '#fff' : 'rgba(255,255,255,0.75)',
              bgcolor: active ? COLORS.primary : 'transparent',
              borderLeft: active ? `3px solid #60A5FA` : '3px solid transparent',
              transition: 'all 0.15s',
              '&:hover': { bgcolor: active ? COLORS.primary : COLORS.navyHover, color: '#fff' },
            }}
          >
            {item.icon}
            <Typography sx={{ fontSize: '0.875rem', fontWeight: active ? 600 : 500 }}>{item.label}</Typography>
          </Box>
        );
      })}
    </Box>
  );
}

export default function Sidebar() {
  const navigate = useNavigate();
  const { isAdmin, user } = useAuth();

  return (
    <Box
      sx={{
        width: SIDEBAR_WIDTH,
        minWidth: SIDEBAR_WIDTH,
        height: '100vh',
        bgcolor: COLORS.navy,
        color: '#fff',
        display: 'flex',
        flexDirection: 'column',
        position: 'fixed',
        left: 0,
        top: 0,
        zIndex: 1200,
      }}
    >
      <Box sx={{ px: 2.5, py: 2.5, display: 'flex', alignItems: 'center', gap: 1.5 }}>
        <Box
          sx={{
            width: 36,
            height: 36,
            borderRadius: 2,
            background: `linear-gradient(135deg, ${COLORS.primary} 0%, #60A5FA 100%)`,
            display: 'grid',
            placeItems: 'center',
            fontWeight: 800,
            fontSize: '0.75rem',
          }}
        >
          DMS
        </Box>
        <Box>
          <Typography sx={{ fontWeight: 700, fontSize: '1rem', lineHeight: 1.2 }}>Enterprise DMS</Typography>
          <Typography sx={{ fontSize: '0.7rem', color: 'rgba(255,255,255,0.5)' }}>AI-Powered</Typography>
        </Box>
      </Box>

      <Box sx={{ flex: 1, overflowY: 'auto', py: 1 }}>
        <NavGroup items={mainNav} />
        <NavGroup title="DOCUMENT MANAGEMENT" items={docNav} />
        <NavGroup title="AI & INTELLIGENCE" items={aiNav} />
        {isAdmin && <NavGroup title="ADMINISTRATION" items={adminNav} />}
        <NavGroup title="ACCOUNT" items={settingsNav} />
      </Box>

      <Box sx={{ p: 2 }}>
        <Box
          onClick={() => navigate('/settings')}
          sx={{
            display: 'flex',
            alignItems: 'center',
            gap: 1.5,
            mb: 2,
            p: 1.5,
            borderRadius: 2,
            cursor: 'pointer',
            bgcolor: COLORS.navyLight,
            border: '1px solid rgba(255,255,255,0.08)',
            '&:hover': { bgcolor: COLORS.navyHover },
          }}
        >
          <Box
            sx={{
              width: 36,
              height: 36,
              borderRadius: '50%',
              bgcolor: COLORS.primary,
              color: '#fff',
              display: 'grid',
              placeItems: 'center',
              fontWeight: 700,
              fontSize: '0.75rem',
              flexShrink: 0,
            }}
          >
            {getUserInitials(user?.full_name)}
          </Box>
          <Box sx={{ minWidth: 0 }}>
            <Typography sx={{ fontSize: '0.85rem', fontWeight: 600, lineHeight: 1.2 }} noWrap>
              {user?.full_name || 'User'}
            </Typography>
            <Typography sx={{ fontSize: '0.72rem', color: 'rgba(255,255,255,0.6)' }} noWrap>
              {formatRoleLabel(user?.role.name)}
            </Typography>
          </Box>
        </Box>

        <Box
          sx={{
            bgcolor: COLORS.navyLight,
            borderRadius: 2,
            p: 2,
            border: '1px solid rgba(255,255,255,0.08)',
          }}
        >
          <Typography sx={{ fontSize: '0.8rem', fontWeight: 600, mb: 0.5 }}>Storage Used</Typography>
          <Typography sx={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.6)', mb: 1 }}>
            45.6 GB / 100 GB
          </Typography>
          <LinearProgress
            variant="determinate"
            value={45.6}
            sx={{
              height: 6,
              borderRadius: 999,
              bgcolor: 'rgba(255,255,255,0.1)',
              '& .MuiLinearProgress-bar': { bgcolor: COLORS.primary, borderRadius: 999 },
            }}
          />
        </Box>
      </Box>
    </Box>
  );
}

export { SIDEBAR_WIDTH };
