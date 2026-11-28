# FoodGuard Vision AI — Smart Food Analysis & Market Price Platform

FoodGuard Vision AI is a full-stack web application that analyzes uploaded food images to evaluate freshness, identify ingredients, estimate calories and nutrients, and provide health insights—paired with automated web scrapers that fetch daily government-fixed food market prices.

> **Project Evolution (V1 → V2):** Originally built as my BSCS Final Year Project using a custom CNN model and React Native mobile app, FoodGuard V2 has been rebuilt into a full-stack **Next.js + FastAPI** web platform powered by the **OpenAI Vision API (`gpt-4o-mini`)** for higher recognition accuracy, non-food validation, and detailed nutritional breakdowns.

---

## Key Features

- **AI Food & Freshness Analysis:** Upload food images to detect the food item, freshness status, ingredients, calorie estimates, macronutrients, and health benefits via OpenAI Vision models.
- **Smart Image & Token Optimization:** Automatically downscales uploaded images, validates file types, rejects non-food objects, and keeps token usage optimized per request.
- **Daily Government Market Rates:** Automated web scraping modules collect and serve daily official food commodity prices from Punjab government portals (`amis.pk` and `psba.gop.pk`).
- **Authentication & Usage Limits:** Supports standard authentication alongside **Google OAuth 2.0** login, plus a daily free search credit system with automatic midnight resets.
- **Modular Full-Stack Architecture:** Clean separation between the FastAPI REST backend (SQLAlchemy + Alembic migrations) and the Next.js frontend.

---

## Tech Stack

- **AI / Vision:** OpenAI Vision API (`gpt-4o-mini`), Structured Prompting
- **Backend:** Python, FastAPI, SQLAlchemy, Alembic, Pydantic, Pytest
- **Frontend:** Next.js, JavaScript, Tailwind CSS
- **Authentication:** Google OAuth 2.0, JWT
- **Web Scraping:** BeautifulSoup, HTML Parsing
- **Database:** SQL / MySQL

---

## Project Structure

```text
FoodGuard-Vision-AI/
├── Foodguard_backend/
│   ├── alembic/             # Database schema migrations
│   ├── app/                 # Core FastAPI modules (accounts, core, db, prediction, scrapper)
│   ├── tests/               # Backend test suite
│   ├── alembic.ini          # Alembic configuration
│   ├── main.py              # FastAPI application entry point
│   └── requirements.txt     # Python dependencies
│
├── Foodguard_frontend/
│   ├── app/                 # Next.js App Router pages & layouts
│   ├── assets/              # Static media assets
│   ├── components/          # Reusable UI components
│   ├── context/             # React Context providers (Auth & state)
│   ├── hooks/               # Custom React hooks
│   ├── public/              # Public static files
│   ├── utils/               # API clients & helper functions
│   ├── next.config.mjs      # Next.js configuration
│   └── package.json         # Frontend dependencies
│
├── .gitignore
└── README.md
```

---

## Local Setup

### 1. Clone the Repository
```bash
git clone [https://github.com/TalhaMudassar/FoodGuard-Vision-AI.git](https://github.com/TalhaMudassar/FoodGuard-Vision-AI.git)
cd FoodGuard-Vision-AI
```

### 2. Backend Setup (FastAPI)
```bash
cd Foodguard_backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file inside `Foodguard_backend/` with your own credentials:
```env
OPENAI_API_KEY=your_openai_api_key
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
DATABASE_URL=your_database_url
```

Run database migrations and start the FastAPI server:
```bash
alembic upgrade head
uvicorn main:app --reload
```
API documentation (Swagger UI) will be available at `http://127.0.0.1:8000/docs`.

### 3. Frontend Setup (Next.js)
Open a new terminal in the root directory:
```bash
cd Foodguard_frontend
npm install
```

Create a `.env.local` file inside `Foodguard_frontend/`:
```env
NEXT_PUBLIC_API_URL=[http://127.0.0.1:8000](http://127.0.0.1:8000)
```

Start the development server:
```bash
npm run dev
```
The web app will be available at `http://localhost:3000`.

---

## Contact

**Talha Mudassar**  
Email: talhamudassar200@gmail.com  
LinkedIn: [linkedin.com/in/talhamudassar](https://linkedin.com/in/talhamudassar)  
GitHub: [github.com/TalhaMudassar](https://github.com/TalhaMudassar)