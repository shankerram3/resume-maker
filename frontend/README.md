# Dynamic Resume Engine - Frontend

React + TypeScript frontend for the AI-powered resume builder.

## Tech Stack

- **React 18** - UI framework
- **TypeScript** - Type safety
- **Vite** - Build tool & dev server
- **Tailwind CSS** - Utility-first styling
- **React Router** - Client-side routing
- **Context API** - State management

## Project Structure

```
src/
├── components/
│   ├── ui/              # Reusable UI components
│   └── Layout.tsx       # Main layout with sidebar
├── context/
│   ├── AuthContext.tsx  # Authentication state
│   └── ToastContext.tsx # Notifications
├── hooks/               # Custom React hooks
├── pages/
│   ├── Auth.tsx         # Login/Register
│   ├── Dashboard.tsx    # Overview
│   ├── Profile.tsx      # User profile management
│   ├── Experiences.tsx  # Work history
│   ├── Projects.tsx     # Personal projects
│   ├── Jobs.tsx         # Job descriptions
│   └── Generate.tsx     # Resume generation wizard
├── services/
│   └── api.ts           # API client & service methods
├── types/
│   └── index.ts         # TypeScript definitions
└── utils/
    └── index.ts         # Utility functions
```

## Getting Started

### Prerequisites

- Node.js 18+
- npm or yarn

### Installation

```bash
# Install dependencies
npm install

# Copy environment file
cp .env.example .env

# Start development server
npm run dev
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| VITE_API_URL | Backend API URL | http://localhost:8000/api |
| VITE_APP_ENV | Environment | development |

## Available Scripts

```bash
npm run dev      # Start dev server on port 3000
npm run build    # Build for production
npm run preview  # Preview production build
npm run lint     # Run ESLint
```

## Features

### Authentication
- JWT-based authentication
- Auto-refresh on mount
- Protected routes

### Profile Management
- Personal information
- Education history
- Skills by category

### Experience & Projects
- Add/edit work experiences
- AI-powered bullet point processing
- Bullet optimization for ATS

### Job Descriptions
- Parse from URL or manual entry
- AI analysis of requirements
- Extract skills and keywords

### Resume Generation
- 5-step wizard:
  1. Select job
  2. Analyze requirements
  3. Review gap analysis
  4. Generate tailored content
  5. Download PDF

## API Integration

The frontend communicates with the FastAPI backend through:
- REST API endpoints
- JWT Bearer token authentication
- Form-urlencoded for OAuth2 login

## Component Library

Reusable UI components include:
- Button (5 variants, 3 sizes)
- Input, Textarea, Select
- Card with header/title
- Modal (4 sizes)
- Badge (5 variants)
- Progress bar
- Tabs
- EmptyState
- Skeleton loaders

## Development

### Adding a New Page

1. Create component in `src/pages/`
2. Add route in `src/App.tsx`
3. Add nav item in `src/components/Layout.tsx`

### Adding API Methods

1. Define types in `src/types/index.ts`
2. Add service methods in `src/services/api.ts`

## Production Build

```bash
npm run build
```

The build output will be in `dist/` folder, ready for deployment.
