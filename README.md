# AI Healthcare Consultation Assistant

A modern SaaS application for healthcare professionals to generate AI-powered consultation summaries, send professional emails to patients, and create voice messages.

## 🌟 Features

- **AI-Powered Summaries**: Generate comprehensive consultation summaries using GPT-4
- **Email Integration**: Send professional HTML emails to patients via MailerSend
- **Voice Messages**: Create audio versions of patient instructions using ElevenLabs
- **Premium Subscription**: Clerk-based authentication with subscription tiers
- **Beautiful UI**: Modern, responsive design with dark mode support
- **Copy & Download**: Easy copy-to-clipboard and audio download functionality

## 🚀 Tech Stack

### Frontend
- Next.js 15
- React 19
- TypeScript
- Tailwind CSS v4
- React Markdown

### Backend
- FastAPI (Python)
- Uvicorn
- OpenAI API
- ElevenLabs API
- MailerSend API

### Authentication
- Clerk

## 📋 Prerequisites

- Node.js 22+
- Python 3.12+
- Docker & Docker Compose (for deployment)
- API Keys for:
  - Clerk
  - OpenAI
  - MailerSend
  - ElevenLabs

## 🛠️ Setup

### 1. Clone and Install Dependencies

```bash
# Install Node dependencies
npm install

# Install Python dependencies
pip install -r requirements.txt
```

### 2. Environment Variables

Create a `.env` file based on `.env.example`:

```bash
cp .env.example .env
```

Fill in your API keys:

```env
# Clerk Authentication
CLERK_JWKS_URL=https://your-app.clerk.accounts.dev/.well-known/jwks.json
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=pk_test_xxxxx
CLERK_SECRET_KEY=sk_test_xxxxx

# OpenAI
OPENAI_API_KEY=sk-proj-xxxxx

# MailerSend
MAILERSEND_API_KEY=mlsn.xxxxx
MAILERSEND_DOMAIN=yourdomain.com

# ElevenLabs
ELEVENLABS_API_KEY=xxxxx
```

### 3. Clerk Setup

1. Go to [Clerk Dashboard](https://dashboard.clerk.com)
2. Create a new application
3. Copy your API keys to `.env`
4. For premium users, add to user's **Public Metadata**:
   ```json
   {
     "plan": "premium_subscription"
   }
   ```

### 4. MailerSend Setup

1. Sign up at [MailerSend](https://www.mailersend.com)
2. Verify your domain
3. Generate an API key
4. Add to `.env`

### 5. ElevenLabs Setup

1. Sign up at [ElevenLabs](https://elevenlabs.io)
2. Get your API key
3. Free tier: 10,000 characters/month
4. Add to `.env`

## 🏃 Running Locally

### Development Mode

```bash
# Terminal 1: Start Next.js frontend
npm run dev

# Terminal 2: Start FastAPI backend
cd api
uvicorn server:app --reload --port 8000
```

Visit `http://localhost:3000`

### Docker Development

```bash
docker compose up --build
```

Visit `http://localhost:8000`

## 🐳 Docker Deployment

### Build and Push to AWS ECR

```bash
# Login to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com

# Build image
docker build -t healthcare-assistant .

# Tag image
docker tag healthcare-assistant:latest YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/healthcare-assistant:latest

# Push to ECR
docker push YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/healthcare-assistant:latest
```

### Deploy to AWS App Runner

1. Go to AWS App Runner console
2. Create a new service
3. Choose "Container registry" source
4. Select your ECR image
5. Configure environment variables (same as `.env`)
6. Deploy!

## 📝 Usage

1. **Sign In**: Use Clerk authentication
2. **Premium Check**: Ensure user has `plan: "premium_subscription"` in public metadata
3. **Enter Patient Info**:
   - Patient name (required)
   - Patient email (optional - for sending)
   - Date of visit
   - Consultation notes
4. **Generate Summary**: Click "Generate Summary" to get AI-powered analysis
5. **Send Email**: If patient email provided, send professional email
6. **Generate Voice**: Create audio version for patient to listen
7. **Copy/Download**: Use buttons to copy text or download audio

## 🎨 Features Showcase

### Email Template
- Professional HTML design
- Gradient header
- Patient-friendly language
- Disclaimer included

### Voice Generation
- Uses ElevenLabs "Rachel" voice
- Warm, professional tone
- Perfect for elderly or visually impaired patients
- Downloadable MP3

### UI/UX
- Copy to clipboard with success feedback
- "New Consultation" reset button
- Loading states with animations
- Success/error messages
- Responsive design
- Dark mode support

## 📦 Project Structure

```
.
├── api/
│   └── server.py          # FastAPI backend
├── pages/
│   ├── _app.tsx           # Next.js app wrapper
│   ├── index.tsx          # Landing page
│   └── product.tsx        # Main consultation app
├── styles/
│   └── globals.css        # Global styles + markdown
├── public/                # Static assets
├── docker-compose.yml     # Docker compose config
├── Dockerfile            # Multi-stage Docker build
├── next.config.ts        # Next.js configuration
├── package.json          # Node dependencies
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

## 🔒 Security Notes

- Never commit `.env` files
- Always use environment variables for secrets
- Verify sender email in MailerSend before production
- Set up proper CORS in production
- Use Clerk's production environment for live deployments

## 🐛 Troubleshooting

### "SendGrid/MailerSend API key not configured"
- Check your `.env` file
- Ensure environment variables are loaded
- Restart your backend server

### "Failed to generate voice"
- Verify ElevenLabs API key
- Check character limits (free tier: 10k/month)
- Ensure `static/audio/` directory exists

### Markdown not rendering
- Check that `@tailwindcss/typography` is installed
- Verify `globals.css` has markdown styles

## 📄 License

MIT

## 👨‍💻 Author

Built for healthcare professionals to streamline patient communication.

---

**Need help?** Open an issue or contact support.
