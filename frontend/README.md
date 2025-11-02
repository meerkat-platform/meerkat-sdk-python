# Meerkat Local UI

React + TypeScript web interface for Meerkat's local mode.

## 🚀 Quick Start

```bash
# Install dependencies
npm install

# Start dev server (with hot reload)
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

## 📁 Project Structure

```
frontend/
├── src/
│   ├── pages/              # Main pages
│   │   ├── Dashboard.tsx   # Landing page with metrics
│   │   ├── TraceList.tsx   # Trace table with filters
│   │   └── TraceDetail.tsx # Detailed trace view
│   ├── components/         # Reusable components
│   │   ├── dashboard/      # Dashboard-specific components
│   │   └── traces/         # Trace-related components
│   ├── api/
│   │   └── client.ts       # FastAPI client with TypeScript types
│   ├── utils/
│   │   ├── formatters.ts   # Date/duration/cost formatters
│   │   └── cn.ts           # Tailwind class merger
│   ├── App.tsx             # Router configuration
│   ├── main.tsx            # Entry point
│   └── index.css           # Global styles + Tailwind
├── public/                 # Static assets
├── package.json
├── vite.config.ts          # Vite configuration
├── tailwind.config.js      # Tailwind CSS config
└── tsconfig.json           # TypeScript config
```

## 🛠️ Tech Stack

- **React 19** - UI library
- **TypeScript** - Type safety
- **Vite** - Build tool
- **Tailwind CSS v3** - Utility-first styling
- **React Router v7** - Client-side routing
- **Axios** - HTTP client
- **Lucide React** - Icon library
- **date-fns** - Date utilities

## 🎨 Design System

The UI follows the **shadcn/ui** design tokens with consistent theming and dark mode support.

## 📡 API Integration

The frontend connects to FastAPI backend at:
- **Dev mode**: `http://localhost:3333/api`
- **Production**: `/api` (same origin)

See `src/api/client.ts` for all endpoints and TypeScript types.

## 🏗️ Build Output

Production build outputs to `../meerkat/local/ui/dist/` (served by FastAPI).

## 🔧 Development

### Running with Backend

```bash
# Terminal 1: Start frontend dev server
npm run dev  # http://localhost:5173

# Terminal 2: Start backend API
cd ..
meerkat ui  # http://localhost:3333/api
```

## 📦 Bundle Size

Current production bundle: ~100 KB gzipped total

---

Built with ❤️ for Meerkat
