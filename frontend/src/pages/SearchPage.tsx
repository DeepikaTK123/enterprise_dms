import { useEffect, useState } from 'react';
import { Box, Button, Chip, MenuItem, Paper, TextField, Typography, List, ListItemButton, ListItemText } from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { api, type Document } from '../api/client';
import PageHeader from '../components/PageHeader';

export default function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [query, setQuery] = useState(searchParams.get('q') || '');
  const [mode, setMode] = useState(searchParams.get('mode') || 'keyword');
  const [submitted, setSubmitted] = useState(searchParams.get('q') || '');
  const navigate = useNavigate();

  useEffect(() => {
    const q = searchParams.get('q');
    if (q) {
      setQuery(q);
      setSubmitted(q);
    }
  }, [searchParams]);

  const { data, isFetching } = useQuery({
    queryKey: ['search', submitted, mode],
    queryFn: async () => (await api.get('/search/documents', { params: { q: submitted, mode } })).data,
    enabled: !!submitted,
  });

  const handleSearch = () => {
    setSubmitted(query);
    setSearchParams({ q: query, mode });
  };

  return (
    <Box sx={{ p: 3 }}>
      <PageHeader title="Search Documents" subtitle="Keyword, full-text, and semantic search." />
      <Paper sx={{ p: 2, mb: 3, display: 'flex', gap: 2, flexWrap: 'wrap', borderRadius: 3 }}>
        <TextField
          label="Search query" value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
          sx={{ flex: 1, minWidth: 200 }}
        />
        <TextField select label="Mode" value={mode} onChange={(e) => setMode(e.target.value)} sx={{ minWidth: 150 }}>
          <MenuItem value="keyword">Keyword</MenuItem>
          <MenuItem value="fulltext">Full Text</MenuItem>
          <MenuItem value="semantic">Semantic</MenuItem>
        </TextField>
        <Button variant="contained" onClick={handleSearch} disabled={!query || isFetching}>Search</Button>
      </Paper>
      {data && (
        <Typography sx={{ mb: 1 }}>{data.total} results for &quot;{data.query}&quot; ({data.mode})</Typography>
      )}
      <List component={Paper} sx={{ borderRadius: 3 }}>
        {(data?.items || []).map((item: { document: Document; score?: number; match_type: string }) => (
          <ListItemButton key={item.document.id} onClick={() => navigate(`/documents/${item.document.id}`)}>
            <ListItemText
              primary={item.document.title}
              secondary={`${item.document.current_version?.mime_type} · score: ${item.score?.toFixed(2) || 'N/A'}`}
            />
            <Chip label={item.match_type} size="small" />
          </ListItemButton>
        ))}
      </List>
    </Box>
  );
}
