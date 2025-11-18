# Content Calendar & Auto-Scheduler

A comprehensive content management platform for planning, scheduling, and auto-publishing content across TikTok and YouTube, with integrated trend monitoring and AI-powered content idea generation.

## Features

### Content Calendar & Auto-Scheduler
- **Visual Calendar Interface**: Drag-and-drop content scheduling
- **Platform API Integration**: Direct publishing to TikTok and YouTube
- **Optimal Time Suggestions**: AI-powered best posting times based on audience analytics
- **Approval Workflows**: Team collaboration with content approval system
- **Notifications**: Email and Slack reminders for scheduled content
- **Content Versioning**: Platform-specific content versions

### Trend Monitoring & Content Idea Generator
- **Real-time Trending**: Track trending sounds/audio on TikTok
- **YouTube Trends**: Trending topics by category and region
- **AI Content Briefs**: Auto-generated content ideas based on trends and niche
- **Competitor Alerts**: Monitor competitor content performance
- **Historical Analysis**: Trend pattern analysis over time
- **Trend Prediction**: Velocity-based scoring for emerging trends

## Tech Stack

### Backend
- **FastAPI**: High-performance Python web framework
- **PostgreSQL**: Primary database
- **SQLAlchemy**: ORM for database operations
- **Celery**: Distributed task queue for scheduled publishing
- **Redis**: Message broker for Celery

### Frontend
- **React 18**: UI framework
- **TypeScript**: Type-safe JavaScript
- **TailwindCSS**: Utility-first CSS framework
- **React Query**: Server state management
- **FullCalendar**: Calendar component

### Infrastructure
- **Docker**: Containerization
- **OAuth2**: Platform authentication

## Quick Start

### Prerequisites
- Docker and Docker Compose
- Node.js 18+
- Python 3.11+

### Development Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Content-Calendar-Auto-Scheduler
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Start with Docker Compose**
   ```bash
   docker-compose up -d
   ```

4. **Or run locally**

   Backend:
   ```bash
   cd backend
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```

   Frontend:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## API Documentation

Once running, access the API docs at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project Structure

```
Content-Calendar-Auto-Scheduler/
├── backend/
│   ├── app/
│   │   ├── api/           # API routes
│   │   ├── core/          # Configuration, security
│   │   ├── models/        # SQLAlchemy models
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # Business logic
│   │   └── tasks/         # Celery tasks
│   ├── alembic/           # Database migrations
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/    # React components
│   │   ├── pages/         # Page components
│   │   ├── services/      # API services
│   │   └── types/         # TypeScript types
│   └── package.json
└── docker-compose.yml
```

## License

MIT License
