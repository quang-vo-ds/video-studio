import { createBrowserRouter } from 'react-router-dom'
import { AppShell } from '@/components/layout/AppShell'
import { UploadPage } from '@/pages/UploadPage'
import { VideoNotebookPage } from '@/pages/VideoNotebookPage'
import { NotFound } from '@/pages/NotFound'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <AppShell />,
    children: [
      { index: true, element: <UploadPage /> },
      { path: 'video/:id', element: <VideoNotebookPage /> },
      { path: '*', element: <NotFound /> },
    ],
  },
])

