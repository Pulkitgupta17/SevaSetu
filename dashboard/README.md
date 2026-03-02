# SevaSetu ASHA Worker Dashboard

Progressive Web App for community health workers to manage patient cases and medical documents.

## Features

- 📱 Mobile-optimized responsive design
- 🔄 Offline-first architecture with automatic sync
- 📄 Document upload and processing
- 🔍 Patient search and filtering
- 📊 Real-time processing status
- 🌐 Multi-language support
- 🔐 Secure authentication

## Quick Start

### Prerequisites

- Node.js 18+ and npm
- Running MCP servers (Lipi-Scan, Scheme Sarthi, Sanskriti Liaison)

### Installation

```bash
cd dashboard
npm install
```

### Development

```bash
npm run dev
```

Access at: http://localhost:3000

### Build for Production

```bash
npm run build
npm run preview
```

### Run Tests

```bash
npm test
```

## Environment Variables

Create a `.env` file:

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_COGNITO_USER_POOL_ID=your_pool_id
VITE_COGNITO_CLIENT_ID=your_client_id
VITE_COGNITO_REGION=us-east-1
```

## Project Structure

```
dashboard/
├── src/
│   ├── components/      # Reusable UI components
│   ├── pages/          # Page components
│   ├── services/       # API and external services
│   ├── stores/         # State management (Zustand)
│   ├── hooks/          # Custom React hooks
│   ├── types/          # TypeScript type definitions
│   └── App.tsx         # Main application
├── public/             # Static assets
└── vite.config.ts      # Vite configuration
```

## Key Technologies

- **React 18** - UI framework
- **TypeScript** - Type safety
- **Vite** - Build tool
- **Zustand** - State management
- **React Query** - Data fetching
- **React Router** - Routing
- **Tailwind CSS** - Styling (optional)
- **Workbox** - Service worker for PWA

## Features in Detail

### Patient Case Management
- View all patient cases
- Filter by status (processing, completed, needs attention)
- Search by name or ABHA ID
- Real-time status updates

### Document Upload
- Upload prescriptions, discharge summaries, lab reports
- Track processing status
- View extracted entities and benefits
- Generate voice explanations

### Offline Support
- Works without internet connection
- Queues uploads and updates
- Automatic sync when online
- Visual sync status indicator

### Voice Explanations
- Generate audio in Hindi, Tamil, Marathi
- Cultural analogies for patient education
- Download and share audio files

## API Integration

The dashboard communicates with three MCP servers:

1. **Lipi-Scan Scribe** - Document OCR and entity extraction
2. **Scheme Sarthi** - PM-JAY benefit mapping
3. **Sanskriti Liaison** - Translation and voice synthesis

## PWA Features

- Install as mobile app
- Offline functionality
- Push notifications (planned)
- Background sync
- App-like experience

## Testing

```bash
# Run all tests
npm test

# Run with coverage
npm test -- --coverage

# Run in watch mode
npm test -- --watch
```

## Deployment

### Build

```bash
npm run build
```

### Deploy to AWS S3 + CloudFront

```bash
aws s3 sync dist/ s3://your-bucket-name
aws cloudfront create-invalidation --distribution-id YOUR_ID --paths "/*"
```

### Deploy to Vercel

```bash
vercel deploy
```

## Browser Support

- Chrome/Edge 90+
- Firefox 88+
- Safari 14+
- Mobile browsers (iOS Safari, Chrome Mobile)

## Contributing

1. Follow TypeScript best practices
2. Write tests for new features
3. Ensure PWA functionality works offline
4. Test on mobile devices

## License

MIT
