import { useState } from 'react';
import { Box, Button, CircularProgress, Typography } from '@mui/material';
import DescriptionOutlinedIcon from '@mui/icons-material/DescriptionOutlined';
import FolderOutlinedIcon from '@mui/icons-material/FolderOutlined';
import LocalOfferOutlinedIcon from '@mui/icons-material/LocalOfferOutlined';
import StorageOutlinedIcon from '@mui/icons-material/StorageOutlined';
import KeyboardArrowDownIcon from '@mui/icons-material/KeyboardArrowDown';
import { useQuery } from '@tanstack/react-query';
import { api, formatFileSize, type DashboardStats } from '../api/client';
import { useAuth } from '../auth/AuthContext';
import StatCard from '../components/dashboard/StatCard';
import RecentDocumentsTable from '../components/dashboard/RecentDocumentsTable';
import CategoryDonutChart from '../components/dashboard/CategoryDonutChart';
import AIInsightCards from '../components/dashboard/AIInsightCards';
import StorageChart from '../components/dashboard/StorageChart';
import TopContributors from '../components/dashboard/TopContributors';
import AIAssistantPanel from '../components/dashboard/AIAssistantPanel';
import ActivityFeed from '../components/dashboard/ActivityFeed';
import UploadDialog from '../components/UploadDialog';
import { COLORS, DISPLAY_USER } from '../constants/branding';

function getGreeting() {
  const hour = new Date().getHours();
  if (hour < 12) return 'Good morning';
  if (hour < 17) return 'Good afternoon';
  return 'Good evening';
}

function formatChange(count: number, label: string) {
  if (count <= 0) return undefined;
  return `+${count} ${label}`;
}

export default function DashboardPage() {
  const [uploadOpen, setUploadOpen] = useState(false);
  const { user } = useAuth();
  const displayName = user?.full_name?.split(' ')[0] || DISPLAY_USER.name.split(' ')[0];

  const { data: stats, isLoading } = useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: async () => (await api.get<DashboardStats>('/dashboard/stats')).data,
  });

  return (
    <Box sx={{ display: 'flex', minHeight: 'calc(100vh - 72px)' }}>
      <Box sx={{ flex: 1, p: 3, minWidth: 0 }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 3 }}>
          <Box>
            <Typography variant="h4" sx={{ mb: 0.5 }}>
              {getGreeting()}, {displayName}! 👋
            </Typography>
            <Typography sx={{ color: COLORS.textSecondary, fontSize: '0.9rem' }}>
              Here&apos;s what&apos;s happening with your documents today.
            </Typography>
          </Box>
          <Button
            variant="contained"
            endIcon={<KeyboardArrowDownIcon />}
            sx={{ bgcolor: COLORS.primary, px: 2.5, py: 1.25 }}
            onClick={() => setUploadOpen(true)}
          >
            + Upload Document
          </Button>
        </Box>

        {isLoading && (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 6 }}>
            <CircularProgress />
          </Box>
        )}

        {!isLoading && stats && (
          <>
            <Box
              sx={{
                display: 'grid',
                gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr', lg: 'repeat(4, 1fr)' },
                gap: 2,
                mb: 3,
              }}
            >
              <StatCard
                title="Total Documents"
                value={String(stats.total_documents)}
                change={formatChange(stats.documents_added_this_month, 'this month')}
                icon={<DescriptionOutlinedIcon sx={{ color: COLORS.primary }} />}
                iconBg="#EFF6FF"
              />
              <StatCard
                title="Total Folders"
                value={String(stats.total_folders)}
                change={formatChange(stats.folders_added_this_month, 'this month')}
                icon={<FolderOutlinedIcon sx={{ color: '#8B5CF6' }} />}
                iconBg="#F3E8FF"
              />
              <StatCard
                title="Total Tags"
                value={String(stats.total_tags)}
                icon={<LocalOfferOutlinedIcon sx={{ color: '#10B981' }} />}
                iconBg="#D1FAE5"
              />
              <StatCard
                title="Storage Used"
                value={formatFileSize(stats.storage_bytes)}
                icon={<StorageOutlinedIcon sx={{ color: '#F59E0B' }} />}
                iconBg="#FEF3C7"
              />
            </Box>

            <Box sx={{ mb: 3 }}>
              <RecentDocumentsTable documents={stats.recent_documents} />
            </Box>

            <Box sx={{ mb: 3 }}>
              <CategoryDonutChart categories={stats.categories} total={stats.total_documents} />
            </Box>

            <Box sx={{ mb: 3 }}>
              <AIInsightCards insights={stats.ai_insights} />
            </Box>

            <Box
              sx={{
                display: 'grid',
                gridTemplateColumns: { xs: '1fr', lg: '1fr 1fr' },
                gap: 2,
              }}
            >
              <StorageChart data={stats.storage_by_month} />
              <TopContributors contributors={stats.top_contributors} />
            </Box>
          </>
        )}
      </Box>

      <Box
        sx={{
          width: 320,
          minWidth: 320,
          p: 3,
          pl: 0,
          display: { xs: 'none', lg: 'block' },
          borderLeft: `1px solid ${COLORS.border}`,
          bgcolor: COLORS.background,
        }}
      >
        <AIAssistantPanel userName={displayName} />
        <ActivityFeed activities={stats?.recent_activity || []} loading={isLoading} />
      </Box>
      <UploadDialog open={uploadOpen} onClose={() => setUploadOpen(false)} />
    </Box>
  );
}
