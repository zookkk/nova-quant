import { Component, type ErrorInfo, type ReactNode } from 'react'
import { Box, Typography, Button } from '@mui/material'

interface ErrorBoundaryProps {
  children: ReactNode
}

interface ErrorBoundaryState {
  hasError: boolean
  error: Error | null
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('Uncaught error:', error, errorInfo)
  }

  render() {
    if (this.state.hasError) {
      return (
        <Box
          sx={{
            height: '100vh',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            p: 4,
          }}
        >
          <Box
            sx={{
              maxWidth: 500,
              p: 4,
              borderRadius: 2,
              bgcolor: 'error.lighter',
              border: '1px solid',
              borderColor: 'error.light',
            }}
          >
            <Typography variant="h6" color="error" gutterBottom>
              出错了
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              {this.state.error?.message || '未知错误'}
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
              请刷新页面重试，如果问题持续存在请联系开发团队。
            </Typography>
            <Button
              variant="contained"
              color="error"
              onClick={() => window.location.reload()}
            >
              刷新页面
            </Button>
          </Box>
        </Box>
      )
    }

    return this.props.children
  }
}
