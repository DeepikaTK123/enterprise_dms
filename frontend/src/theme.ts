import { createTheme } from '@mui/material/styles';
import { COLORS } from './constants/branding';

export const theme = createTheme({
  palette: {
    mode: 'light',
    primary: { main: COLORS.primary, dark: COLORS.primaryDark },
    background: { default: COLORS.background, paper: '#FFFFFF' },
    text: { primary: COLORS.textPrimary, secondary: COLORS.textSecondary },
    success: { main: COLORS.success },
    error: { main: COLORS.danger },
    warning: { main: COLORS.warning },
  },
  typography: {
    fontFamily: '"Inter", "Roboto", "Helvetica", "Arial", sans-serif',
    h4: { fontWeight: 700, fontSize: '1.75rem' },
    h6: { fontWeight: 600 },
    body2: { fontSize: '0.875rem' },
    caption: { fontSize: '0.75rem', color: COLORS.textSecondary },
  },
  shape: { borderRadius: 12 },
  components: {
    MuiButton: {
      styleOverrides: {
        root: { textTransform: 'none', fontWeight: 600, borderRadius: 10 },
        contained: { boxShadow: 'none', '&:hover': { boxShadow: 'none' } },
      },
    },
    MuiPaper: {
      styleOverrides: {
        root: { border: `1px solid ${COLORS.border}`, boxShadow: '0 1px 3px rgba(15,23,42,0.04)' },
      },
    },
  },
});
