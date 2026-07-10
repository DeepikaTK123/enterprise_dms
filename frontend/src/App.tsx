import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ThemeProvider, CssBaseline, CircularProgress, Box } from '@mui/material';
import { theme } from './theme';
import { AuthProvider, useAuth } from './auth/AuthContext';
import Layout from './components/Layout';
import LoginPage from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import DocumentsPage from './pages/DocumentsPage';
import DocumentDetailPage from './pages/DocumentDetailPage';
import FoldersPage from './pages/FoldersPage';
import RecentPage from './pages/RecentPage';
import TrashPage from './pages/TrashPage';
import SearchPage from './pages/SearchPage';
import FavoritesPage from './pages/FavoritesPage';
import SharedPage from './pages/SharedPage';
import NotificationsPage from './pages/NotificationsPage';
import UsersPage from './pages/UsersPage';
import RolesPage from './pages/RolesPage';
import AuditLogsPage from './pages/AuditLogsPage';
import SettingsPage from './pages/SettingsPage';
import AIChatPage from './pages/AIChatPage';
import { AISummaryPage, AITagsPage, AIClassificationPage, AIEntitiesPage } from './pages/AIPages';
import AIDuplicatesPage from './pages/AIDuplicatesPage';

const queryClient = new QueryClient();

function PrivateRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <Box sx={{ display: 'flex', justifyContent: 'center', mt: 10 }}><CircularProgress /></Box>;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function AdminRoute({ children }: { children: React.ReactNode }) {
  const { isAdmin } = useAuth();
  if (!isAdmin) return <Navigate to="/" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/" element={<PrivateRoute><Layout /></PrivateRoute>}>
                <Route index element={<DashboardPage />} />
                <Route path="documents" element={<DocumentsPage />} />
                <Route path="documents/:id" element={<DocumentDetailPage />} />
                <Route path="folders" element={<FoldersPage />} />
                <Route path="shared" element={<SharedPage />} />
                <Route path="recent" element={<RecentPage />} />
                <Route path="favorites" element={<FavoritesPage />} />
                <Route path="trash" element={<TrashPage />} />
                <Route path="search" element={<SearchPage />} />
                <Route path="ai/chat" element={<AIChatPage />} />
                <Route path="ai/summary" element={<AISummaryPage />} />
                <Route path="ai/tags" element={<AITagsPage />} />
                <Route path="ai/classification" element={<AIClassificationPage />} />
                <Route path="ai/duplicates" element={<AIDuplicatesPage />} />
                <Route path="ai/entities" element={<AIEntitiesPage />} />
                <Route path="users" element={<AdminRoute><UsersPage /></AdminRoute>} />
                <Route path="roles" element={<AdminRoute><RolesPage /></AdminRoute>} />
                <Route path="audit-logs" element={<AdminRoute><AuditLogsPage /></AdminRoute>} />
                <Route path="settings" element={<SettingsPage />} />
                <Route path="notifications" element={<NotificationsPage />} />
              </Route>
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}
