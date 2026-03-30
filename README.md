# GrowthOS — Autonomous AI Marketing Platform
# =============================================
#
# QUICK START (Windows)
# ─────────────────────
#
# 1. Backend:
#    cd backend
#    python -m venv venv
#    venv\Scripts\activate
#    pip install -r requirements.txt
#    copy .env to backend/ (or set GROQ_API_KEY in environment)
#    python main.py
#    → API running at http://localhost:8000
#    → Docs at http://localhost:8000/docs
#
# 2. Frontend (new terminal):
#    cd frontend
#    npm install
#    npm run dev
#    → App running at http://localhost:3000
#
# 3. Test the full flow:
#    → Visit http://localhost:3000/onboarding
#    → Fill in brand details
#    → Watch agents run in real time on the dashboard
#    → Approve the campaign
#    → See analytics + optimization
#
# ENVIRONMENT VARIABLES (.env)
# ─────────────────────────────
#    GROQ_API_KEY=your_key_here
#    GROQ_MODEL=llama-3.3-70b-versatile
#    NEXT_PUBLIC_BACKEND_URL=http://localhost:8000
#
# API ENDPOINTS
# ─────────────
#    POST   /api/v1/campaigns              Create campaign
#    GET    /api/v1/campaigns/{id}         Poll status
#    POST   /api/v1/campaigns/{id}/approve Approve & launch
#    GET    /api/v1/campaigns              List all
#    GET    /api/v1/health                 Health check
#
# AGENT LOOP
# ──────────
#    Strategy Agent → Content Agent → [HUMAN APPROVAL] → Execution → Analytics → Optimization → repeat